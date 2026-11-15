#!/bin/bash
#SBATCH --job-name=erosion_stats_boots
#SBATCH --output=logs/erosion_stats_boots_%j.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=1
#SBATCH --mem=256G
#SBATCH --time=05:00:00

# Step 8: bootstrapped threshold-exceedance statistics (NUTS2 / country x crop) from the pixel samples.
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs

Rscript ../code/erosion_stats_boots.R
