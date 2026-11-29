"""Stage one PD2 fixed preset as a 1x HD test overlay (#2321, 2.5D phase 1): explicit inputs in, an isolated folder out.

    py -3 tools/pd2_25d_stage.py filelist --mxl MXL --game D2R_GAME_DIR --d2r D2R_EXTRACT
    py -3 tools/pd2_25d_stage.py build --mxl MXL --dhc DHC --ds1 FILE --dt1 REL=FILE [--dt1 ...] --palette FILE
        --act N --biome NAME --name REL --excel PD2_EXCEL --d2r D2R_EXTRACT --lod-base MOD_LOD_DESC --out NEW_DIR
        [--export ATLAS_DIR] [--albedo ATLAS_DIR]

Nothing here draws or converts. `build` checks every input, stages the layout the MXL2012-D2R tools read (MXL2012_EXTRACT:
data/global/excel + tiles; MXL_D2R_EXTRACT: a D2R extract with filelist.txt), and runs MXL `sprite_scene.py build --classic`
into OUT/data, then gives the scene's biome its own day light with no key-light specular (#2342: blacks stay black). The DS1 goes to OUT/data/global/tiles/<name> unchanged, every object of the
source kept (its monster presets, entrances, waypoints, chests; #2416: the build fails on fewer). Then it checks that the scene's models, their LOD
files, their textures and their model_lod_desc entries resolve, and that the merged model_lod_desc.bin keeps every entry of
the --lod-base table unchanged (the mod's own files/data/hd/model_lod_desc.bin: the overlay's copy replaces it in game). OUT/manifest.json records every input and output by sha256 (no local paths, no time), so two builds
of the same inputs give the same manifest. --export writes the atlases in MXL's exchange format (<name>_atlas.png + .json,
the input of tools/pd2_25d_upscale.py, #2323); --albedo builds from such a folder of whole-multiple (4x) atlases and checks
that its tables match this build's layout and that every atlas texture is BC3 at the picture's size with the shared
writer's mip count. Without --albedo the build is the 1x one, unchanged. `filelist` writes the filelist.txt that MXL casc_extract.py does not
(maps_hd.Inputs.load needs it): every CASC name, lower case, from the game's storage, read only.

The level's table rows live in files/data (levels.txt 170, lvlprest.txt 1095); the outputs never go into Git.
Docs: docs/research/pd2-original-maps-25d/phase0-dclone.md.

The model_lod_desc.bin layout read in lod_entries() follows MXL2012-D2R tools/model_lod_desc.py
(https://github.com/Nugwa628/mxl2012-d2r, MIT, Copyright (c) 2026 mxl2012-d2r contributors; see NOTICE.md).
"""
import argparse
import collections
import hashlib
import json
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True  # the MXL and ds1-hd-compiler checkouts stay read-only
LOD_DESC = "hd/model_lod_desc.bin"
DONOR = "data/hd/env/model/global/prop/objects/wood/wood_burning06"   # MXL walls_sprite.DONOR, 5 LODs
SCRUB_ENV = ("MXL_SLOT", "MXL_D2R_GAME", "MXL_EXTRACT", "MXL_D2R_BASE", "MXL2012_D2R_EXTRACT", "MXL_TABLES",
             "MXL2012_SPRITE_ALBEDO", "MXL_ESRGAN", "MXL_TMP")
ATLAS_TEX = "hd/env/texture/mxl/wallsprite/%s/%s_alb.texture"   # MXL sprite_scene ATLAS (t/) and FLOOR_ATLAS (m/)
SET_MIPS = 5                     # MXL walls_sprite.SET_MIPS; sprite_scene.write_texture adds log2(scale)
FMT_BC3 = 0x3E                   # MXL d2r_texture.FMT_BC3 (sRGB DXT5)
KEY_LIGHT = "global_key_light"   # MXL sprite_scene.KEY_LIGHT


class StageError(SystemExit):
    def __init__(self, msg):
        super().__init__("pd2_25d_stage: " + msg)


def sha(p: Path) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def need(p, what: str) -> Path:
    p = Path(p)
    if not p.exists():
        raise StageError(f"{what} is missing: {p}")
    return p


