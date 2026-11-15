#!/usr/bin/env python3
"""
RUSLE for one tile of the processing grid:  A = R x K x LS x C x P

Output (EPSG:3035, on the crop-cover grid), one file per tile:
    band 1  soil loss (Mg/ha/yr)
    band 2  sigma_log: SD of log(R) across  alternative R data products.

Factor sources:
    R   GloREDa
    K   ESDAC soil erodibility
    LS  ESDAC slope length and steepness (EPSG:3035)
    C   crop-class look-up (Crop_classification_merged.csv) applied to cropcover_<YEAR>.tif
    P   1.0 (no support practices)

The tile is selected with SLURM_ARRAY_TASK_ID, matched to grid_id in data/slurm_arrays.shp.
"""
import os
import sys
import warnings

import numpy as np
import pandas as pd
import geopandas as gpd
import rasterio
from rasterio.windows import from_bounds
from rasterio.warp import reproject, Resampling, transform_bounds

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'utils'))
import loadpaths
globals().update(loadpaths.loadpaths())

TILE_ID  = int(os.environ.get('SLURM_ARRAY_TASK_ID', 0))
YEAR     = 2023
P_FACTOR = 1.0
NODATA   = -9999

GRID_PATH  = os.path.join(data_folder, 'slurm_arrays.shp')
CROP_PATH  = os.path.join(wip_folder, f'cropcover_{YEAR}.tif')
CROP_CLASS = os.path.join(data_folder, 'Crop_classification_merged.csv')
R_DIR      = os.path.join(base_data, 'GloREDa')
R_ALT      = [os.path.join(base_data, 'ESDAC_Global Rainfall Erosivity_2017', 'GlobalR_NoPol.tif'),
              os.path.join(base_data, 'ESDAC_R_Factor', 'Rf_gp1.tif')]
K_PATH     = os.path.join(base_data, 'K_factorExtr', 'K_new.tif')
LS_PATH    = os.path.join(base_data, 'ESDAC_LS_Factor', 'EU_LS_Mosaic_100m.tif')
OUT_DIR    = os.path.join(wip_folder, f'RUSLE_{YEAR}')


def read_window(path, bbox_4326, strict_positive):
    """Read a raster inside the tile bbox, in the raster's own CRS. Nodata (and <0, or <=0 if
    strict_positive) become NaN. Returns (float32 array, transform, crs)."""
    with rasterio.open(path) as src:
        bounds = transform_bounds('EPSG:4326', src.crs, *bbox_4326)
        win = from_bounds(*bounds, src.transform)
        fill = src.nodata if src.nodata is not None else 0
        arr = src.read(1, window=win, boundless=True, fill_value=fill).astype(np.float32)
        if src.nodata is not None:
            arr[arr == src.nodata] = np.nan
        arr[arr <= 0 if strict_positive else arr < 0] = np.nan
        return arr, src.window_transform(win), src.crs


def to_target(arr, transform, crs, profile, resampling):
    out = np.empty((profile['height'], profile['width']), dtype=arr.dtype)
    reproject(arr, out, src_transform=transform, src_crs=crs,
              dst_transform=profile['transform'], dst_crs=profile['crs'], resampling=resampling)
    return out


def read_product(path, bbox_4326, profile):
    """A factor product resampled (bilinear) onto the target grid; None if absent or empty in the tile."""
    if not os.path.exists(path):
        return None
    arr, tr, crs = read_window(path, bbox_4326, strict_positive=True)
    if not np.isfinite(arr).any():
        return None
    return to_target(arr, tr, crs, profile, Resampling.bilinear)


