import os; HERE = os.path.dirname(os.path.abspath(__file__))  # this folder: scripts and their .npy/.npz
import bpy, sys
sys.path.insert(0, HERE)
from common_arm import *
from mathutils import Vector, Matrix
arm = bpy.data.objects["rig"]; sc = bpy.context.scene; P = arm.pose.bones; wb = arm.data.bones["R_Wrist"]
h0 = (wb.tail_local - wb.head_local).normalized(); T = trail_dir(); ab = arm.data.bones["R_weapon_attach"]; off = Matrix([ab["d2r_offset"][i*4:i*4+4] for i in range(4)]); D0 = (ab.matrix_local @ off).to_3x3().col[1].normalized()
def rot_about(pb, p, q):
    pb.matrix = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p) @ pb.matrix; bpy.context.view_layer.update()
def aim(pb, tgt):
    rot_about(pb, pb.matrix.to_translation(), pb.matrix.col[1].xyz.normalized().rotation_difference(tgt))
for n in ("R_UpperArm", "R_ForeArm", "R_Wrist"): P[n].rotation_mode = "QUATERNION"
for clip in ("neutral", "walk"):
    arm.animation_data.action = bpy.data.actions[clip]; keys = []
    for f in range(101):
        sc.frame_set(f); bpy.context.view_layer.update()
        aim(P["R_UpperArm"], ARM_U); aim(P["R_ForeArm"], ARM_F)
        wr = P["R_Wrist"]; M = (wr.matrix @ wb.matrix_local.inverted()).to_3x3()
        fa = P["R_ForeArm"].matrix.col[1].xyz.normalized()
        rot_about(wr, wr.matrix.to_translation(), align(M @ D0, M @ h0, T, fa))
        keys.append((f, [P[n].rotation_quaternion.copy() for n in ("R_UpperArm", "R_ForeArm", "R_Wrist")]))
    for f, qs in keys:
        for n, q in zip(("R_UpperArm", "R_ForeArm", "R_Wrist"), qs):
            P[n].rotation_quaternion = q; P[n].keyframe_insert("rotation_quaternion", frame=f)
    print("HANG2", clip)
bpy.ops.wm.save_mainfile()
