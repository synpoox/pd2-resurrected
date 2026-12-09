#!/bin/sh
# Re-export King Leoric's HD unit and Legacy files from the committed master.
# Usage: final.sh <out dir>   (run from anywhere)
# Needs: TK (toolkit checkout at the pinned toolkit.version), BLENDER (4.5), ASSETKIT_CONFIG (an assetkit.toml whose
# [monster3d] d2r_data points at the donor's extracted game files).
set -e
H=$(cd "$(dirname "$0")/.." && pwd); F=$1; B=${BLENDER:-blender}
: "${TK:?toolkit checkout}" "${ASSETKIT_CONFIG:?assetkit.toml}" "${F:?out dir}"
export ASSETKIT_M3D_BLENDER=$B
mkdir -p "$F"; F=$(cd "$F" && pwd); cd "$TK"
"$B" -b "$H/leoric.blend" -noaudio --python-exit-code 1 --python assetkit/monster3d/blender/author_bl.py -- export "$F/export" > "$F/export.log" 2>&1
py -3 -m assetkit.monster3d author hd --monster "$H/monster.json" "$F/export" "$F/stage" > "$F/hd.log" 2>&1
"$B" -b "$H/leoric.blend" -noaudio --python-exit-code 1 --python assetkit/monster3d/blender/author_bl.py -- render "$H/monster.json" "$F/render" --ss 2 > "$F/render.log" 2>&1
py -3 -m assetkit.monster3d author legacy --monster "$H/monster.json" "$F/render" "$F/data" > "$F/legacy.log" 2>&1
py -3 -m assetkit.monster3d author check --monster "$H/monster.json" "$F/stage" "$F/data" > "$F/check.log" 2>&1 || echo CHECK FAILED
tail -2 "$F/check.log"
