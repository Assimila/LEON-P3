#!/bin/bash
#SBATCH --job-name=reclassify_raster
#SBATCH --output=logs/reclassify_raster_%j.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=64G
#SBATCH --time=03:00:00

# Step 2: reclassify CLMS crop classes to the harmonised crop IDs in Crop_classification_merged.csv.
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1

YEAR=${YEAR:-2023}
python ../code/reclassify_raster.py --year "$YEAR"
