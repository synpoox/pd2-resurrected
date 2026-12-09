#!/bin/sh
# Rig pass 2: master.remake.blend -> master.rig.blend (the shipped master; committed stripped as ../../leoric.blend).
# Needs LEORIC_WORK (the run folder: master.remake.blend, anim/, rig2/islands.npy, rig2/hands.json) and BLENDER.
set -e
H=$(cd "$(dirname "$0")" && pwd); B=${BLENDER:-blender}; W=${LEORIC_WORK:?}
LEO_SMOOTH=30 "$B" -b "$W/master.remake.blend" -noaudio --python "$H/fix_bl.py" -- "$W/rig2/t_fix.blend"
LEO_RPDOWN=0.5 "$B" -b "$W/rig2/t_fix.blend" -noaudio --python "$H/polish2_bl.py" -- "$W/master.rig.blend" \
  neutral walk attack1 attack2 cast gethit death dead
"$B" -b "$W/master.rig.blend" -noaudio --python "$H/../strip_bl.py" -- "$H/../../leoric.blend"
