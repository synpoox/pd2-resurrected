"""4x tile atlases for a pd2_25d_stage overlay (#2323, 2.5D phase 2A): pinned Real-ESRGAN through MXL2012-D2R's own
maps_upscale, a content-addressed cache, and a check of every atlas cell.

    py -3 tools/pd2_25d_upscale.py atlas --mxl MXL --esrgan EXE --export DIR --cache DIR --out NEW_DIR
    py -3 tools/pd2_25d_upscale.py check --export DIR --up DIR

`atlas` reads the 1x atlases `pd2_25d_stage.py build --export DIR` wrote (MXL's exchange format: <name>_atlas.png and its
tile table <name>_atlas.json) and writes OUT/<name>_atlas.png at 4x plus a copy of each table, the folder
`pd2_25d_stage.py build --albedo OUT` builds from; an atlas left out falls back to 1x there. The picture is MXL
maps_upscale.upscale_atlas (Real-ESRGAN x4plus tile by tile, floor diamonds in a lattice of themselves, Lanczos alpha,
colour back-projected to the classic pixels); nothing here draws. Before it runs, the exe and model files must match PINS.

Cache: one entry per atlas under CACHE/objects/, keyed by the sha256 of the atlas, its table, the pins, the MXL upscale
code, the runtime and the Vulkan devices. A reused entry is used only when its picture's sha256 equals the one recorded
when it was made; else it is upscaled again. Either way every cell is checked (check_atlas): no missing cell, no alpha
lost, no alpha outside the cells, no dark or bright edge halo, no seam where a floor tile meets its neighbours.
A floor cell that fails is drawn again first (floor_cell, #2430: MXL's lattice and back-projection with their seam causes
fixed, alpha held to the art); the cache keeps MXL's picture, so the redraw runs on every build and passing cells, as
in every map built before #2430, come out byte for byte as before.
An atlas not in the cache still sends only pictures never seen before to Real-ESRGAN: its raw output per tile is kept
under CACHE/tiles/ (tile_cache, #2440), so DS1 variants that share a tile set share the GPU work.
OUT/upscale.json records the pins, licences, runtime, devices and every input and output by sha256 (no paths, no time).

The pictures stay outside Git (docs/research/pd2-original-maps-25d/phase2a-4x.md).
MXL2012-D2R (https://github.com/Nugwa628/mxl2012-d2r, MIT, Copyright (c) 2026 mxl2012-d2r contributors; see NOTICE.md):
maps_upscale runs from the checkout; FLOOR_W/FLOOR_H and the lattice offsets below follow its tools/maps_upscale.py.
"""
import argparse
import contextlib
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True  # the MXL checkout stays read-only
METHOD, SCALE = "esrgan:realesrgan-x4plus", 4
PINS = {  # Real-ESRGAN v0.2.5.0, realesrgan-ncnn-vulkan-20220424-windows.zip (45474481 bytes), files as unpacked
    "realesrgan-ncnn-vulkan.exe": "07e49f7cbb4ede01ae4dd4c399d3a7e5846e3d2085c3128eff881e55cb7b1a0c",
    "vcomp140.dll": "8f72ef2e483465444b2059fc6744d6cb22cd8d8a27f6fa56befd2a42dcd0f78b",
    "models/realesrgan-x4plus.bin": "713ee713b0353afaa27976f0563a64a5043bd70b9bd8936c2e26e25ebcdbcddf",
    "models/realesrgan-x4plus.param": "35330ececcea33b6c397a72548e788d5d53becee4734c50b7fada36e89f10a86",
}
TOOL = {"name": "realesrgan-ncnn-vulkan", "release": "Real-ESRGAN v0.2.5.0 (realesrgan-ncnn-vulkan-20220424-windows.zip)",
        "model": "realesrgan-x4plus", "tile_size": "auto (-t 0)", "gpu": "auto (-g default)",
        "licenses": {"realesrgan-ncnn-vulkan": "MIT (Xintao Wang)", "Real-ESRGAN models": "BSD-3-Clause (Xintao Wang)",
                     "ncnn": "BSD-3-Clause (Tencent)", "vcomp140.dll": "Microsoft VC++ redistributable"}}
