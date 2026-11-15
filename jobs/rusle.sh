#!/bin/bash
#SBATCH --job-name=RUSLE
#SBATCH --output=logs/RUSLE_%A_%a.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=128G
#SBATCH --time=03:00:00
#SBATCH --array=0-152

# Step 4: compute RUSLE for one tile of the processing grid (one array task per tile).
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


python ../code/rusle.py
