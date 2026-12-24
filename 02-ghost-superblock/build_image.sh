#!/usr/bin/env bash
set -euo pipefail

OUT_DIR="${1:-dist}"
FLAG_VAL="${CTF_FLAG:-LNMHacks{<conceptual_placeholder>}}"

python3 generate.py --out-dir "${OUT_DIR}" --flag "${FLAG_VAL}"
echo "Built synthetic disk image in ${OUT_DIR}/damaged_volume.img"
