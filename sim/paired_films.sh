#!/bin/bash
set -eu
cd "$(dirname "$0")"
export OPENBLAS_NUM_THREADS=1 MUJOCO_GL=egl LP_NUM_THREADS=2
out=../studies/output
mkdir -p "$out"
for id in B-002 B-040 C-019 B-049 B-059 A-000; do
 for v in 6 7;do
  python playback.py "runs/v$v/$id" "$out/v$v-$id.mp4" --view side --focus 7 8 9 &
  pid[$v]=$!
 done
 wait "${pid[6]}";wait "${pid[7]}"
done
