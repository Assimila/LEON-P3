#!/usr/bin/env python3
"""
Subnational erosion statistics for one country.
Usage: python erosion_stats.py <ISO3> [--force] [--skip-samples]

Admin units: NUTS2 for EU members or ADM2 if sourced from geoBoundaries . 

Outputs in outputs/results/erosion_stats/:
    <ISO3>_crops_statistics.csv   per admin unit x crop: pixel counts and hectares
    samples_<ISO3>.csv            crop-stratified random pixel sample (0.1 %) with RUSLE and sigma_log
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.windows import from_bounds
from rasterio.features import geometry_mask
from pyproj import Transformer

warnings.filterwarnings('ignore')

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'utils'))
import loadpaths
globals().update(loadpaths.loadpaths())

YEAR = 2023
EROSION_PATH    = os.path.join(wip_folder, f'RUSLE_{YEAR}', f'RUSLE_{YEAR}.vrt')
CROP_COVER_PATH = os.path.join(wip_folder, f'cropcover_{YEAR}.tif')
NUTS2_PATH      = os.path.join(base_data, 'NUTS_RG_01M_2021_4326_LEVL_2', 'NUTS_RG_01M_2021_4326_LEVL_2_cleaned.shp')
ADM2_PATH       = os.path.join(base_data, 'geoBoundariesCGAZ_ADM2_cleaned_eur.shp')
OUTPUT_DIR      = os.path.join(results_folder, 'erosion_stats')
os.makedirs(OUTPUT_DIR, exist_ok=True)

CRIT_THRESHOLD = 2     # Mg/ha/yr
LOSS_THRESHOLD = 11    # Mg/ha/yr
SAMPLE_RATE    = 0.001
SEED           = 42

# ISO3 -> ISO2 as used in the NUTS CNTR_CODE field (Greece is EL)
COUNTRIES = {
    'AUT': 'AT', 'BEL': 'BE', 'BGR': 'BG', 'CYP': 'CY', 'CZE': 'CZ', 'DEU': 'DE', 'DNK': 'DK',
    'EST': 'EE', 'ESP': 'ES', 'FIN': 'FI', 'FRA': 'FR', 'GBR': 'GB', 'GRC': 'EL', 'HRV': 'HR',
    'HUN': 'HU', 'IRL': 'IE', 'ITA': 'IT', 'LTU': 'LT', 'LUX': 'LU', 'LVA': 'LV', 'MLT': 'MT',
    'NLD': 'NL', 'POL': 'PL', 'PRT': 'PT', 'ROU': 'RO', 'SVK': 'SK', 'SVN': 'SI', 'SWE': 'SE',
}
EU_MEMBERS = set(COUNTRIES) - {'GBR'}


def load_boundaries(iso3, iso2):
    """Admin units in EPSG:3035 with admin_id, admin_name, source, admin_area_ha."""
    if iso3 in EU_MEMBERS:
        gdf = gpd.read_file(NUTS2_PATH)
        gdf = gdf[gdf['CNTR_CODE'] == iso2].copy()
        gdf['admin_id'], gdf['admin_name'], gdf['source'] = gdf['NUTS_ID'], gdf['NUTS_NAME'], 'NUTS2'
    else:
        gdf = gpd.read_file(ADM2_PATH, engine='pyogrio', use_arrow=True, where=f"shapeGroup = '{iso3}'")
        gdf['admin_id'], gdf['admin_name'], gdf['source'] = gdf['shapeName'], gdf['shapeName'], 'geoBoundaries'
    if gdf.empty:
        raise ValueError(f"No boundaries found for {iso3}")

    invalid = ~gdf.geometry.is_valid
    gdf.loc[invalid, 'geometry'] = gdf.loc[invalid, 'geometry'].make_valid()
    gdf = gdf.to_crs(epsg=3035)
    gdf['admin_area_ha'] = gdf.geometry.area / 10_000
    return gdf[['geometry', 'admin_id', 'admin_name', 'source', 'admin_area_ha']]


def stratified_sample(crop, erosion, sigma, xs, ys, admin_id, rate=SAMPLE_RATE):
    """Random sample of pixels, allocated proportionally to crop type (at least one per crop)."""
    n_total = len(crop)
    n_target = max(1, round(n_total * rate))
    rng = np.random.default_rng(SEED)
    parts = []
    for crop_type, count in zip(*np.unique(crop, return_counts=True)):
        idx = np.where(crop == crop_type)[0]
        n = min(max(1, round(n_target * count / n_total)), len(idx))
        chosen = rng.choice(idx, size=n, replace=False)
        parts.append(pd.DataFrame({'center_x': xs[chosen], 'center_y': ys[chosen],
                                   'crop_type': crop[chosen], 'rusle': erosion[chosen],
                                   'sigma_log': sigma[chosen]}))
    sample = pd.concat(parts, ignore_index=True)
    sample['admin_id'] = admin_id
    return sample


def process_admin(adm, crop_src, erosion_src, pixel_area_m2):
    """Per-crop threshold counts and a pixel sample for one admin unit."""
    geom = adm['geometry']
    win_crop = from_bounds(*geom.bounds, crop_src.transform).round_offsets(op='floor').round_lengths(op='ceil')
    win_ero  = from_bounds(*geom.bounds, erosion_src.transform).round_offsets(op='floor').round_lengths(op='ceil')
    crop_nd = crop_src.nodata if crop_src.nodata is not None else -9999
    ero_nd  = erosion_src.nodata if erosion_src.nodata is not None else -9999

    crop    = crop_src.read(1, window=win_crop, boundless=True, fill_value=int(crop_nd))
    erosion = erosion_src.read(1, window=win_ero, boundless=True, fill_value=float(ero_nd))
    if crop.size == 0 or crop.shape != erosion.shape:
        return [], pd.DataFrame()

    transform = crop_src.window_transform(win_crop)
    inside = ~geometry_mask([geom], transform=transform, invert=False, out_shape=crop.shape)
    valid = inside & (erosion != ero_nd) & ~np.isnan(erosion) & (crop > 0) & (crop != crop_nd)
    del inside
    if not valid.any():
        return [], pd.DataFrame()

    crop_v = crop[valid].astype(np.float32)
    ero_v  = erosion[valid].astype(np.float32)
    del crop, erosion

    # band 2 (sigma_log) may be nodata where band 1 is valid; carried alongside, never used to mask
    if erosion_src.count >= 2:
        sigma_v = erosion_src.read(2, window=win_ero, boundless=True, fill_value=float(ero_nd))[valid].astype(np.float32)
        sigma_v[sigma_v == ero_nd] = np.nan
    else:
        sigma_v = np.full(len(ero_v), np.nan, dtype=np.float32)

    rows, cols = np.where(valid)
    xs, ys = rasterio.transform.xy(transform, rows, cols, offset='center')
    xs, ys = np.asarray(xs, dtype=np.float32), np.asarray(ys, dtype=np.float32)

    results = []
    for crop_type in np.unique(crop_v):
        e = ero_v[crop_v == crop_type]
        n, n_crit, n_loss = float(len(e)), float((e >= CRIT_THRESHOLD).sum()), float((e >= LOSS_THRESHOLD).sum())
        results.append({
            'admin_id': adm['admin_id'], 'admin_name': adm['admin_name'], 'admin_area_ha': adm['admin_area_ha'],
            'crop_type': int(crop_type),
            'n_pixels': n, 'n_critical': n_crit, 'n_loss': n_loss,
            'extent_ha':       n      * pixel_area_m2 / 10_000,
            'critical_ha_ras': n_crit * pixel_area_m2 / 10_000,
            'loss_ha_ras':     n_loss * pixel_area_m2 / 10_000,
        })
    return results, stratified_sample(crop_v, ero_v, sigma_v, xs, ys, adm['admin_id'])


def process_country(iso3, skip_samples=False):
    iso2 = COUNTRIES[iso3]
    boundaries = load_boundaries(iso3, iso2)
    print(f"{iso3}: {len(boundaries)} admin units")

    all_results, all_samples = [], []
    with rasterio.open(CROP_COVER_PATH) as crop_src, rasterio.open(EROSION_PATH) as erosion_src:
        if crop_src.crs != erosion_src.crs:
            raise ValueError("CRS mismatch between crop cover and erosion rasters")
        pixel_area_m2 = abs(crop_src.transform.a) * abs(crop_src.transform.e)

        for _, adm in boundaries.iterrows():
            results, sample = process_admin(adm, crop_src, erosion_src, pixel_area_m2)
            all_results.extend(results)
            if results and not skip_samples and len(sample):
                all_samples.append(sample)

    columns = ['country_iso3', 'country_iso2', 'admin_id', 'admin_name', 'admin_area_ha', 'crop_type',
               'n_pixels', 'n_critical', 'n_loss', 'extent_ha', 'critical_ha_ras', 'loss_ha_ras']
    crops_df = pd.DataFrame(all_results, columns=columns[2:])
    crops_df.insert(0, 'country_iso3', iso3)
    crops_df.insert(1, 'country_iso2', iso2)

    if all_samples:
        samples = pd.concat(all_samples, ignore_index=True)
        to_wgs84 = Transformer.from_crs("EPSG:3035", "EPSG:4326", always_xy=True)
        samples['lon'], samples['lat'] = to_wgs84.transform(samples['center_x'].values, samples['center_y'].values)
        samples.insert(0, 'country_iso3', iso3)
        samples = samples[['country_iso3', 'lon', 'lat', 'crop_type', 'admin_id', 'rusle', 'sigma_log']]
        samples.to_csv(os.path.join(OUTPUT_DIR, f'samples_{iso3}.csv'), index=False)
        print(f"  {len(samples):,} sample points")
    return crops_df


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit("Usage: python erosion_stats.py <ISO3> [--force] [--skip-samples]")
    iso3 = args[0].upper()
    flags = set(args[1:])
    if iso3 not in COUNTRIES:
        sys.exit(f"Unknown or unsupported ISO3 '{iso3}'. Available: {', '.join(sorted(COUNTRIES))}")

    crops_file = os.path.join(OUTPUT_DIR, f'{iso3}_crops_statistics.csv')
    if os.path.exists(crops_file) and not ({'--force', '-f'} & flags):
        sys.exit(f"{crops_file} exists; use --force to reprocess")

    crops_df = process_country(iso3, skip_samples=bool({'--skip-samples', '-S'} & flags))
    crops_df.to_csv(crops_file, index=False)
    print(f"Written: {crops_file} ({len(crops_df):,} rows)")


if __name__ == "__main__":
    main()
