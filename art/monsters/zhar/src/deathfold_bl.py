# Zhar #3269: death without the paper fold. blender -b zhar.blend -noaudio -P src/deathfold_bl.py (saves in place)
# Cause: the summoner death ends knelt on the heels and doubled over (knees ~166, hips ~150 deg), and the robe skirt is
# skinned only to hip/knee bones, so it folds through itself from the midpoint on. Here the legs buckle (knees <= ~50)
# then the body topples forward with gravity's ease-in, lands prone with nearly straight legs and settles. Pelvis
# pitch, a spine_01 counter-pitch (torso keeps its clip pitch), hips and knees are re-keyed; arms, staff fall (world kept),
# timing and every other bone stay as keys_bl.py left them. The head is held from frame 80 (it snapped 124 -> 177 deg).
# dead becomes death's last frame, so DT ends on DD.
import bpy, math
import numpy as np
from mathutils import Matrix, Vector

rig, body, sc = bpy.data.objects['rig'], bpy.data.objects['body'], bpy.context.scene
P, FR = rig.pose.bones, 100
PEL, SP1 = 'root_main_00_M_JNT', 'spine_01_M_JNT'
LEGS = {s: ('hip_%s_JNT' % s, 'knee_%s_JNT' % s, 'ankle_%s_JNT' % s) for s in 'LR'}
HEAD = ['neck_01_M_JNT', 'neck_02_M_JNT', 'head_M_JNT', 'jaw_M_JNT']
HEAD_HOLD, RELEASE = 80, 9          # frame the head is held from; staff leaves the fist at u .09 (keys_bl DROP_REL)


def ev(keys, u, ease=None):
    """Piecewise curve over u: smoothstep between keys, or `ease` (t -> t) on a segment tagged with a third item."""
    if u <= keys[0][0]:
        return keys[0][1]
    for k0, k1 in zip(keys, keys[1:]):
        if u <= k1[0]:
            t = (u - k0[0]) / (k1[0] - k0[0])
            t = t * t if len(k1) > 2 else t * t * (3 - 2 * t)   # 'g': gravity ease-in (falls faster and faster)
            return k0[1] + (k1[1] - k0[1]) * t
    return keys[-1][1]


# lean of the upward segment (deg, + = top ahead of bottom, he faces -y): thigh = knee->hip, shin = ankle->knee
THIGH = [(0, 0), (.18, 0), (.36, -8), (.76, 84, 'g'), (.82, 80), (.90, 84), (1, 84)]
SHIN = [(0, 0), (.18, 4), (.36, 42), (.76, 88, 'g'), (.82, 86), (.90, 88), (1, 88)]
SIDE = {'L': (0, 2), 'R': (3, -2)}     # (thigh, shin) offsets: the right leg a little more bent
TORSO_END = [(.70, None), (.76, 97), (.82, 93), (.90, 97), (1, 97)]   # torso pitch: clip's until .70, then impact bounce
FWD = [(0, 0), (.36, 0), (.76, -1.3, 'g'), (1, -1.3)]                  # pelvis moves ahead with the topple
W = [(0, 0), (.06, 0), (.20, 1), (1, 1)]                               # blend from the clip's own legs
TOL = [(0, 0), (.15, .45), (.50, .45), (.72, 0), (1, 0)]   # standing/buckling: feet on the floor, the stiff hem may dip this far


def pitch(v):
    return math.degrees(math.atan2(-v.y, v.z))


def rot_about(M, axis_rot, pivot):
    return Matrix.Translation(pivot) @ axis_rot.to_4x4() @ Matrix.Translation(-pivot) @ M


def rx(deg):
    return Matrix.Rotation(math.radians(deg), 3, 'X')


def aim(name, target_dir, w):
    """Turn a bone (world, about its head) so its head->child-head direction blends to target_dir by w."""
    pb = P[name]
    child = {'hip': 'knee', 'kne': 'ankle'}[name[:3]] + name[name.index('_'):]
    cur = (P[child].head - pb.head).normalized()
    d = cur.lerp(target_dir.normalized(), w).normalized()
    pb.matrix = rot_about(pb.matrix, cur.rotation_difference(d).to_matrix(), pb.head.copy())
    bpy.context.view_layer.update()


def seg_dir(lean, lateral):
    a = math.radians(lean)
    return Vector((lateral, math.sin(a), -math.cos(a)))   # top -> bottom of a segment leaning `lean`


def use(name):
    rig.animation_data.action = bpy.data.actions[name]
    rig.animation_data.action_slot = bpy.data.actions[name].slots[0]


# pass 1: the clip as keys_bl.py left it (local bases of every bone, staff world, torso pitch)
use('death')
orig = []
for f in range(FR + 1):
    sc.frame_set(f)
    orig.append({'basis': {pb.name: pb.matrix_basis.copy() for pb in P}, 'staff': P['staff_M_JNT1'].matrix.copy(),
                 'torso': pitch(P['neck_01_M_JNT'].head - P[SP1].head), 'pel': P[PEL].matrix.copy()})