def main():
    # 1. Tile bbox
    grid = gpd.read_file(GRID_PATH)
    row = grid[grid['grid_id'] == TILE_ID]
    if row.empty:
        sys.exit(f"No grid cell with grid_id {TILE_ID}")
    bbox = tuple(row.geometry.bounds.iloc[0])                     # EPSG:4326
    bbox_3035 = transform_bounds('EPSG:4326', 'EPSG:3035', *bbox)

    os.makedirs(OUT_DIR, exist_ok=True)
    out_path = os.path.join(OUT_DIR, f'RUSLE_{YEAR}_tile_{TILE_ID}.tif')
    if os.path.exists(out_path):
        sys.exit(0)

    # 2. C factor; the crop-cover window defines the target grid
    with rasterio.open(CROP_PATH) as src:
        win = from_bounds(*bbox_3035, src.transform)
        crop = src.read(1, window=win)
        profile = src.profile.copy()
        profile.update(height=crop.shape[0], width=crop.shape[1], transform=src.window_transform(win),
                       dtype='float32', nodata=NODATA, count=2, compress='lzw',
                       tiled=True, blockxsize=256, blockysize=256, BIGTIFF='YES')
    lut = pd.read_csv(CROP_CLASS)
    C = np.full(crop.shape, np.nan, dtype=np.float32)
    for crop_id, c_val in zip(lut['id'], lut['c-factor']):
        C[crop == crop_id] = c_val
    del crop
    valid = ~np.isnan(C)

    # 3. LS factor; its validity is folded into the mask before any factor is applied
    LS, ls_tr, ls_crs = read_window(LS_PATH, bbox, strict_positive=False)
    ls_valid = np.isfinite(LS)
    if not ls_valid.any():
        sys.exit(0)                                               # tile outside the LS extent
    LS = np.nan_to_num(LS, nan=0.0)
    valid &= to_target(ls_valid.astype(np.float32), ls_tr, ls_crs, profile, Resampling.nearest).astype(bool)
    del ls_valid
    if not valid.any():
        sys.exit(0)

    # 4. R factor: annual GloREDa (sum over the monthly layers)
    monthly = [read_window(os.path.join(R_DIR, f), bbox, strict_positive=False)
               for f in sorted(os.listdir(R_DIR)) if f.lower().endswith('.tif')]
    stack = np.stack([m[0] for m in monthly])
    r_tr, r_crs = monthly[0][1], monthly[0][2]
    R = np.nansum(stack, axis=0).astype(np.float32)
    R[np.all(np.isnan(stack), axis=0)] = np.nan
    del stack, monthly
    R = to_target(R, r_tr, r_crs, profile, Resampling.bilinear)

    A = np.ones_like(C)
    np.multiply(A, R, out=A, where=valid)

    # sigma_log: SD (ddof=1) of log(R) over official + alternative R products, valid pixels only
    r_products = [R[valid]]
    del R
    for path in R_ALT:
        alt = read_product(path, bbox, profile)
        if alt is not None:
            r_products.append(alt[valid])
            del alt
    with warnings.catch_warnings():
        warnings.simplefilter('ignore', RuntimeWarning)
        sigma_v = np.nanstd(np.stack([np.log(np.where(p > 0, p, np.nan)) for p in r_products]),
                            axis=0, ddof=1).astype(np.float32)
    del r_products

    # 5. K factor (ESDAC)
    K = read_product(K_PATH, bbox, profile)
    if K is None:
        sys.exit(0)
    np.multiply(A, K, out=A, where=valid)
    del K

    # 6. LS, C, P
    LS = to_target(LS, ls_tr, ls_crs, profile, Resampling.bilinear)
    np.multiply(A, LS, out=A, where=valid)
    del LS
    np.multiply(A, C, out=A, where=valid)
    del C
    if P_FACTOR != 1.0:
        A *= P_FACTOR

    A[~valid] = np.nan
    A[~np.isfinite(A) | (A < 0)] = np.nan
    sigma_v[np.isinf(sigma_v)] = np.nan
    sigma_log = np.full(A.shape, np.nan, dtype=np.float32)
    sigma_log[valid] = sigma_v
    del valid, sigma_v

    # 7. Write
    A[np.isnan(A)] = NODATA
    sigma_log[np.isnan(sigma_log)] = NODATA
    with rasterio.open(out_path, 'w', **profile) as dst:
        dst.write(A, 1)
        dst.write(sigma_log, 2)
        dst.set_band_description(1, 'RUSLE soil loss (Mg/ha/yr)')
        dst.set_band_description(2, 'sigma_log: SD of log(RUSLE) from R-factor product spread')
    print("Written:", out_path)


if __name__ == "__main__":
    main()