MXL_CODE = ("tools/maps_upscale.py", "tools/monster_upscale.py", "tools/projtemp.py")
FLOOR_W, FLOOR_H = 160, 80          # MXL maps_upscale: a floor tile's diamond
ALPHA_LOSS_MAX = 0.02               # share of a cell's classic opaque pixels that may come out under half alpha
HALO_MAX = 8.0                      # mean luminance shift (levels) of a cell's 4x edge band against its classic pixels
SEAM_MAX = 1.5                      # floor: mean step across neighbour joins at 4x over the classic art's
FLOOR_GROWN = 2                     # MXL sprite_scene write_floor: solid_edges(rgba, min(2, PAD - 1))


class UpscaleError(SystemExit):
    def __init__(self, msg):
        super().__init__("pd2_25d_upscale: " + msg)


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def load(p) -> np.ndarray:
    from PIL import Image
    with Image.open(p) as im:
        return np.array(im.convert("RGBA"))


# ---- checks (no MXL needed) --------------------------------------------------------------------------------------------
def cells(table: dict):
    for name in sorted(table["tiles"]):
        t = table["tiles"][name]
        (ax, ay), r = t["atlas_xy"], t["sprite_rect"]
        yield name, ax, ay, r[2] - r[0], r[3] - r[1]


def _lum(rgb: np.ndarray) -> np.ndarray:
    return rgb[..., :3].astype(np.float32) @ np.array([0.299, 0.587, 0.114], np.float32)


def _grow(m: np.ndarray, n: int) -> np.ndarray:
    for _ in range(n):
        p = np.pad(m, 1)
        m = m | p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]
    return m


def is_floor(px: np.ndarray) -> bool:
    h, w = px.shape[:2]
    return abs(w - FLOOR_W) <= 1 and abs(h - FLOOR_H) <= 1


def seam_ratio(big: np.ndarray, small: np.ndarray) -> float:
    """How much harder a floor tile's 4x picture steps where it meets its neighbours than the classic art does:
    cross_step(big) / cross_step(small). About 1 or under is as seamless as classic (an upscaler softens a step); edges
    that do not continue into the next cell (a tile upscaled without its neighbours, a brightness drift) raise it.
    A line of made-up edge colour on both sides of a join is the edge halo check's."""
    s = big.shape[0] // small.shape[0]
    return cross_step(big, s) / max(cross_step(small, 1), 0.5)


def cross_step(px: np.ndarray, s: int) -> float:
    """Mean luminance step between neighbouring pixels of the centre copy and another copy, in a lattice of the tile."""
    lum, owner = lattice(px, s)
    steps = []
    for d1, d2, o1, o2 in ((lum[:, 1:], lum[:, :-1], owner[:, 1:], owner[:, :-1]),
                           (lum[1:], lum[:-1], owner[1:], owner[:-1])):
        m = (o1 >= 0) & (o2 >= 0) & (o1 != o2) & ((o1 == 0) | (o2 == 0))
        steps.append(np.abs(d1 - d2)[m])
    c = np.concatenate(steps)
    return float(c.mean()) if c.size else 0.0


def lattice(px: np.ndarray, s: int) -> tuple:
    """(luminance, owner copy) of a floor tile drawn `s` x, laid in a 3 x 3 canvas of itself on the floor grid (cells
    FLOOR_W x FLOOR_H classic pixels apart on the diagonals); the centre copy is 0 and owns its pixels, -1 is no copy."""
    h, w = px.shape[:2]
    H, W = h * 3, w * 3
    lum, owner = np.zeros((H, W), np.float32), np.full((H, W), -1, np.int32)
    L, op = _lum(px), px[..., 3] > 0
    k = 0
    for a in (0, -1, 1, -2, 2):          # the centre copy first: it owns its pixels
        for b in (0, -1, 1, -2, 2):
            ox, oy = w + (a + b) * (FLOOR_W // 2 * s), h + (a - b) * (FLOOR_H // 2 * s)
            x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + w, W), min(oy + h, H)
            if x0 >= x1 or y0 >= y1:
                continue
            m = op[y0 - oy:y1 - oy, x0 - ox:x1 - ox] & (owner[y0:y1, x0:x1] < 0)
            lum[y0:y1, x0:x1][m] = L[y0 - oy:y1 - oy, x0 - ox:x1 - ox][m]
            owner[y0:y1, x0:x1][m] = k
            k += 1
    return lum, owner


