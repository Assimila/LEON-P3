# LEON P3 STAC

In this directory we create a STAC catalogue for the LEON P3 ouput experimental dataset,
for inclusion in the ESA Project Results Repository (PRR).

PRR requires:

- A STAC collection according to [APEx Data Provider Guidelines](https://esa-apex.github.io/apex_documentation/interoperability/datahosting.html)
- Which must also pass [PRR Collections Specifications](https://eoresults.esa.int/prr_collection_specifications.html)
- And is validated by https://eoresults.esa.int/prr_collection_editor.html

This pilot has the largest output experimental dataset.
Additionally, the tiffs provided by the pilot team are not cloud optimized geotiffs.
Here we assume that you have a directory structure like this:

```bash
$ tree /mnt/d/P3
/mnt/d/P3
├── D2.5_Output_Experimental_Dataset-V2.1-P3_data
│   └── RUSLE_2023_tile_<id>.tif  # originals, as delivered by the pilot team (in sharepoint!)
├── data
│   └── RUSLE_2023_tile_<id>.tif  # COGs written by cog-ify.sh
└── STAC
    ├── catalog.json
    └── soil-erosion
        ├── collection.json
        ├── thumbnail.png
        └── items/
            ├── RUSLE_2023_tile_<id>.json
            └── ...
```

1. Create the directory structure above
2. Create and activate the conda environment
3. run `cog-ify.sh` to create the COGs
4. run `stac-ify.py` to create the STAC catalogue
5. push data/ and STAC/ to the S3 bucket

# create conda environment

```bash
cd STAC
conda env create -f environment.yml
```

make sure to activate the environment

```bash
conda activate LEON-P3-STAC
```

update the environment

```bash
conda env update -f environment.yml
```

# publish to S3 bucket

in Creodias WAW3-2 region

```bash
s3cmd -c s3cfg.txt put -r /mnt/d/P3/data s3://LEON-P3/
s3cmd -c s3cfg.txt put -r /mnt/d/P3/STAC s3://LEON-P3/
```

## Check STAC browser

- https://browser.moregeo.it/external/s3.waw3-2.cloudferro.com/swift/v1/LEON-P3/STAC/catalog.json
