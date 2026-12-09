"""Owner-approved recolour of Leoric's albedo (2026-12-08). Each UV triangle of the master mesh gets a class from its
vertices' dominant bones and rest positions; the old albedo's light and dark become the shading inside each class."""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt
L, S, FLIP = sys.argv[1], sys.argv[2], sys.argv[3] == "flip"
b = np.load(L + "/refine/body.npz"); V, F, UV = b["verts"], b["faces"], b["uv"]
d = np.load(S + "/dom.npz"); names = np.array(list(d["names"]) + ["none"]); dom = np.where(d["dom"] >= 0, d["dom"], len(names) - 1)
sel = np.load(S + "/blade_sel.npy")
bone = names[dom]; z = V[:, 2]
CL = ["robe", "bone", "plate", "gold", "steel", "leather"]
vc = np.zeros(len(V), int)
ivory = ["head", "jaw", "neck_01", "neck_02", "Helmet", "helmet_neck", "L_UpperArm", "L_ForeArm", "L_Wrist", "R_ForeArm", "R_Wrist"]
plate = ["R_UpperArm", "R_Clavicle", "L_Clavicle", "L_armPad", "R_Foot", "L_Foot", "R_kneePad", "L_kneePad", "R_Calf", "L_Calf"]
vc[np.isin(bone, ivory)] = 1; vc[np.isin(bone, plate)] = 2
ribs = (z > 5.5) & (z < 6.6) & (V[:, 1] < -0.15) & (np.abs(V[:, 0] - 0.4) < 0.5); vc[ribs] = 1
vc[z > 7.35] = 3
vc[sel & (z < 3.75)] = 4; vc[sel & (z >= 3.75) & (z < 4.5)] = 3; vc[sel & (z >= 4.5) & (z < 5.5)] = 5; vc[sel & (z >= 5.5)] = 3
fc = np.array([np.bincount(vc[f], minlength=6).argmax() for f in F])
N = 2048; cls = Image.new("L", (N, N), 255); dr = ImageDraw.Draw(cls)
for k in range(len(F)):
    pts = [(u * N, ((1 - v) if FLIP else v) * N) for u, v in UV[k]]
    dr.polygon(pts, fill=int(fc[k]))
cls = np.asarray(cls)
src = Image.open(L + "/texture/albedo.orig.png").convert("RGB"); a = np.asarray(src).astype(np.float32) / 255
hsv = np.asarray(src.convert("HSV")).astype(np.float32) / 255
inn = cls < 255
lum = hsv[..., 2]; shade = np.clip(lum / np.median(lum[inn]), 0.6, 1.4)
base = np.array([(0.12, 0.095, 0.095), (0.80, 0.76, 0.66), (0.62, 0.55, 0.43), (0.62, 0.48, 0.22), (0.55, 0.56, 0.58), (0.22, 0.13, 0.09)], np.float32)
out = np.zeros_like(a)
for k in range(6):
    m = cls == k; out[m] = base[k] * shade[m, None]
pl = cls == 2                                                   # armour: tan, gold trim on its chart edges and raised rims
from scipy.ndimage import binary_erosion
edge = pl & ~binary_erosion(pl, iterations=2)
trim = edge | (pl & (shade > 1.35))
out[trim] = base[3] * shade[trim, None]
robe = cls == 0
out[robe] += np.clip(shade[robe] - 1.15, 0, None)[:, None] * np.array([0.3, 0.2, 0.18])   # lighter tatter edges
glow = inn & (hsv[..., 0] > 0.18) & (hsv[..., 0] < 0.5) & (hsv[..., 1] > 0.25)
out[glow] = a[glow]
idx = distance_transform_edt(~inn, return_distances=False, return_indices=True)
out = out[idx[0], idx[1]]
Image.fromarray((np.clip(out, 0, 1) * 255).astype(np.uint8)).save(L + "/texture/albedo.png")
orm = np.asarray(Image.open(L + "/texture/orm.png")).copy(); met = np.isin(cls, [2, 3, 4])
orm[..., 1][met] = (orm[..., 1][met] * 0.75).astype(np.uint8)
Image.fromarray(orm).save(L + "/texture/orm.png")
np.save(S + "/cls.npy", cls)
print({c: int((cls == k).sum()) for k, c in enumerate(CL)}, "glow", int(glow.sum()), "flip", FLIP)
