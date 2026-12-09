set -e
# Stage 1: generator high poly -> game meshes, UVs and bakes (stage1.blend, bake/*), AO, normal maps flipped to +z
S=${LEORIC_WORK:?}/remake; B=${BLENDER:-blender}; cd $S
BAKE_DEV=GPU $B -b -P build1_bl.py -- $S/stage1.blend 28000 10500 300 0.010 0.007 > build1.log 2>&1; grep -a "LO " build1.log
$B -b -P aobake_bl.py > /dev/null 2>&1
py -3 -c "
import numpy as np; from PIL import Image
for s in ['body','head']:
  a=np.asarray(Image.open('bake/%s_nrm.png'%s).convert('RGB')).astype(np.float32)/255*2-1
  inv=a[...,2]<0; a=np.where(inv[...,None],-a,a)
  Image.fromarray(((a+1)/2*255+0.5).clip(0,255).astype('uint8')).save('bake/%s_nrm.png'%s)"
