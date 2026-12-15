#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
if [ "$#" -eq 0 ]; then set -- 6 7; fi
for v in "$@"; do
  python run.py --config first.json --cad "ribbon$v.json" --out "runs/v$v" --samples 60 --jobs "${JOBS:-12}"
done
