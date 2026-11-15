#!/bin/bash
#SBATCH --job-name=mosaic_CLMS
#SBATCH --output=logs/mosaic_CLMS_%j.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=128G
#SBATCH --time=03:00:00

# Step 1: mosaic the CLMS crop-type tiles into one EPSG:3035 COG for the year.
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


YEAR=${YEAR:-2023}
python ../code/mosaic_CLMS.py --year "$YEAR"