def art_alpha(alpha: np.ndarray, op: np.ndarray, scale: int) -> np.ndarray:
    """A floor cell's 4x alpha held to its art grown 1 pixel. MXL gives every cell whose alpha is nearly the classic
    diamond (is_diamond: 93% overlap) the whole diamond, so a diamond with a notch (a roof corner, a broken edge) got
    alpha over the notch; a full diamond is inside that growth, so it keeps its exact diamond."""
    return np.minimum(alpha, np.kron(_grow(op, 1), np.ones((scale, scale), bool)) * np.uint8(255))


def floor_canvas(px: np.ndarray, own: bool = False) -> np.ndarray:
    """The tile in a lattice of itself on the floor grid, out to the canvas corners (no image edge in it), overlaps kept
    by the first copy in one fixed order: the canvas repeats on the floor grid, so its 4x does too. `own` puts the centre
    copy first (#2435): a tile whose edges do not continue into each other (Act 4 lava, a bright crack on one edge only)
    has its rim replaced by its neighbour's art in the repeating order, a bright or dark halo against its own art."""
    h, w = px.shape[:2]
    can = np.zeros((h * 3, w * 3, 4), np.uint8)
    order = [(a, b) for a in range(-4, 5) for b in range(-4, 5)]
    for a, b in sorted(order, key=lambda t: t != (0, 0)) if own else order:
        ox, oy = w + (a + b) * (FLOOR_W // 2), h + (a - b) * (FLOOR_H // 2)
        x0, y0, x1, y1 = max(ox, 0), max(oy, 0), min(ox + w, w * 3), min(oy + h, h * 3)
        if x0 >= x1 or y0 >= y1:
            continue
        src, dst = px[y0 - oy:y1 - oy, x0 - ox:x1 - ox], can[y0:y1, x0:x1]
        m = (src[..., 3] > 0) & (dst[..., 3] == 0)
        dst[m] = src[m]
    return can


def floor_cell(px: np.ndarray, scale: int, M, up, own: bool = False) -> np.ndarray:
    """A floor cell that fails its check at 4x, drawn again: MXL maps_upscale's floor treatment (`M`, the module;
    `up(rgba)` its colour upscaler) with its causes fixed. MXL lays the lattice by the tile's own height (79 rows, so the
    neighbours sit 39 rows off, not the floor grid's 40) and back-projects the colour over the atlas, where only the
    classic art is known: the 4x diamond's rim past the art keeps the upscaler's colour while its neighbour's art is
    corrected, a step at every join; its 3 x 3 lattice also leaves the canvas corners empty and lets the centre win
    every overlap, so the canvas does not repeat. Here the lattice is the floor grid (lattice()), fills the canvas and
    repeats on it, and the colour is back-projected in it, where the rim is the neighbour's art. Flat art (a classic join step under the seam floor, 0.5) is low-passed
    by one 4x pixel first: Real-ESRGAN draws a grain of about 0.8 levels a pixel on it that the art does not have.
    Alpha: MXL's, held to the art (art_alpha). `own` (#2435): the centre copy owns its pixels (floor_canvas)."""
    from PIL import Image, ImageFilter
    h, w = px.shape[:2]

    can = floor_canvas(px, own)
    rgb = up(can)[..., :3]
    if cross_step(px, 1) < 0.5:
        rgb = np.asarray(Image.fromarray(rgb).filter(ImageFilter.GaussianBlur(1)))
    weight = np.kron(can[..., 3], np.ones((scale, scale), np.uint8))
    col = M.backproject(np.dstack([rgb, weight]), can)[h * scale:2 * h * scale, w * scale:2 * w * scale, :3]
    alpha = M.diamond_alpha(h, w, scale) if M.is_diamond(px) else M.mu.alpha_up(px[..., 3], scale)
    return np.dstack([col, art_alpha(alpha, px[..., 3] > 0, scale)])


def repair(small: np.ndarray, big: np.ndarray, table: dict, scale: int, redraw) -> list:
    """Floor cells of `big` that fail check_cell, drawn again by redraw(classic rgba) in place -> their names. A cell the
    redraw still fails is drawn once more by redraw(rgba, own=True); every cell that passes after the first keeps it."""
    grown = FLOOR_GROWN if table.get("atlas", "").endswith("_floor") else 0
    done = []
    for tile, ax, ay, w, h in cells(table):
        S = small[ay:ay + h, ax:ax + w]
        B = big[ay * scale:(ay + h) * scale, ax * scale:(ax + w) * scale]
        if is_floor(S) and check_cell(tile, S, B, scale, grown)[0]:
            B[...] = redraw(S)
            if check_cell(tile, S, B, scale, grown)[0]:      # #2435: still failing, so draw it with its own rim
                B[...] = redraw(S, own=True)
            done.append(tile)
    return done


def check_atlas(small: np.ndarray, big: np.ndarray, table: dict, scale: int) -> tuple:
    """-> (problems, stats) of a `scale` x picture of `small` with tile table `table` (MXL's <name>_atlas.json)."""
    name = table.get("atlas", "?")
    h0, w0 = small.shape[:2]
    if big.shape[:2] != (h0 * scale, w0 * scale):
        return [f"{name}: {big.shape[1]} x {big.shape[0]}, not {scale} x {w0} x {h0}"], {}
    problems, inside, seams, halos = [], np.zeros(big.shape[:2], bool), [], []
    # a map's floor atlas carries 2 texels of alpha grown past the art (MXL sprite_scene solid_edges), which the 4x
    # diamond replaces with its own edge: alpha is held to the art inside that growth
    grown = FLOOR_GROWN if name.endswith("_floor") else 0
    for tile, ax, ay, w, h in cells(table):
        S = small[ay:ay + h, ax:ax + w]
        B = big[ay * scale:(ay + h) * scale, ax * scale:(ax + w) * scale]
        inside[ay * scale:(ay + h) * scale, ax * scale:(ax + w) * scale] = True
        p, seam, halo = check_cell(f"{name}/{tile}", S, B, scale, grown)
        problems += p
        seams += [seam] if seam is not None else []
        halos += [halo] if halo is not None else []
    if (big[..., 3][~inside] > 0).any():
        problems.append(f"{name}: alpha outside every cell")
    stats = {"tiles": len(table["tiles"]), "floor_tiles": len(seams),
             "seam_ratio_max": round(max(seams), 3) if seams else None,
             "halo_max": round(max(halos), 2) if halos else None}
    return problems, stats


def check_cell(label: str, S: np.ndarray, B: np.ndarray, scale: int, grown: int) -> tuple:
    """-> (problems, seam ratio or None, halo shift or None) of one cell: classic S, its `scale` x picture B."""
    problems, seam, halo = [], None, None
    op = S[..., 3] > 0
    h, w = op.shape
    if not op.any():
        return problems, seam, halo
    if not (B[..., 3] > 0).any():
        return [f"{label}: missing cell (no alpha at {scale}x)"], seam, halo
    box = B[..., 3].reshape(h, scale, w, scale).astype(np.float32).mean((1, 3))
    core = ~_grow(~op, grown)
    lost = float((core & (box < 128)).sum() / max(core.sum(), 1))
    if lost > ALPHA_LOSS_MAX:
        problems.append(f"{label}: alpha lost on {lost:.1%} of its pixels")
    if ((B[..., 3] > 0) & ~np.kron(_grow(op, 2), np.ones((scale, scale), bool))).any():
        problems.append(f"{label}: alpha outside its art")
    bop = B[..., 3] > 0
    clear = np.pad(~bop, 1, constant_values=True)    # the cell's border counts as transparent
    band = bop & _grow(clear, scale)[1:-1, 1:-1] & np.kron(op, np.ones((scale, scale), bool))
    if band.sum() >= 4 * scale:
        shift = float((_lum(B) - np.kron(_lum(S), np.ones((scale, scale), np.float32)))[band].mean())
        halo = abs(shift)
        if halo > HALO_MAX:
            problems.append(f"{label}: {'dark' if shift < 0 else 'bright'} edge halo ({shift:+.0f} levels)")
    if is_floor(S):
        seam = seam_ratio(B, S)
        if seam > SEAM_MAX:
            problems.append(f"{label}: seam where it meets its neighbours (step ratio {seam:.2f})")
    return problems, seam, halo


# ---- pins, runtime, cache ----------------------------------------------------------------------------------------------
def check_pins(exe: Path) -> dict:
    root = Path(exe).parent
    missing = [rel for rel in PINS if not (root / rel).is_file()]
    if missing:
        raise UpscaleError(f"pinned file missing: {', '.join(missing)} beside {exe}")
    got = {}
    for rel, want in PINS.items():
        got[rel] = sha(root / rel)
        if got[rel] != want:
            raise UpscaleError(f"{rel} is not the pinned build (sha256 {got[rel]}, want {want})")
    return got


def devices(exe: Path) -> list:
    """The Vulkan devices the exe lists (it picks one itself: TOOL['gpu']), from a run on a 4 x 4 picture."""
    from PIL import Image
    if os.environ.get("PD2R_ESRGAN_OWNER_RUN") != "1":   # #3090: the probe is a Real-ESRGAN run on the GPU too
        raise UpscaleError("the device probe runs Real-ESRGAN: GPU upscales are off (owner rule); pass --devices, or "
                           "only the owner sets PD2R_ESRGAN_OWNER_RUN=1 for one run")
    with tempfile.TemporaryDirectory(prefix="l2323_dev_") as tmp:
        src, dst = Path(tmp) / "a.png", Path(tmp) / "b.png"
        Image.new("RGB", (4, 4)).save(src)
        r = subprocess.run([str(exe), "-i", str(src), "-o", str(dst), "-n", TOOL["model"], "-s", "4", "-f", "png"],
                           cwd=str(Path(exe).parent), capture_output=True, text=True)
        if r.returncode or not dst.is_file():
            raise UpscaleError("Real-ESRGAN did not run:\n" + (r.stdout + r.stderr)[-2000:])
    return sorted({m.group(1) for m in re.finditer(r"^\[(\d+ [^\]]+)\]\s+queue", r.stderr, re.M)})


def runtime() -> dict:
    import PIL
    return {"python": platform.python_version(), "numpy": np.__version__, "pillow": PIL.__version__,
            "os": f"{platform.system()} {platform.release()}"}


def cache_key(png: Path, js: Path, env: dict) -> str:
    return hashlib.sha256(json.dumps({"png": sha(png), "json": sha(js), **env}, sort_keys=True).encode()).hexdigest()


def cached(cache: Path, key: str):
    """The cached picture of `key`, or None when absent or its sha256 is not the recorded one."""
    pic, rec = cache / "objects" / (key + ".png"), cache / "objects" / (key + ".json")
    if not (pic.is_file() and rec.is_file()):
        return None
    if sha(pic) != json.loads(rec.read_text("utf-8")).get("sha256"):
        print(f"cache entry {key[:12]} failed its hash; upscaling again", flush=True)
        return None
    return pic


def store(cache: Path, key: str, src: Path):
    obj = cache / "objects"
    obj.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src, obj / (key + ".png"))
    (obj / (key + ".json")).write_text(json.dumps({"sha256": sha(src)}) + "\n", encoding="utf-8")


