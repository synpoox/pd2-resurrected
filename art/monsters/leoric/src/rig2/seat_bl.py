"""seat_bl.py -- out.blend dx,dy,dz : translate the sword island (islands.npy == 2) by the offset."""
import bpy, numpy as np, sys
a=sys.argv[sys.argv.index("--")+1:]; off=np.array(list(map(float,a[1].split(","))))
ob=bpy.data.objects["body"]; lab=np.load(r"C:/pd2r-cache/monster3d/leoric/rig2/islands.npy")
for v in ob.data.vertices:
    if lab[v.index]==2: v.co=(np.array(v.co[:])+off).tolist()
bpy.ops.wm.save_as_mainfile(filepath=a[0])
