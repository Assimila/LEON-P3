Annual soil erosion by water on cropland for the EU27 and the United Kingdom, for conditions circa 2023, produced by LEON Pilot 3 (Nature-Related Financial Risks and Opportunities).

Soil loss is estimated with the Revised Universal Soil Loss Equation (RUSLE), A = R × K × LS × C × P, in megagrams per hectare per year. Rainfall erosivity (R) comes from GloREDa v1.2 (Panagos et al., 2023). Soil erodibility (K) and slope length and steepness (LS) come from the ESDAC European layers (Panagos et al., 2014, 2015). The cover-management factor (C) is assigned from a harmonised 2023 crop-type map (CLMS Crop Type for the EU27 and UKCEH LC+ Crops for the United Kingdom). The support-practice factor (P) is 1, so these layers assume no reduction from conservation practices. Estimates cover mapped agricultural land only.

## Data

- One two-band GeoTIFF per processing tile, covering the EU27 and the United Kingdom together, named `RUSLE_2023_tile_<id>`.
- Band 1 is soil loss. Band 2 is `sigma_log`, the standard deviation of log soil loss from the spread of three R-factor products (GloREDa v1.2, GloREDa v1, and the ESDAC European R-factor). A 95% interval for band 1 is soil loss multiplied by `exp(±1.96 * sigma_log)`. That interval reflects R-factor uncertainty only.
- Data type `float32`; nodata is `-9999` in both bands.
- About 10 m spatial resolution. CRS EPSG:3035 (ETRS89-LAEA).

## Known limitations

- The uncertainty band is a lower bound. It does not include uncertainty in K, LS, or C.
- With P set to 1, conservation practices are not represented.
