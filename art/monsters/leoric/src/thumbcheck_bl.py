import os; HERE = os.path.dirname(os.path.abspath(__file__))  # this folder: scripts and their .npy/.npz
# per-frame check: angle between the thumb axis and the guard-to-tip vector, every frame of every clip; fail over 30 deg
import bpy, numpy as np, math
from mathutils import Vector
F = HERE + r"/"
sel = np.flatnonzero(np.load(F + "blade_sel.npy")); z0 = np.load(F + "dom.npz")["co"][sel, 2]
guard_i = sel[(z0 >= 3.75) & (z0 < 4.5)]; th = np.load(F + "thumb_rest.npy")
ob = bpy.data.objects["body"]; arm = bpy.data.objects["rig"]; sc = bpy.context.scene; wb = arm.data.bones["R_Wrist"]
rest = np.array([v.co[:] for v in ob.data.vertices]); gax = rest[guard_i].mean(0)
tip_i = sel[np.argmax((rest[sel] - gax) @ (th[1] - th[0]))]
worst = (0, None)
for act in bpy.data.actions:
    arm.animation_data.action = act; a0, a1 = map(int, act.frame_range)
    for f in range(a0, a1 + 1):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); me = ob.evaluated_get(dg).to_mesh()
        g = Vector(np.mean([me.vertices[int(i)].co[:] for i in guard_i], 0)); t = me.vertices[int(tip_i)].co
        M = arm.pose.bones["R_Wrist"].matrix @ wb.matrix_local.inverted()
        thumb = M.to_3x3() @ (Vector(th[1]) - Vector(th[0]))
        ang = math.degrees(thumb.angle(t - g)); ob.evaluated_get(dg).to_mesh_clear()
        if ang > worst[0]: worst = (ang, (act.name, f))
print("THUMB worst %.1f deg at %s -> %s" % (worst[0], worst[1], "FAIL" if worst[0] > 30 else "PASS"))
