#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export MUJOCO_GL="${MUJOCO_GL:-egl}"
dest="${1:-../review}"
mkdir -p "$dest"
film() {
 local id=$1
 shift
 python playback.py "runs/combined/$id" "$dest/r2-$id.mp4" --focus "$@"
}
film A-019 6 7 8 9 & a=$!
film B-003 7 8 9 & b=$!
film B-000 7 8 9
wait "$a";wait "$b"
film B-021 7 8 9 & c=$!
film B-022 7 8 9 & d=$!
film C-002 7 8
film C-028 7 8
wait "$c";wait "$d"
