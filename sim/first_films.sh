#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MUJOCO_GL="${MUJOCO_GL:-egl}"
dest="${1:-../review}"
mkdir -p "$dest"
film() {
  local id=$1
  shift
  python playback.py "runs/first/$id" "$dest/turn-$id.mp4" --focus "$@"
}
film A-001 6 7 8 9 & a=$!
film A-019 6 & b=$!
film B-003 7 8 9
film B-000 7 8 9
wait "$a"; wait "$b"
film C-000 7 8 & c=$!
film C-002 7 8 & d=$!
film B-011 2
film B-059 8 9
wait "$c"; wait "$d"
film C-028 7 8
film B-002 7 8 9