# ---- inputs ------------------------------------------------------------------------------------------------------------
def check_inputs(a) -> dict:
    """Every input exists and fits; -> {role: sha256}. Fails on the first problem with what is missing."""
    need(Path(a.mxl) / "tools" / "sprite_scene.py", "--mxl (an MXL2012-D2R checkout)")
    need(Path(a.dhc) / "compiler" / "legacy" / "ds1.py", "--dhc (a ds1-hd-compiler checkout)")
    need(a.ds1, "--ds1")
    if not a.dt1:
        raise StageError("--dt1 is missing: name the level type's tile files in Dt1Mask order (REL=FILE)")
    d2r = Path(a.d2r)
    for rel in ("filelist.txt", "data/" + LOD_DESC, "data/global/excel/objpreset.txt",
                *(f"{DONOR}_lod{n}.model" for n in range(5))):
        need(d2r / rel, f"--d2r {rel} (MXL casc_extract.py; filelist.txt: this tool's `filelist`)")
    pal = need(a.palette, "--palette")
    want = d2r / "data/global/palette" / f"act{a.act}" / "pal.dat"
    if not want.exists() or want.read_bytes() != pal.read_bytes():
        raise StageError(f"--palette differs from the D2R extract's act{a.act}/pal.dat, which sprite_scene draws with")
    for t in ("levels.txt", "lvlprest.txt", "lvltypes.txt", "monstats.txt", "monpreset.txt", "objects.txt", "lvlmaze.txt"):
        if not any(f.name.lower() == t for f in need(a.excel, "--excel").iterdir()):
            raise StageError(f"--excel has no {t}")
    name = a.name.replace("\\", "/").lower()
    names = {ln.strip().lower() for ln in (d2r / "filelist.txt").read_text("utf-8", "replace").splitlines()}
    if "data:data/global/tiles/" + name in names:  # MXL ds1_paths.py: D2R reads a CASC path before the mod's
        raise StageError(f"--name {name} is a D2R CASC path; the game would ignore the staged DS1")
    roles = {"ds1": sha(a.ds1), "palette": sha(pal), "lod_base": sha(need(a.lod_base, "--lod-base"))}
    for f in sorted(need(a.albedo, "--albedo").iterdir()) if getattr(a, "albedo", None) else ():
        if f.is_file():
            roles["albedo:" + f.name] = sha(f)
    for spec in a.dt1:
        rel, sep, f = spec.partition("=")
        if not sep or not rel:
            raise StageError(f"--dt1 {spec!r}: expected REL=FILE (REL below data/global/tiles)")
        roles["dt1:" + rel.lower()] = sha(need(f, f"--dt1 {rel}"))
    for n in range(5):
        roles[f"donor_lod{n}"] = sha(d2r / f"{DONOR}_lod{n}.model")
    return roles


# ---- the DS1 -----------------------------------------------------------------------------------------------------------
def ds1_objects(data: bytes) -> collections.Counter:
    """A DS1's objects as {(type, id): count} (type 1 monster preset, 2 object preset), read without a decoder (CI has none): the layout of ds1-hd-compiler compiler/legacy/ds1.py
    decode, header and tile layers skipped."""
    v, w, h = struct.unpack_from("<3i", data)
    o, n, tag = 12 + 4 * (v >= 8), (w + 1) * (h + 1), None
    if v >= 10:
        tag, o = struct.unpack_from("<i", data, o)[0], o + 4
    if v >= 3:
        files, o = struct.unpack_from("<i", data, o)[0], o + 4
        for _ in range(files):
            o = data.index(b"\0", o) + 1
    o += 8 if 9 <= v <= 13 else 0
    if v >= 4:
        walls, o = struct.unpack_from("<i", data, o)[0], o + 4
        floors, o = (struct.unpack_from("<i", data, o)[0], o + 4) if v >= 16 else (1, o)
        layers = 2 * walls + floors + 1 + (tag in (1, 2))
    else:
        layers = 5
    o += 4 * n * layers
    if v < 2:
        return collections.Counter()
    count, size = struct.unpack_from("<i", data, o)[0], 20 if v > 5 else 16
    return collections.Counter(struct.unpack_from("<2i", data, o + 4 + k * size) for k in range(count))


