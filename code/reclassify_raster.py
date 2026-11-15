"""Reclassify the CLMS crop-type mosaic to harmonised crop IDs."""
import os
import sys
import argparse

import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import Window

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'utils'))
import loadpaths
globals().update(loadpaths.loadpaths())

parser = argparse.ArgumentParser()
parser.add_argument("--year", type=int, required=True)
YEAR = parser.parse_args().year

IN_RASTER  = os.path.join(base_data, 'CLMS_HRLVLCC_CTY_R10m', f'CLMS_HRLVLCC_CTY_S{YEAR}_R10m_mosaic_cog.tif')
OUT_RASTER = os.path.join(base_data, 'CLMS_HRLVLCC_CTY_R10m', f'CLMS_HRLVLCC_CTY_S{YEAR}_3035_reclass.tif')

table = pd.read_csv(os.path.join(data_folder, 'Crop_classification_merged.csv')).dropna(subset=['class_clms', 'id'])
classes = table['class_clms'].astype(int).values
ids     = table['id'].astype(int).values
max_id  = int(ids.max())

with rasterio.open(IN_RASTER) as src:
    meta = src.meta.copy()
    meta.update(dtype='uint8', count=1, nodata=0, compress='lzw')

    lut = np.zeros(np.iinfo(src.dtypes[0]).max + 1, dtype='uint8')
    for old, new in zip(classes, ids):
        if 0 <= old < len(lut):
            lut[old] = new

    block = 1024
    with rasterio.open(OUT_RASTER, 'w', **meta) as dst:
        for row in range(0, src.height, block):
            for col in range(0, src.width, block):
                win = Window(col, row, min(block, src.width - col), min(block, src.height - row))
                out = lut[src.read(1, window=win)]
                out[(out <= 1) | (out > max_id)] = 0   # IDs 0/1 are not crops
                dst.write(out, 1, window=win)

print("Written:", OUT_RASTER)
