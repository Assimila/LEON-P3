"""Mosaic the per-tile GeoTIFFs in a folder into <layer_name>.vrt and <layer_name>.tif (nodata -9999)."""
import os
import sys
import glob
import argparse

from osgeo import gdal

NODATA = -9999

parser = argparse.ArgumentParser()
parser.add_argument("--layer_name", required=True)
parser.add_argument("--target_dir", required=True)
parser.add_argument("--compression", default="LZW", choices=["LZW", "DEFLATE", "ZSTD"])
args = parser.parse_args()

tif_files = sorted(glob.glob(os.path.join(args.target_dir, f"{args.layer_name}_tile_*.tif")))
if not tif_files:
    sys.exit(f"No tiles found in {args.target_dir}")
print(f"{len(tif_files)} tiles")

vrt_path    = os.path.join(args.target_dir, args.layer_name + ".vrt")
mosaic_path = os.path.join(args.target_dir, args.layer_name + ".tif")

# 1. VRT (read directly by erosion_stats.py)
vrt = gdal.BuildVRT(vrt_path, tif_files, options=gdal.BuildVRTOptions(
    srcNodata=NODATA, VRTNodata=NODATA, resolution='highest', resampleAlg='nearest'))
if vrt is None:
    sys.exit("BuildVRT failed")
vrt = None

# 2. Single GeoTIFF
out = gdal.Translate(mosaic_path, vrt_path, options=gdal.TranslateOptions(
    format="GTiff", noData=NODATA,
    creationOptions=[f"COMPRESS={args.compression}", "TILED=YES", "BLOCKXSIZE=512",
                     "BLOCKYSIZE=512", "BIGTIFF=YES", "NUM_THREADS=ALL_CPUS"]))
if out is None:
    sys.exit("Translate failed")
out = None
print("Written:", mosaic_path)
