#!/bin/bash
#SBATCH --job-name=mosaic_crops
#SBATCH --output=logs/mosaic_crops_%j.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=120G
#SBATCH --time=03:00:00

# Step 3: merge the reclassified CLMS raster with the UK crop raster into cropcover_<YEAR>.tif.
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


YEAR=${YEAR:-2023}
python ../code/mosaic_crops.py --year "$YEAR"