def check_objects(name: str, built: bytes, source: bytes) -> int:
    """#2416: a 2.5D DS1 keeps every object of its PD2 source (boss and monster presets, entrances, waypoints). -> count"""
    got, want = ds1_objects(built), ds1_objects(source)
    lost = want - got
    if lost:
        raise StageError(f"{name} lacks {sum(lost.values())} of its source DS1's {sum(want.values())} objects "
                         f"(type, id: count): {dict(sorted(lost.items()))}")
    return sum(got.values())


HIDDEN = 1 << 31    # a DS1 floor/wall dword's hidden bit: classic draws nothing there (MXL mapview ds1.py, OpenDiablo2)


def drawn_only(data: bytes, ds1) -> tuple:
    """(bytes, cells blanked): the DS1 sprite_scene draws from, every hidden floor and wall dword set to 0 (no tile).
    MXL sprite_scene ignores the hidden bit, so it would paint tiles classic never draws (UberDiabloLvl's void, 0/18/7).
    The game still gets the real DS1: this copy only feeds the art."""
    ir = ds1.decode(data)
    n = 0
    for layer in list(ir.floors) + [w.tiles for w in ir.walls]:
        for i, c in enumerate(layer):
            if c & HIDDEN:
                layer[i], n = 0, n + 1
    return ds1.encode(ir), n


# ---- table rows --------------------------------------------------------------------------------------------------------
def level_columns(pd2: dict, columns) -> dict:
    """The PD2 Levels.txt `columns` an overlay-only test row copies, with pd2_port's D2R overrides applied (#2350: a
    raw DrawEdges 1 on an Act V row draws D2R's null act edge tile and crashes the warp in FUN_14021d090)."""
    from pd2_port import DERIVED  # here, not at the top: it puts the toolkit on sys.path
    rules = DERIVED["levels"]
    return {k: rules[k](pd2) if k in rules else pd2[k] for k in columns}


# ---- checks ------------------------------------------------------------------------------------------------------------
def lod_entries(data: bytes) -> dict:
    """{key: (bounds + mask bytes, lod count, model type, [(flipbook, [mesh records])])} of a model_lod_desc.bin,
    pad bytes left out (they hold leftovers), so two tables compare by what each entry resolves to."""
    n1, r1 = struct.unpack_from("<2i", data, 0)
    out = {}
    for i in range(n1):
        at = 4 + r1 + i * 44
        key, = struct.unpack_from("<I", data, at)
        count, rel, mtype = struct.unpack_from("<3I", data, at + 32)
        lods = []
        for k in range(count):
            p = at + 36 + rel + k * 12
            meshes, rel3 = struct.unpack_from("<2I", data, p + 4)
            lods.append((data[p], [data[p + 8 + rel3 + j * 32:p + 8 + rel3 + (j + 1) * 32] for j in range(meshes)]))
        out.setdefault(key, (data[at + 4:at + 29], count, mtype, lods))
    return out


def lost_entries(base: bytes, merged: bytes, new_keys=()) -> list:
    """Keys of `base` that `merged` drops or changes, other than `new_keys` (the paths the merge meant to replace)."""
    b, m = lod_entries(base), lod_entries(merged)
    return sorted("%08x" % k for k, v in b.items() if k not in set(new_keys) and m.get(k) != v)


def models_of(entity: dict) -> list:
    out = []
    for c in entity.get("components", ()):
        for k in ("filename", "modelFilename"):
            v = c.get(k)
            if isinstance(v, str) and v.lower().endswith(".model"):
                out.append(v.lower())
    return out


