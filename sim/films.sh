#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MUJOCO_GL="${MUJOCO_GL:-egl}"
dest="${1:-../review}"
mkdir -p "$dest"
film() {
  local id=$1 src=$2
  shift 2
  python playback.py "runs/$src" "$dest/$id.mp4" "$@"
}
film healthy check/cycle-000 --focus 7 8 &
a=$!
film jam check/cycle-002 --focus 7 8 &
b=$!
film seam check/cycle-005 --focus 6 &
c=$!
film escape sweep/can_only-001 --start 12.76 --speed 0.25 --focus 12
film height sweep/shoulders-006 --start 9.40 --speed 0.25 --focus 9
film entry small_step/cycle-000 --focus 11
wait "$a"; wait "$b"; wait "$c"