sc.frame_set(0)
lat = {s: [(P[b].head - P[a].head).normalized().x for a, b in zip(LEGS[s], LEGS[s][1:])] for s in 'LR'}   # stance width
pel0 = pitch(orig[0]['pel'].to_3x3().col[1])
ball0 = min(P['ball_%s_JNT' % s].head.z for s in 'LR')
rig.animation_data.action = None

staff = [i for i, m in enumerate(body.data.materials) if m.name == 'zhar_staff'][0]
sv = {v for p in body.data.polygons if p.material_index == staff for v in p.vertices}
keep = np.array([i not in sv for i in range(len(body.data.vertices))])


def pose(f, lift=None):
    """Clip pose of frame f with the new pelvis/spine/legs (and the head hold); lift: ground the body, keep the staff."""
    u = f / FR
    o = orig[f]
    for n, B in o['basis'].items():
        P[n].matrix_basis = B
    if f > HEAD_HOLD:
        for n in HEAD:
            P[n].matrix_basis = orig[HEAD_HOLD]['basis'][n]
    bpy.context.view_layer.update()
    w = ev(W, u)
    at, ash = ev(THIGH, u), ev(SHIN, u)
    T = o['torso'] if u <= .70 else ev([(.70, o['torso'])] + TORSO_END[1:], u)
    # pelvis: pitch halfway between thigh and torso, measured from frame 0; moves ahead with the topple
    dP = w * ((at + T) / 2 - (pitch(o['pel'].to_3x3().col[1]) - pel0))
    pb = P[PEL]
    M = rot_about(pb.matrix, rx(dP), pb.head.copy())
    M.translation.y += w * ev(FWD, u)
    if lift is not None:
        M.translation.z += lift
    pb.matrix = M
    bpy.context.view_layer.update()
    tp = pitch(P['neck_01_M_JNT'].head - P[SP1].head)          # torso pitch now; turn it back to T
    P[SP1].matrix = rot_about(P[SP1].matrix, rx(T - tp), P[SP1].head.copy())
    bpy.context.view_layer.update()
    for s, (hip, knee, _) in LEGS.items():
        aim(hip, seg_dir(at + SIDE[s][0], lat[s][0]), w)
        aim(knee, seg_dir(ash + SIDE[s][1], lat[s][1]), w)
    if lift is not None and f >= RELEASE:
        P['staff_M_JNT1'].matrix = o['staff']
        P['staff_M_JNT1'].scale = (1, 1, 1)
        bpy.context.view_layer.update()


def low_z():
    dg = bpy.context.evaluated_depsgraph_get()
    me = body.evaluated_get(dg).to_mesh()
    z = np.array([v.co.z for v in me.vertices])[keep]
    body.evaluated_get(dg).to_mesh_clear()
    return float(np.percentile(z, 0.3))


# pass 2: ground every frame (lowest body vertices on the floor; smoothed, never below it)
raw = []
for f in range(FR + 1):
    pose(f)
    feet = min(P['ball_%s_JNT' % s].head.z for s in 'LR') - ball0
    raw.append(max(-low_z() - ev(TOL, f / FR), -feet))
raw = np.array(raw)
lift = np.maximum(raw, np.convolve(np.pad(raw, 3, mode='edge'), np.ones(7) / 7, mode='valid'))

# pass 3: key the touched bones on whole frames
BONES = [PEL, SP1, 'staff_M_JNT1'] + [b for s in 'LR' for b in LEGS[s][:2]] + HEAD
keys = {n: [] for n in BONES}
final = None
for f in range(FR + 1):
    pose(f, float(lift[f]))
    for n in BONES:
        keys[n].append((P[n].rotation_quaternion.copy(), P[n].location.copy()))
    if f == FR:
        final = {pb.name: (pb.rotation_quaternion.copy(), pb.location.copy()) for pb in P}


def write(act, frames):
    for n, vs in frames.items():
        for p in ('rotation_quaternion', 'location'):
            for fc in [fc for fc in act.fcurves if fc.data_path == 'pose.bones["%s"].%s' % (n, p)]:
                act.fcurves.remove(fc)
        pb, prev = P[n], None
        for f, (q, l) in vs:
            if prev is not None and q.dot(prev) < 0:
                q = -q
            prev = q
            pb.rotation_quaternion, pb.location = q, l
            pb.keyframe_insert('rotation_quaternion', frame=f, group=n)
            pb.keyframe_insert('location', frame=f, group=n)


use('death')
write(bpy.data.actions['death'], {n: list(enumerate(v)) for n, v in keys.items()})
use('dead')
write(bpy.data.actions['dead'], {n: [(0, v), (FR, v)] for n, v in final.items()})
use('neutral')
for pb in P:
    pb.matrix_basis = Matrix()
bpy.ops.wm.save_mainfile()
print('deathfold: lift %.2f..%.2f, end %.2f' % (lift.min(), lift.max(), lift[-1]))
