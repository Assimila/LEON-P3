#!/bin/bash
#SBATCH --job-name=combine_erosion_stats
#SBATCH --output=logs/combine_erosion_stats_%j.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=128G
#SBATCH --time=03:00:00

# Step 7: combine the per-country outputs of erosion_stats.py into Europe-wide tables.
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


python ../code/combine_erosion_stats.py