def audit(out_data: Path, d2r: Path, scene: Path, lod_base: Path, mxl: Path) -> dict:
    """Every model the scene draws has its LOD files, textures and a model_lod_desc entry with sane bounds; the base
    table's entries all survive the merge."""
    sys.path.insert(0, str(Path(mxl) / "tools"))
    from model_lod_desc import fnv  # the table's key: FNV-1a of the lower-cased game path
    doc = json.loads(scene.read_text("utf-8-sig"))
    lod = (out_data / LOD_DESC).read_bytes()
    entries = lod_entries(lod)
    models = sorted({m if m.startswith("data/") else "data/" + m for e in doc.get("entities", ()) for m in models_of(e)})
    problems, textures = [], set()
    for m in models:
        rel = m[len("data/"):]
        e = entries.get(fnv(m))
        if e is None:
            problems.append(f"no model_lod_desc entry: {m}")
            continue
        lo, hi = struct.unpack("<3f", e[0][:12]), struct.unpack("<3f", e[0][12:24])
        if not all(a <= b for a, b in zip(lo, hi)):
            problems.append(f"inverted bounds: {m}")
        for n in range(e[1]):
            f = out_data / (rel[:-len(".model")] + f"_lod{n}.model")
            if not f.exists() and not (d2r / "data" / f.relative_to(out_data)).exists():
                problems.append(f"missing LOD file: {f.relative_to(out_data).as_posix()}")
            elif f.exists():
                textures |= {t.decode().lower() for t in _texture_refs(f.read_bytes())}
    for t in sorted(textures):
        t_rel = t[len("data/"):] if t.startswith("data/") else t
        if not (out_data / t_rel).exists() and not (d2r / "data" / t_rel).exists():
            problems.append(f"missing texture: {t}")
    base = Path(lod_base).read_bytes()
    lost = lost_entries(base, lod, {fnv(m) for m in models})
    problems += [f"model_lod_desc entry of the base changed or dropped: {k}" for k in lost]
    return {"models": len(models), "textures": len(textures), "lod_entries": len(entries),
            "base_entries_kept": len(lod_entries(base)) - len(lost),
            "problems": problems}


def no_key_specular(out_data: Path, d2r: Path, scene: Path) -> str:
    """Point the scene's classic biome at its own copy of the biome's day visual data file with the global key light's
    specular share at 0 (MXL sprite_scene CLASSIC_LIGHT "spec", written as classic_vis and tinted_biome do). The black ground
    and dark art are a dielectric (F0 0.04) that reflects the key light as a grey sheet; classic has no specular light.
    -> the visual data file's game path."""
    biome_rel = json.loads(scene.read_text("utf-8-sig"))["biomeFilename"]
    biome_file = out_data / biome_rel[len("data/"):]
    biome = json.loads(biome_file.read_text("utf-8-sig"))
    names = [v["visualDataFilename"] for v in biome["visualDataFilenames"]]
    day = next((n for n in names if n.lower().endswith("_day.json")), names[0])
    src = out_data / day[len("data/"):]
    vis = json.loads((src if src.exists() else d2r / day).read_text("utf-8-sig"))
    keys = [c for e in vis["entities"] if e.get("name") == KEY_LIGHT for c in e["components"]
            if c.get("type") == "DirectionalLightDefinitionComponent"]
    if len(keys) != 1:
        raise StageError(f"{day}: {len(keys)} {KEY_LIGHT} lights, want 1")
    keys[0]["specularContribution"] = 0.0
    rel = f"data/hd/env/vis/{biome['name']}.json"
    vis["name"] = biome["name"]
    (out_data / rel[len("data/"):]).parent.mkdir(parents=True, exist_ok=True)
    (out_data / rel[len("data/"):]).write_text(json.dumps(vis, separators=(",", ":")), encoding="utf-8")
    for v in biome["visualDataFilenames"]:
        v["visualDataFilename"] = rel   # one look for every hour, as MXL tinted_biome
    deps = biome.setdefault("dependencies", {}).setdefault("json", [])
    deps[:] = [d for d in deps if d.get("path") not in names] + [{"path": rel}]
    biome_file.write_text(json.dumps(biome, separators=(",", ":")), encoding="utf-8")
    return rel


