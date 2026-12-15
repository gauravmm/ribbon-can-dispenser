#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out=${1:-runs/repeat}
jobs=${JOBS:-6}
python run.py --out "$out/sweep" --samples 24 --jobs "$jobs"
python run.py --out "$out/check" --samples 24 --dt .00025 --profiles single partial packed cycle can_only --jobs "$jobs"
python run.py --config stop_study.json --out "$out/stops" --dt .00025 --samples 24 --jobs "$jobs"
python run.py --config seam_study.json --out "$out/flush" --dt .00025 --samples 24 --jobs "$jobs"
python run.py --out "$out/small_step" --dt .000125 --samples 8 --profiles cycle tall_stop can_only --jobs "$jobs"
