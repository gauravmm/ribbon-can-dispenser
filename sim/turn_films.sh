#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MUJOCO_GL=egl LP_NUM_THREADS=2
dest=../studies/turn
mkdir -p "$dest"
for pair in "v8/B-002 v9/B-002" "v9/A-047 v10/A-047" "v9/C-015 v10/C-015" "v10/B-030 v9/B-030" "v9fresh/A-050 v10fresh/A-045" "v9fresh/C-047 v10fresh/A-044"; do
 pids=()
 for path in $pair; do
  python playback.py "runs/$path" "$dest/${path//\//-}.mp4" --view side --focus 6 7 8 &
  pids+=($!)
 done
 for p in "${pids[@]}";do wait "$p";done
done