def atlas_textures(out_data: Path, albedo: Path, export: Path) -> dict:
    """With --albedo: every atlas this build made (`export`: its 1x tables) has a picture and the same table in `albedo`,
    and its texture is BC3 at the picture's size with SET_MIPS + log2(scale) mips. -> {"atlases", "scale", "problems"}."""
    from PIL import Image
    problems, scales = [], set()
    tables = sorted(Path(export).glob("*_atlas.json"))
    for js in tables:
        name = js.name[:-len("_atlas.json")]
        mine, pic = albedo / js.name, albedo / (name + "_atlas.png")
        if not pic.is_file() or not mine.is_file():
            problems.append(f"atlas {name} has no picture in --albedo (it would fall back to 1x)")
            continue
        table = json.loads(js.read_text("utf-8"))
        if json.loads(mine.read_text("utf-8")) != table:
            problems.append(f"atlas {name}: the --albedo table differs from this build's layout (export and upscale again)")
            continue
        with Image.open(pic) as im:
            w, h = im.size
        scale = w // table["size"][0]
        scales.add(scale)
        tex = out_data / (ATLAS_TEX % ("m" if name.endswith("_floor") else "t", name))
        if not tex.is_file():
            problems.append(f"atlas {name}: no texture {tex.relative_to(out_data).as_posix()}")
            continue
        head = tex.read_bytes()[:16]
        v, tw, th = struct.unpack_from("<3I", head, 4)
        mips, want = (v >> 24) & 0xFF, SET_MIPS + scale.bit_length() - 1
        if head[:4] != b"<DE(" or v & 0xFF != FMT_BC3 or (tw, th) != (w, h) or mips != want:
            problems.append(f"atlas {name}: texture is format {v & 0xFF}, {tw} x {th}, {mips} mips; "
                            f"want {FMT_BC3} (BC3), {w} x {h}, {want} mips")
    return {"atlases": len(tables), "scale": sorted(scales), "problems": problems}


def _texture_refs(blob: bytes) -> list:
    """The `data/hd/....texture` paths a .model file names (plain strings in its material block)."""
    out, i = [], blob.find(b"data/hd/")
    while i >= 0:
        j = blob.find(b".texture", i)
        if j < 0:
            break
        s = blob[i:j + len(".texture")]
        if b"\0" not in s and len(s) < 260:
            out.append(s)
        i = blob.find(b"data/hd/", i + 1)
    return out


# ---- commands ----------------------------------------------------------------------------------------------------------
def ship_dt1(specs, out_data: Path) -> list:
    """Copy each --dt1 under the mod-only prefix (pd2r25d/: a PD2-only tile file, #2330) into the overlay, where the
    overlay's lvltypes row names it; stock tile files stay in D2R's CASC. -> the copied rels."""
    shipped = []
    for spec in specs:
        rel, _, f = spec.partition("=")
        rel = rel.replace("\\", "/").lower()
        if rel.startswith("pd2r25d/"):
            dest = out_data / "global/tiles" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
            shipped.append(rel)
    return shipped


