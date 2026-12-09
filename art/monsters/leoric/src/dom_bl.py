import os; HERE = os.path.dirname(os.path.abspath(__file__))  # this folder: scripts and their .npy/.npz
import bpy, numpy as np
ob = bpy.data.objects["body"]; me = ob.data; names = [g.name for g in ob.vertex_groups]
dom = np.full(len(me.vertices), -1)
for v in me.vertices:
    if v.groups: dom[v.index] = max(v.groups, key=lambda g: g.weight).group
co = np.array([v.co[:] for v in me.vertices])
np.savez(HERE + r"/dom.npz", dom=dom, names=np.array(names), co=co)
print("DOM", len(me.vertices), len(names))
