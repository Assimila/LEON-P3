# Pilot 3 – Nature-Related Financial Risks & Opportunities.

Soil erosion by water estimates on agricultural lands in the EU27 and the United Kingdom 

## Steps (run in order)

| Script | ATBD step | Description |
|---|---|---|
| `mosaic_CLMS.sh` | A | Mosaics the CLMS crop-type tiles for the year into one GEOTIFF. |
| `reclassify_raster.sh` | A | Reclassifies CLMS crop classes to the harmonised crop types specified in `Crop_classification_merged.csv`. |
| `mosaic_crops.sh` | A | Merges the reclassified CLMS raster with the UK crop raster. |
| `rusle.sh` | B | Array job, one task per tile: computes RUSLE estimates. |
| `mosaic_generic.sh` | B | Mosaics the RUSLE tiles into a single GeoTIFF. |
| `erosion_stats.sh` | C | Array job, one task per country: computes soil erosion stats at the administrative level. |
| `combine_erosion_stats.sh` | C | Combines per-country summary tables into a single csv. |
| `erosion_stats_boots.sh` | C | Computes mean estimates and CIs of soil erosion threshold, at the administrative level. |


## Required inputs 

### Provided

Under `data/`

| Path | Dataset | Description |
|---|---|---|
| Crop_classification_merged.csv | Crop classification  table | Maps CLMS and UKCEH crop classes to the harmonised crop IDs and gives the C factor of each crop type. |
| slurm_arrays.shp | Processing-tile grid | Polygon grid used to map jobs parallelisation.


### External

The `base_data` folder contains large datasets that are not provided in the repository. To execute the code, the following datasets need to be sourced and stored following the path structure indicated below.


| Path | Dataset | Description |
|---|---|---|
| CLMS_HRLVLCC_CTY_R10m/S2023/ | CLMS high-resolution crop-type tiles | 10 m crop-type map for the EEA39 countries. |
| UKCEH_LandCover_plus/lccm_2023_3035.tif | UKCEH Land Cover plus Crops | UK crop map rasterised to the CLMS grid with the harmonised crop IDs.. |
| GloREDa/ | GloREDa rainfall erosivity | Global rainfall erosivity factor. |
| ESDAC_Global Rainfall Erosivity_2017/GlobalR_NoPol.tif | Global rainfall erosivity (2017) | Alternative R-factor product. |
| ESDAC_R_Factor/Rf_gp1.tif | ESDAC European rainfall erosivity | Alternative R-factor product.|
| K_factorExtr/K_new.tif | ESDAC soil erodibility | K factor applied in the RUSLE product. |
| ESDAC_LS_Factor/EU_LS_Mosaic_100m.tif | ESDAC slope length and steepness | 100 m LS factor in EPSG:3035. |
| NUTS_RG_01M_2021_4326_LEVL_2/NUTS_RG_01M_2021_4326_LEVL_2_cleaned.shp | NUTS 2021 level 2 | Administrative units used for the subnational statistics of EU member states. |
| geoBoundariesCGAZ_ADM2_cleaned_eur.shp | geoBoundaries CGAZ ADM2 | Administrative units used for the subnational statistics of non-EU countries. |


