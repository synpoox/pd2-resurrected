import os; HERE = os.path.dirname(os.path.abspath(__file__))  # this folder: scripts and their .npy/.npz
import bpy, numpy as np, math, sys
sys.path.insert(0, HERE)
from common_arm import *
from mathutils import Vector, Matrix
sel = np.load(HERE + r"/blade_sel.npy")
ob = bpy.data.objects["body"]; me = ob.data; arm = bpy.data.objects["rig"]; wb = arm.data.bones["R_Wrist"]
h = (wb.tail_local - wb.head_local).normalized()
ab = arm.data.bones["R_weapon_attach"]; off = Matrix([ab["d2r_offset"][i*4:i*4+4] for i in range(4)])
D0 = (ab.matrix_local @ off).to_3x3().col[1].normalized()      # the vanilla skeleton1 weapon grip: blade along attach +y
O0 = (OUT - D0 * OUT.dot(D0)).normalized()
S0 = D0.cross(O0).normalized()
G = wb.tail_local + h * EXT                                   # the fist: end of the (extended) hand
grip_old, old_ax = Vector((-1.65, -1.17, 4.85)), Vector((0, 0, -1))   # handle point just above the guard side
R = old_ax.rotation_difference(D0).to_matrix()
for i in np.flatnonzero(sel):
    v = me.vertices[int(i)]; v.co = G + R @ (v.co - grip_old)
new = []
def add(op, **kw):
    op(**kw); o = bpy.context.active_object; new.append(o); return o
def cyl(a, b, r, v=10):
    d = b - a
    add(bpy.ops.mesh.primitive_cylinder_add, vertices=v, radius=r, depth=d.length, location=(a + b) / 2,
        rotation=Vector((0, 0, 1)).rotation_difference(d.normalized()).to_euler())
def ring(c, axis, R_, r):
    add(bpy.ops.mesh.primitive_torus_add, major_radius=R_, minor_radius=r, major_segments=14, minor_segments=6,
        location=c, rotation=Vector((0, 0, 1)).rotation_difference(axis).to_euler())
side = O0.cross(h).normalized()
for s in (-1, 1):                                             # radius and ulna, from the wrist to the palm
    cyl(wb.head_local + side * 0.05 * s, G - h * 0.34 + side * 0.06 * s, 0.045, 8)
# skeletal fist: metacarpals, four curled fingers (3 phalanges, knuckle joints) round the grip, thumb along the grip to the tip
A = D0; Hh = (h - A * h.dot(A)).normalized(); Dd = Hh.cross(A).normalized()
if Dd.dot(O0) < 0: Dd = -Dd                                   # back of the hand faces out
def bone(a, b, r):
    cyl(a, b, r, 8); add(bpy.ops.mesh.primitive_uv_sphere_add, radius=r * 1.25, segments=8, ring_count=5, location=b)
RW = 0.2
base = G - Hh * 0.34 + Dd * 0.04
for off in (0.11, 0.04, -0.03, -0.10):                       # index (guard side) .. pinky (pommel side)
    C = G + A * off
    pt = lambda deg: C + RW * (Dd * math.cos(math.radians(deg)) + Hh * math.sin(math.radians(deg)))
    bone(base + A * off * 0.8, pt(-20), 0.04)                 # metacarpal to the knuckle
    for d0, d1 in ((-20, 60), (60, 130), (130, 190)):
        bone(pt(d0), pt(d1), 0.035)
add(bpy.ops.mesh.primitive_cube_add, size=1, location=base + Hh * 0.12 + Dd * 0.02, rotation=frame(Hh, A).to_euler())
new[-1].scale = (0.3, 0.3, 0.07)
bpy.ops.object.transform_apply(scale=True)
t0 = base + A * 0.16 - Dd * 0.02                              # thumb: metacarpal, then two phalanges lying on the grip
t1 = G + A * 0.17 + Dd * 0.16 - Hh * 0.08
t2 = G + A * 0.30 + Dd * 0.17 - Hh * 0.04
t3 = G + A * 0.42 + Dd * 0.16
bone(t0, t1, 0.04); bone(t1, t2, 0.037); bone(t2, t3, 0.033)
np.save(HERE + r"/thumb_rest.npy", np.array([list(t1), list(t3)]))
lu = {}
for poly in me.polygons:
    for li in poly.loop_indices: lu.setdefault(me.loops[li].vertex_index, me.uv_layers.active.data[li].uv.copy())
near = min((v for v in me.vertices if not sel[v.index]), key=lambda v: (v.co - wb.head_local).length)
uv = lu[near.index]; nv0 = len(me.vertices)
for o in new:
    o.data.materials.clear(); o.data.materials.append(me.materials[0])
    ul = o.data.uv_layers[0] if o.data.uv_layers else o.data.uv_layers.new()
    ul.name = me.uv_layers.active.name
    for d in ul.data: d.uv = uv
    g = o.vertex_groups.new(name="R_Wrist"); g.add(list(range(len(o.data.vertices))), 1.0, "REPLACE")
bpy.ops.object.select_all(action="DESELECT")
for o in new: o.select_set(True)
ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.join()
print("FIST2 added", len(ob.data.vertices) - nv0, "verts; theta0 deg", round(math.degrees(h.angle(D0)), 1))
bpy.ops.wm.save_mainfile()
