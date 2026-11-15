"""Mosaic the CLMS HRL crop-type tiles for one year into a single EPSG:3035 COG clipped to Europe."""
import os
import re
import sys
import argparse

from osgeo import gdal
from rasterio.warp import transform_bounds

sys.path.append(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'utils'))
import loadpaths
globals().update(loadpaths.loadpaths())
globals().update(loadpaths.loadvalues())

parser = argparse.ArgumentParser()
parser.add_argument("--year", type=int, required=True)
YEAR = parser.parse_args().year

clms_folder  = os.path.join(base_data, 'CLMS_HRLVLCC_CTY_R10m')
input_folder = os.path.join(clms_folder, f'S{YEAR}')
vrt_path     = os.path.join(clms_folder, f'CLMS_HRLVLCC_CTY_S{YEAR}_R10m_mosaic.vrt')
vrt_clipped  = os.path.join(clms_folder, f'CLMS_HRLVLCC_CTY_S{YEAR}_R10m_mosaic_clipped.vrt')
output_tif   = os.path.join(clms_folder, f'CLMS_HRLVLCC_CTY_S{YEAR}_R10m_mosaic_cog.tif')

gdal.SetConfigOption("GDAL_NUM_THREADS", "ALL_CPUS")
gdal.SetConfigOption("GDAL_CACHEMAX", "2048")


def fix_crs_to_3035(tif_path, target_epsg=3035):
    """Tiles encode their EPSG in the file name (..._<EPSG>_V01_R00.tif). Warp any non-3035 tile to 3035."""
    fname = os.path.basename(tif_path)
    m = re.search(r'_(\d{5})_V01_R00\.tif$', fname)
    if not m:
        return None
    source_epsg = int(m.group(1).lstrip("0"))
    if source_epsg == target_epsg:
        return tif_path

    corrected = os.path.join(os.path.dirname(tif_path),
                             re.sub(r'_\d{5}_V01_R00\.tif$', '_03035_V01_R00.tif', fname))
    gdal.Warp(corrected, tif_path, options=gdal.WarpOptions(
        srcSRS=f"EPSG:{source_epsg}", dstSRS=f"EPSG:{target_epsg}", resampleAlg="near",
        multithread=True, warpOptions=["NUM_THREADS=ALL_CPUS"],
        creationOptions=["TILED=YES", "COMPRESS=LZW", "BIGTIFF=YES"]))
    os.remove(tif_path)
    return corrected


# 1. Collect tiles, all in EPSG:3035
tif_list = []
for f in os.listdir(input_folder):
    if f.lower().endswith(".tif"):
        corrected = fix_crs_to_3035(os.path.join(input_folder, f))
        if corrected and "_03035_" in os.path.basename(corrected):
            tif_list.append(corrected)
print(f"Using {len(tif_list)} tiles")

# 2. VRT mosaic
gdal.BuildVRT(vrt_path, tif_list,
              options=gdal.BuildVRTOptions(resolution="highest", resampleAlg="nearest"))

# 3. Clip to the European bounding box (given in EPSG:4326)
bbox_3035 = transform_bounds("EPSG:4326", "EPSG:3035", *BBOX_4326_EUR)
gdal.Warp(vrt_clipped, vrt_path, options=gdal.WarpOptions(
    format="VRT", outputBounds=bbox_3035, dstSRS="EPSG:3035", resampleAlg="near",
    multithread=True, warpOptions=["NUM_THREADS=ALL_CPUS"]))

# 4. Write the COG
gdal.Translate(output_tif, vrt_clipped, options=gdal.TranslateOptions(
    format="COG",
    creationOptions=["BIGTIFF=YES", "COMPRESS=LZW", "BLOCKSIZE=512",
                     "OVERVIEWS=IGNORE_EXISTING", "OVERVIEW_RESAMPLING=NEAREST",
                     "NUM_THREADS=ALL_CPUS"]))
print("Written:", output_tif)
