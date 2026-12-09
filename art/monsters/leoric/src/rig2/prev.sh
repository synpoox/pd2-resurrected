#!/bin/sh
# preview.sh <blend> <tag> <clip:mode:frames>... : export HD from the blend, render 3 facings at gameplay frames, make GIF + sheet
set -e
export ASSETKIT_CONFIG=C:/pd2r-cache/monster3d/leoric/assetkit.toml
B=$1; TAG=$2; shift 2
A=C:/pd2r-cache/monster3d/leoric/rig2; P=$A/prev/$TAG; TK=${TK:-../d2rAI-toolkit}
rm -rf $P; mkdir -p $P
cd $TK
C:/blender-4.5.17-windows-x64/blender.exe -b "$B" -noaudio --python-exit-code 1 --python assetkit/monster3d/blender/author_bl.py -- export $P/export > $P/export.log 2>&1
python -m assetkit.monster3d author hd --monster C:/pd2r-cache/monster3d/leoric/monster.json $P/export $P/stage > $P/hd.log 2>&1
python C:/pd2r-cache/monster3d/leoric/rig2/frames.py $P "$@"