def tile_cache(cache: Path, env: dict, run):
    """run(rgbs, model, esrgan) -> MXL monster_upscale._esrgan, with each picture's Real-ESRGAN output kept under
    CACHE/tiles/ (#2440), keyed by its pixels, the model and `env` (pins, MXL code, runtime, devices). A floor tile's
    picture is its lattice canvas, so the floor/wall mode is in the pixels. Only pictures not seen before go to the exe,
    in one call, under the GPU lock; an entry that does not decode as a PNG (a torn write) is drawn again.
    Every step past the exe (crop, alpha, bleed, back-projection, the #2430 redraw) runs after the store."""
    env = json.dumps(env, sort_keys=True)
    stats = {"tiles": 0, "drawn": 0}

    def cached_run(rgbs, model, esrgan):
        from PIL import Image
        keys = [hashlib.sha256(f"{r.shape}|{model}|{hashlib.sha256(r.tobytes()).hexdigest()}|{env}".encode()).hexdigest()
                for r in rgbs]
        paths = [cache / "tiles" / k[:2] / (k + ".png") for k in keys]
        def read(p):
            try:
                with Image.open(p) as im:
                    return np.asarray(im.convert("RGB"))
            except (OSError, ValueError):
                return None
        out, todo = [read(p) for p in paths], []
        if any(o is None for o in out):
            if os.environ.get("PD2R_ESRGAN_OWNER_RUN") != "1":   # #3090: no GPU upscale without the owner's own go
                raise UpscaleError(f"{sum(o is None for o in out)} of {len(out)} tiles are not in {cache / 'tiles'}; GPU "
                                   "upscales are off (owner rule): only the owner sets PD2R_ESRGAN_OWNER_RUN=1 for one run")
            with gpu_lock(cache):
                out = [read(p) if o is None else o for p, o in zip(paths, out)]   # another lane may have drawn them
                todo = [i for i, o in enumerate(out) if o is None]
                for i, big in zip(todo, run([rgbs[i] for i in todo], model, esrgan) if todo else []):
                    paths[i].parent.mkdir(parents=True, exist_ok=True)
                    tmp = paths[i].with_suffix(f".{os.getpid()}.tmp")
                    Image.fromarray(big, "RGB").save(tmp, format="PNG")
                    try:
                        os.replace(tmp, paths[i])
                    except PermissionError:      # another lane has the entry open: it is stored already
                        tmp.unlink(missing_ok=True)
                    out[i] = big
        stats["tiles"] += len(rgbs)
        stats["drawn"] += len(todo)
        return out

    cached_run.stats = stats
    return cached_run


