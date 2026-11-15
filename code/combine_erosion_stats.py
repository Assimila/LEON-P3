"""
Combine the per-country outputs of erosion_stats.py into Europe-wide tables.

Outputs in outputs/results/erosion_stats/:
    combined_crops_statistics.csv   all admin unit x crop rows
    combined_admin_summary.csv      per admin unit: agricultural extent and % / ha above each threshold
    combined_country_stats.csv      the same per country
    combined_samples.csv            all pixel samples
"""
import os
import sys
import glob

import pandas as pd

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'utils'))
import loadpaths
globals().update(loadpaths.loadpaths())

stats_dir = os.path.join(results_folder, 'erosion_stats')


def read_all(pattern):
    files = sorted(glob.glob(os.path.join(stats_dir, pattern)))
    if not files:
        sys.exit(f"No files matching {pattern} in {stats_dir}")
    print(f"{pattern}: {len(files)} files")
    return pd.concat((pd.read_csv(f) for f in files), ignore_index=True)


def add_shares(out):
    """critical_ha_ras is cumulative (>= 2) and includes the loss pixels (>= 11); the exclusive
    critical band [2, 11) is reported alongside the cumulative one."""
    out['critical_ha']     = out['critical_cum_ha'] - out['loss_ha']
    out['pct_agriculture'] = out['agri_extent_ha'] / out['admin_area_ha'] * 100
    out['agri_pct_crit']   = out['critical_ha'] / out['agri_extent_ha'] * 100
    out['agri_pct_loss']   = out['loss_ha'] / out['agri_extent_ha'] * 100
    return out


crops = read_all('[A-Z][A-Z][A-Z]_crops_statistics.csv')
crops.to_csv(os.path.join(stats_dir, 'combined_crops_statistics.csv'), index=False)

# Admin unit level (admin_area_ha repeats on every crop row of a unit, so take it once)
admin = (crops.groupby(['country_iso3', 'country_iso2', 'admin_id', 'admin_name'], as_index=False)
              .agg(admin_area_ha=('admin_area_ha', 'first'),
                   agri_extent_ha=('extent_ha', 'sum'),
                   critical_cum_ha=('critical_ha_ras', 'sum'),
                   loss_ha=('loss_ha_ras', 'sum')))
add_shares(admin).to_csv(os.path.join(stats_dir, 'combined_admin_summary.csv'), index=False)

# Country level, summed over admin units
country = (admin.groupby(['country_iso3', 'country_iso2'], as_index=False)
                [['admin_area_ha', 'agri_extent_ha', 'critical_cum_ha', 'loss_ha']].sum())
add_shares(country).to_csv(os.path.join(stats_dir, 'combined_country_stats.csv'), index=False)

samples = read_all('samples_[A-Z][A-Z][A-Z].csv')
samples.to_csv(os.path.join(stats_dir, 'combined_samples.csv'), index=False)

print(f"Done: {len(crops):,} admin x crop rows, {len(samples):,} samples, "
      f"{crops['country_iso3'].nunique()} countries")
