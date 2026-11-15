"""Merge the reclassified CLMS crop raster and the UK crop raster (same crop IDs) into cropcover_<YEAR>.tif."""
import os
import sys
import argparse

from osgeo import gdal

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'utils'))
import loadpaths
globals().update(loadpaths.loadpaths())

parser = argparse.ArgumentParser()
parser.add_argument("--year", type=int, default=2023)
YEAR = parser.parse_args().year

tif_files = [
    os.path.join(base_data, 'CLMS_HRLVLCC_CTY_R10m', f'CLMS_HRLVLCC_CTY_S{YEAR}_3035_reclass.tif'),
    os.path.join(base_data, 'UKCEH_LandCover_plus', f'lccm_{YEAR}_3035.tif'),
]
mosaic_path = os.path.join(wip_folder, f'cropcover_{YEAR}.tif')

gdal.Warp(mosaic_path, tif_files, format="GTiff", dstSRS="EPSG:3035",
          creationOptions=["COMPRESS=DEFLATE", "TILED=YES", "BIGTIFF=YES"],
          warpOptions=["NUM_THREADS=16"])
print("Written:", mosaic_path)
