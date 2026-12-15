#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1
v=$1
name="v$v"
shift
if [ "${1:-}" = fresh ]; then name="${name}fresh";set -- --seed 100326; fi
python run.py --config first.json --cad "ribbon$v.json" --out "runs/$name" --profiles B A C --samples 60 --jobs "${JOBS:-16}" "$@"
