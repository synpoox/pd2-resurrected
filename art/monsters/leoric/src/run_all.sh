#!/bin/sh
# Replays the hand steps on the author's master. Usage: run_all.sh <blender> <author work dir>
# Start from the author's own master.blend (clips phase), not from one these steps already changed.
set -e
BL=$1; W=$2; H=$(cd "$(dirname "$0")" && pwd)
"$BL" -b "$W/master.blend" --python "$H/dom_bl.py"
"$BL" -b "$W/master.blend" --python "$H/fist4_bl.py"
"$BL" -b "$W/master.blend" --python "$H/hang4_bl.py"
"$BL" -b "$W/master.blend" --python "$H/retime2_bl.py"
"$BL" -b "$W/master.blend" --python "$H/thumbcheck_bl.py" | grep THUMB
cp -n "$W/texture/albedo.png" "$W/texture/albedo.orig.png"; cp -n "$W/texture/orm.png" "$W/texture/orm.orig.png"
cp "$W/texture/orm.orig.png" "$W/texture/orm.png"
python "$H/repaint2.py" "$W" "$H" flip