@contextlib.contextmanager
def gpu_lock(cache: Path):
    """One Real-ESRGAN run at a time per cache (every checkout and lane shares the GPU): an OS file lock on
    CACHE/esrgan.lock, released at once if the holder dies."""
    cache.mkdir(parents=True, exist_ok=True)
    with open(cache / "esrgan.lock", "a+b") as f:
        waited = False
        while True:
            try:
                if os.name == "nt":
                    import msvcrt
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if not waited:
                    print("another Real-ESRGAN run holds the GPU; waiting", flush=True)
                    waited = True
                time.sleep(2)
        try:
            yield
        finally:
            if os.name == "nt":
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)


def esrgan_env(a) -> dict:
    """The tile key's env. --devices (the caller's one probe per build, #2467) skips the probe run, so a fully cached
    upscale starts no Real-ESRGAN process."""
    mxl = Path(a.mxl)
    probed = getattr(a, "devices", None)
    return {"pins": check_pins(Path(a.esrgan)), "method": METHOD, "scale": SCALE, "runtime": runtime(),
            "devices": json.loads(probed) if probed else devices(Path(a.esrgan)),
            "mxl": {rel: sha(mxl / rel) for rel in MXL_CODE}}


# ---- commands ----------------------------------------------------------------------------------------------------------
def atlas(a, upscale=None, redraw=None) -> dict:
    """upscale(png, table) -> 4x rgba: MXL maps_upscale.upscale_atlas by default (tests pass their own); redraw(px) ->
    a floor cell that fails its check drawn again (floor_cell by default; tests: none, or their own; own=True: #2435)."""
    exp, out, cache = Path(a.export), Path(a.out), Path(a.cache)
    if out.exists() and any(out.iterdir()):
        raise UpscaleError(f"--out {out} is not empty; a clean run needs a new folder")
    tables = sorted(exp.glob("*_atlas.json"))
    if not tables:
        raise UpscaleError(f"--export {exp} has no <name>_atlas.json (pd2_25d_stage.py build --export)")
    if upscale is None:
        mxl = Path(a.mxl)
        env = esrgan_env(a)
        work = cache / "tmp"
        work.mkdir(parents=True, exist_ok=True)
        # MXL projtemp, on import, points this process's temp folder into the MXL checkout (or MXL_TMP): undo it after;
        # the upscaler gets its own work folder (esr["work"])
        saved = {k: os.environ.get(k) for k in ("MXL_TMP", "TMPDIR", "TEMP", "TMP")}, tempfile.tempdir
        os.environ["MXL_TMP"] = str(work.resolve())
        sys.path.insert(0, str(mxl / "tools"))
        try:
            import maps_upscale
        finally:
            for k, v in saved[0].items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            tempfile.tempdir = saved[1]
        esr = {"exe": str(Path(a.esrgan).resolve()), "work": str(work.resolve())}
        # MXL's colour_up calls its module's _esrgan: point it at the per-tile store (the MXL files stay as they are)
        tiles = maps_upscale.mu._esrgan = tile_cache(cache, env, maps_upscale.mu._esrgan)

        def upscale(png, table):
            return maps_upscale.upscale_atlas(png, table, SCALE, METHOD, esr, log=lambda *_: None)

        def redraw(px, own=False):
            return floor_cell(px, SCALE, maps_upscale, lambda c: maps_upscale.mu.upscale([c], SCALE, METHOD, esr)[0], own)
    else:
        env = {"pins": {}, "method": "test", "scale": SCALE}
        tiles = None
    from PIL import Image
    out.mkdir(parents=True, exist_ok=True)
    done, problems, reused = {}, [], 0
    for js in tables:
        name = js.name[:-len("_atlas.json")]
        png = exp / (name + "_atlas.png")
        if not png.is_file():
            raise UpscaleError(f"{name}: the table has no picture {png.name}")
        table = json.loads(js.read_text("utf-8"))
        key = cache_key(png, js, env)
        dest = out / png.name
        hit = cached(cache, key)
        if hit:
            shutil.copyfile(hit, dest)
            reused += 1
        else:
            Image.fromarray(upscale(png, table), "RGBA").save(dest)
            store(cache, key, dest)   # MXL's picture: the redrawn cells are drawn again on every run
        shutil.copyfile(js, out / js.name)
        small, big = load(png), load(dest)
        fixed = repair(small, big, table, SCALE, redraw) if redraw else []
        if fixed:
            Image.fromarray(big, "RGBA").save(dest)
        p, stats = check_atlas(small, big, table, SCALE)
        if fixed:
            stats["redrawn"] = fixed
        problems += p
        done[name] = {"in_png": sha(png), "in_json": sha(js), "key": key, "out_png": sha(dest), **stats}
    if problems:
        raise UpscaleError("the 4x atlases fail their checks:\n  " + "\n  ".join(problems[:40]))
    manifest = {"schema": "pd2r.25d-upscale/1", "method": env["method"], "scale": SCALE, "tool": TOOL,
                **{k: env[k] for k in ("pins", "runtime", "devices", "mxl") if k in env}, "atlases": done}
    (out / "upscale.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    drawn = f"; Real-ESRGAN drew {tiles.stats['drawn']} of {tiles.stats['tiles']} tiles" if tiles else ""
    print(f"{len(done)} atlases, {reused} from the cache (hash checked){drawn} -> {out}", flush=True)
    return manifest


def check(a) -> int:
    problems = []
    for js in sorted(Path(a.export).glob("*_atlas.json")):
        name = js.name[:-len("_atlas.json")]
        up = Path(a.up) / (name + "_atlas.png")
        if not up.is_file():
            problems.append(f"{name}: no 4x picture")
            continue
        p, stats = check_atlas(load(Path(a.export) / (name + "_atlas.png")), load(up), json.loads(js.read_text("utf-8")),
                               SCALE)
        problems += p
        print(name, json.dumps(stats), flush=True)
    print("\n".join(problems) or "ok")
    return 1 if problems else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    u = sub.add_parser("atlas")
    for k in ("mxl", "esrgan", "export", "cache", "out"):
        u.add_argument("--" + k, required=True)
    u.add_argument("--devices", help="JSON list from devices(): the caller's probe, run once per build (#2467)")
    c = sub.add_parser("check")
    c.add_argument("--export", required=True)
    c.add_argument("--up", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "check":
        return check(a)
    atlas(a)
    return 0


if __name__ == "__main__":
    sys.exit(main())
