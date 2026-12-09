set -e
B=${BLENDER:-blender}; R=${LEORIC_WORK:?}/remake
$B -b $R/../master.polish.blend -P $R/build2_bl.py -- $R/stage1.blend $R/sword2/sword_baked.blend ${LEORIC_WORK:?}/master.remake.blend $R/final 2>&1 | grep -E "MASTER|REPOSED"
$B -b ${LEORIC_WORK:?}/master.remake.blend -P $R/islands_bl.py -- 200 ${LEORIC_WORK:?}/master.remake.blend 2>&1 | grep -E "ISL (total|below|saved)"
cd ${TK:?}; export ASSETKIT_CONFIG=${LEORIC_WORK:?}/assetkit.toml PYTHONPATH=${TK:?}
rm -rf $R/export $R/stage
$B -b ${LEORIC_WORK:?}/master.remake.blend -noaudio --python-exit-code 1 --python assetkit/monster3d/blender/author_bl.py -- export $R/export 2>&1 | grep -E "^lod"
py -3 -m assetkit.monster3d author hd $R/export $R/stage --monster ${LEORIC_WORK:?}/monster.json 2>&1 | tail -1
