#!/usr/bin/env bash
# Convert the Pilot 3 RUSLE tiles to COGs.
# Requires the LEON-P3-STAC conda environment (rio on PATH).

set -euo pipefail

src_dir=/mnt/d/P3/D2.5_Output_Experimental_Dataset-V2.1-P3_data
dst_dir=/mnt/d/P3/data

mkdir -p "$dst_dir"

shopt -s nullglob
tiles=("$src_dir"/RUSLE_2023_tile_*.tif)
if ((${#tiles[@]} == 0)); then
  echo "No tiles found in $src_dir" >&2
  exit 1
fi

# rio cogeo validate always exits 0. The summary line is the result.
is_cog() {
  local message
  message=$(rio cogeo validate "$1")
  printf '%s\n' "$message"
  [[ "$message" == *" is a valid cloud optimized GeoTIFF" ]]
}

n=${#tiles[@]}
i=0
for src in "${tiles[@]}"; do
  i=$((i + 1))
  name=$(basename "$src")
  dst="$dst_dir/$name"

  if [[ -f "$dst" ]] && is_cog "$dst"; then
    echo "[$i/$n] skip $name"
    continue
  fi

  echo "[$i/$n] create $name"
  rio cogeo create "$src" "$dst" \
    --cog-profile deflate \
    --overview-resampling average \
    --use-cog-driver \
    --allow-intermediate-compression \
    --co BIGTIFF=YES \
    --co PREDICTOR=3

  if ! is_cog "$dst"; then
    echo "validation failed: $dst" >&2
    exit 1
  fi
done
