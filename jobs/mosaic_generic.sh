#!/bin/bash
#SBATCH --job-name=mosaic_generic
#SBATCH --output=logs/mosaic_generic_%j.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=8
#SBATCH --mem=512G
#SBATCH --time=12:00:00

# Step 5: mosaic the per-tile RUSLE rasters into one VRT (used by erosion_stats.py) and one GeoTIFF.
# Usage: sbatch --export=LAYER_NAME=RUSLE_2023,TARGET_DIR=../outputs/wip/RUSLE_2023 mosaic_generic.sh
cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


[ -z "$LAYER_NAME" ] && echo "ERROR: LAYER_NAME not set." && exit 1
[ -z "$TARGET_DIR" ]  && echo "ERROR: TARGET_DIR not set."  && exit 1

python ../code/mosaic_generic.py --layer_name "$LAYER_NAME" --target_dir "$TARGET_DIR"
