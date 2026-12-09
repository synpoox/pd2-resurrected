# A1/A2 = vanilla skeleton1 1hs clips, retimed (slow windup, fast strike, impact hold, slow recovery) plus added body weight
import bpy, math
from mathutils import Matrix, Vector, Quaternion
Bn = None
FWD = Vector((0, -1, 0))
arm = bpy.data.objects["rig"]; sc = bpy.context.scene; P = arm.pose.bones
order = [b for b in arm.data.bones if b.parent is None]
i = 0
while i < len(order): order += list(order[i].children); i += 1
names = [b.name for b in order]
Bn = arm.data.bones
def rot_about(pb, p, q):
    pb.matrix = Matrix.Translation(p) @ q.to_matrix().to_4x4() @ Matrix.Translation(-p) @ pb.matrix
    bpy.context.view_layer.update()
def aim(pb, cur, target, w=1.0):
    rot_about(pb, pb.matrix.to_translation(), Quaternion().slerp(cur.rotation_difference(target), w))
def ik(side, foot_target):
    th, ca, ft = P[side + "_Thigh"], P[side + "_Calf"], P[side + "_Foot"]
    fm = ft.matrix.copy()
    H = th.head.copy(); l1, l2 = Bn[side + "_Thigh"].length, Bn[side + "_Calf"].length
    d = foot_target - H; dist = min(d.length, (l1 + l2) * 0.999); u = d.normalized()
    pole = (FWD - u * FWD.dot(u)).normalized()
    a = math.acos(max(-1, min(1, (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist))))
    K_ = H + l1 * (u * math.cos(a) + pole * math.sin(a))
    aim(th, th.matrix.col[1].xyz.normalized(), (K_ - H).normalized())
    aim(ca, ca.matrix.col[1].xyz.normalized(), (H + u * dist - K_).normalized())
    ft.matrix = Matrix.Translation(H + u * dist) @ fm.to_3x3().to_4x4(); bpy.context.view_layer.update()

def io(x): return x * x * (3 - 2 * x)
# (out frame, src frame, ease into this key)
PLAN = {"attack1": [(0, 0, None), (42, 56, io), (56, 72, lambda x: x ** 3), (68, 72, None), (100, 100, lambda x: 1 - (1 - x) ** 2)],
        "attack2": [(0, 0, None), (25, 48, io), (35, 64, lambda x: x ** 3), (47, 64, None), (100, 100, lambda x: 1 - (1 - x) ** 2)]}
def src_of(plan, f):
    for (o0, s0, _), (o1, s1, e) in zip(plan, plan[1:]):
        if o0 <= f <= o1: x = (f - o0) / (o1 - o0); return s0 + (s1 - s0) * (e(x) if e else x)
def weight(plan, f):          # body drop/lean: rises through the strike, holds, eases off in the recovery
    o_w, o_s, o_h, o_r = plan[1][0], plan[2][0], plan[3][0], 100
    if f <= o_w: return -0.15 * io(f / o_w)                       # small rise in the windup
    if f <= o_s: return -0.15 + 1.15 * ((f - o_w) / (o_s - o_w)) ** 2
    if f <= o_h: return 1.0
    return 1 - io(min(1, (f - o_h) / (0.7 * (o_r - o_h))))
for clip, plan in PLAN.items():
    act = bpy.data.actions[clip]; arm.animation_data.action = act; poses = []
    for f in range(101):
        s = src_of(plan, f); sc.frame_set(int(s), subframe=s - int(s)); bpy.context.view_layer.update()
        poses.append([P[n].matrix.copy() for n in names])
    new = bpy.data.actions.new(clip + "_rt"); arm.animation_data.action = new; vals = []
    for pb in P: pb.rotation_mode = "QUATERNION"
    for f, mats in enumerate(poses):
        w = weight(plan, f)
        for n, M in zip(names, mats):
            pb = P[n]
            if n == "cog": M = Matrix.Translation(Vector((0, -0.25 * w, -0.45 * w))) @ M
            pb.matrix = M; bpy.context.view_layer.update()
            if n in ("spine_01", "spine_02"):
                p = pb.matrix.to_translation(); R = Matrix.Rotation(math.radians(9 * w), 4, "X")
                pb.matrix = Matrix.Translation(p) @ R @ Matrix.Translation(-p) @ pb.matrix; bpy.context.view_layer.update()
        for sd in ("L", "R"):
            ik(sd, mats[names.index(sd + "_Foot")].to_translation())
        vals.append({n: (P[n].location.copy(), P[n].rotation_quaternion.copy()) for n in names})
    for f, v in enumerate(vals):
        for n, (lo, q) in v.items():
            P[n].location = lo; P[n].rotation_quaternion = q
            P[n].keyframe_insert("location", frame=f); P[n].keyframe_insert("rotation_quaternion", frame=f)
    old = bpy.data.actions[clip]; name = old.name; bpy.data.actions.remove(old); new.name = name; new.use_fake_user = True
    print("RETIME", clip)
bpy.ops.wm.save_mainfile()
