#!/bin/bash
#SBATCH --job-name=EROSION_STATS
#SBATCH --output=logs/EROSION_STATS_%A_%a.log
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=64G
#SBATCH --time=10:00:00
#SBATCH --array=0-27

# Step 6: per-country subnational (NUTS2 / ADM2) erosion statistics and pixel samples, one array task per country.
# Large countries may need more memory, e.g. for Finland: sbatch --array=9 --mem=192G erosion_stats.sh
ISO3_CODES=(
    AUT BEL BGR CYP CZE DEU DNK EST ESP FIN
    FRA GBR GRC HRV HUN IRL ITA LTU LUX LVA
    MLT NLD POL PRT ROU SVK SVN SWE
)
ISO3=${ISO3_CODES[$SLURM_ARRAY_TASK_ID]}

cd "$SLURM_SUBMIT_DIR"
mkdir -p logs


echo "Country: $ISO3"
python ../code/erosion_stats.py "$ISO3" --force