def build(a) -> dict:
    roles = check_inputs(a)
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise StageError(f"--out {out} is not empty; a clean build needs a new folder")
    sys.path.insert(0, str(Path(a.dhc)))
    from compiler.legacy import ds1 as dhc_ds1
    name = a.name.replace("\\", "/").lower()
    data = Path(a.ds1).read_bytes()
    out_data = out / "data"
    with tempfile.TemporaryDirectory(prefix="pd2_25d_") as tmp:
        stage = Path(tmp)
        excel = stage / "data/global/excel"
        excel.mkdir(parents=True)
        for f in sorted(Path(a.excel).iterdir()):
            if f.suffix.lower() == ".txt":
                shutil.copyfile(f, excel / f.name.lower())
        rels = []
        for spec in a.dt1:
            rel, _, f = spec.partition("=")
            dest = stage / "data/global/tiles" / rel.lower()
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, dest)
            rels.append(rel.lower())
        ds1_file = stage / "map.ds1"
        art, hidden = drawn_only(data, dhc_ds1)
        ds1_file.write_bytes(art)
        env = {k: v for k, v in os.environ.items() if k not in SCRUB_ENV}
        env.update(MXL2012_EXTRACT=str(stage), MXL_D2R_EXTRACT=str(Path(a.d2r).resolve()), MXL_TMP=str(stage / "tmp"),
                   MXL_D2R_CACHE=str(stage / "cache"), PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")
        report = stage / "report.json"
        albedo = Path(a.albedo).resolve() if getattr(a, "albedo", None) else None
        export = Path(a.export).resolve() if getattr(a, "export", None) else (stage / "export" if albedo else None)
        extra = (["--export", str(export)] if export else []) + (["--albedo", str(albedo)] if albedo else [])
        cmd = [sys.executable, str(Path(a.mxl) / "tools" / "sprite_scene.py"), "build", str(ds1_file), str(out_data),
               "--dt1", ",".join(rels), "--act", str(a.act), "--classic", "--biome", a.biome, "--name", name,
               "--lod-base", str(Path(a.lod_base).resolve()), "--report", str(report), *extra]
        r = subprocess.run(cmd, cwd=stage, env=env, capture_output=True, text=True)
        if r.returncode:
            raise StageError("sprite_scene failed:\n" + (r.stdout + r.stderr)[-4000:])
        stats = json.loads(report.read_text("utf-8"))
        tex = atlas_textures(out_data, albedo, export) if albedo else None
    tiles = out_data / "global/tiles" / name
    tiles.parent.mkdir(parents=True, exist_ok=True)
    tiles.write_bytes(data)
    objects = check_objects(name, tiles.read_bytes(), Path(a.ds1).read_bytes())
    ship_dt1(a.dt1, out_data)
    scene = out_data / "hd/env/preset" / (name[:-len(".ds1")] + ".json")
    need(scene, "the scene sprite_scene should have written")
    no_key_specular(out_data, Path(a.d2r), scene)
    check =audit(out_data, Path(a.d2r), scene, Path(a.lod_base), Path(a.mxl))
    if tex:
        check["problems"] += tex.pop("problems")
        check["albedo"] = tex
    if check["problems"]:
        raise StageError("the overlay does not resolve:\n  " + "\n  ".join(check["problems"][:40]))
    s = stats.get(name, next(v for k, v in stats.items() if k != "_all"))
    manifest = {
        "schema": "pd2r.25d-stage/1", "name": name, "act": a.act, "biome": a.biome, "objects": objects,
        "hidden_cells_not_drawn": hidden, "dt1_order": rels, "inputs": roles,
        "tools": {"mxl": _rev(a.mxl), "ds1_hd_compiler": _rev(a.dhc)},
        "scene": {k: s.get(k) for k in ("wall_pieces", "distinct_tiles", "floor_cells", "floor_chunks", "entities",
                                         "capped", "base", "biome", "cells_without_floor", "scene_bytes")},
        "audit": {k: v for k, v in check.items() if k != "problems"},
        "outputs": {p.relative_to(out).as_posix(): sha(p) for p in sorted(out_data.rglob("*")) if p.is_file()},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def _rev(repo) -> str:
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"


def filelist(a) -> int:
    sys.path.insert(0, str(Path(a.mxl) / "tools"))
    import native  # MXL's CascLib loader (build/CascLib or MXL_NATIVE_DIR)
    storage = native.open_casc(a.game)
    try:
        names = sorted(f.replace("\\", "/").lower() for f, _s, _ok in native.casc_files(storage, "*"))
    finally:
        native.casc.CascCloseStorage(storage)
    Path(a.d2r).mkdir(parents=True, exist_ok=True)
    (Path(a.d2r) / "filelist.txt").write_text("\n".join(names) + "\n", encoding="utf-8")
    print(f"{len(names)} names -> {Path(a.d2r) / 'filelist.txt'}")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("filelist")
    f.add_argument("--mxl", required=True)
    f.add_argument("--game", required=True, help="a D2R game folder (its CASC is read, never written)")
    f.add_argument("--d2r", required=True, help="the D2R extract folder that gets filelist.txt")
    b = sub.add_parser("build")
    for k in ("mxl", "dhc", "ds1", "palette", "biome", "name", "excel", "d2r", "lod_base", "out"):
        b.add_argument("--" + k.replace("_", "-"), required=True)
    b.add_argument("--export", help="also write every 1x atlas here (<name>_atlas.png + .json, MXL's exchange format)")
    b.add_argument("--albedo", help="build from this folder of upscaled <name>_atlas.png + .json (pd2_25d_upscale.py)")
    b.add_argument("--act", type=int, required=True)
    b.add_argument("--dt1", action="append", default=[], help="REL=FILE, in Dt1Mask order (repeat)")
    a = ap.parse_args(argv)
    if a.cmd == "filelist":
        return filelist(a)
    m = build(a)
    print(json.dumps({"scene": m["scene"], "audit": m["audit"], "objects": m["objects"],
                      "outputs": len(m["outputs"])}, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
