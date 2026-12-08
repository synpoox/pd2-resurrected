"""Classic light and tile coverage for the 2.5D stage (#2324, 2.5D phase 2B): survey, light, verify.

    py -3 tools/pd2_25d_light.py survey --mxl MXL DS1 [DS1 ...] [--json]
    py -3 tools/pd2_25d_light.py light --mxl MXL --stage STAGE_DIR --ds1 ORIGINAL_DS1 --levels LEVELS_TXT --level ID
        --stock-level D2R_ID --excel MOD_EXCEL --d2r D2R_EXTRACT --out NEW_DIR
    py -3 tools/pd2_25d_light.py verify --mxl MXL [--d2r D2R_EXTRACT] OVERLAY_DIR

`survey` counts what a DS1 holds per wall orientation, floor, shadow and object, and says for each class whether the
classic build (MXL sprite_scene --classic) draws it and why not (SUPPORT). `light` gives a tools/pd2_25d_stage.py build the
level's classic light, which MXL sprite_scene leaves out for a .ds1 file on disk (MapHandle.from_file sets no ambient, lamps
or lit objects): it copies STAGE_DIR to OUT, writes the map's classic biome and visual data file with MXL
write_classic_biome (the levels.txt Intensity / Red / Green / Blue ambient, the player's light) and adds one MXL point_entity
per stationary lamp of the ORIGINAL DS1 (lit objects and never-moving light monsters; the stage may have cleared them from
the installed copy). The DS1, the tile files and every model stay as the stage built them. `verify` checks an overlay's
depth order, occlusion (wall fade), black voids, normals and z-fighting from its scene and LOD0 models.

Everything that draws or lights is MXL2012-D2R's (https://github.com/Nugwa628/mxl2012-d2r, MIT, Copyright (c) 2026
mxl2012-d2r contributors; see NOTICE.md), run read-only from --mxl. Docs: docs/research/pd2-original-maps-25d/phase2b-light.md.
"""
import argparse
import hashlib
import json
import math
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True  # the MXL checkout stays read-only

# What MXL sprite_scene --classic does with each wall orientation (its CLASS_OF, DRAWN, SPECIAL, LOWER_ORIENTATIONS) and why.
SUPPORT = {
    **{o: ("drawn", "upright curtain over the cell's back edges (walls_sprite.tile_mesh)") for o in range(1, 10)},
    10: ("ignored", "special tile (warp/exit marker); classic draws it only as an invisible trigger, MXL only on DOOR_MAPS"),
    11: ("ignored", "special tile (door/exit marker); as 10"),
    12: ("drawn", "prop curtain"),
    13: ("ignored", "shadow tile: classic blends it over the floor; D2R casts its own shadows, MXL draws none"),
    14: ("drawn", "tree curtain"),
    15: ("drawn", "roof: the picture on a level plane at its roof height (roof_mesh)"),
    **{o: ("drawn", "lower wall (cliff, kerb, ledge face): flat paint 0.02 over the black ground (lower_mesh)")
       for o in range(16, 20)},
}
NAMES = {**{o: "wall" for o in range(1, 10)}, 10: "special", 11: "special", 12: "prop", 13: "shadow", 14: "tree",
         15: "roof", **{o: "lower" for o in range(16, 20)}}


def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def mxl_path(mxl):
    t = str(Path(mxl) / "tools")
    if t not in sys.path:
        sys.path.insert(0, t)


class LightError(SystemExit):
    def __init__(self, msg):
        super().__init__("pd2_25d_light: " + msg)


# ---- survey ------------------------------------------------------------------------------------------------------------
def survey_ds(ds) -> dict:
    """Counts of a parsed DS1 (MXL ds1_remap.Ds1): wall cells per orientation, floor and shadow cells (hidden ones apart),
    objects by type."""
    hidden = 1 << 31
    orient, hid = {}, 0
    for lay, ori in ds.wall_layers():
        for c, o in zip(lay, ori):
            if c:
                if c & hidden:
                    hid += 1
                    continue
                orient[o & 0xFF] = orient.get(o & 0xFF, 0) + 1
    floors = sum(1 for lay in ds.floor_layers() for c in lay if c and not c & hidden)
    hid += sum(1 for lay in ds.floor_layers() for c in lay if c & hidden)
    shadow = sum(1 for c in ds.cells(ds.walls * 2 + ds.floors) if c)
    objs = {}
    for t, *_r in ds.objects:
        objs[t] = objs.get(t, 0) + 1
    classes = {}
    for o, n in orient.items():
        classes[NAMES.get(o, "unknown")] = classes.get(NAMES.get(o, "unknown"), 0) + n
    return {"size": [ds.width, ds.height], "act": ds.act + 1, "orientations": dict(sorted(orient.items())),
            "classes": dict(sorted(classes.items())), "floor_cells": floors, "shadow_cells": shadow, "hidden_cells": hid,
            "objects": {("monster", "object")[t - 1] if t in (1, 2) else str(t): n for t, n in sorted(objs.items())}}


def support_rows(orientations) -> list:
    """[(orientation, cells, verdict, reason)] for the orientations a survey found."""
    return [(o, n) + SUPPORT.get(o, ("ignored", "not a classic wall orientation")) for o, n in sorted(orientations.items())]


# ---- light -------------------------------------------------------------------------------------------------------------
def lamps_of(ds, mod_excel: Path, d2r_excel: Path) -> list:
    """[(sub-tile x, sub-tile y, Light, (r, g, b))] of a DS1's stationary lamps, as MXL finds them for a table map:
    never-moving, unkillable light monsters (scenery_lights) and objects lit as the map starts (object_lights)."""
    import sprite_scene as ss
    return (ss.light_monsters(ds, ss.scenery_lights(mod_excel))
            + ss.lit_objects(ds, ss.object_lights(mod_excel, d2r_excel)))


# MXL point_entity's power and fall-off set to D2R's own act4_fort lamp (preset act4/fort/fortress.json, the fireplace:
# power 3500, attenuation 4); MXL's 2500 / 2 were tuned in MXL's viewer and showed nothing in game (#2336 r1 check)
STOCK_LAMP = {"point": 3500.0, "point_attenuation": 4.0}
PLAYER_KEYS = (("player", "playerUnitLightPower"), ("reach", "playerUnitLightDistanceScaler"),
               ("attenuation", "playerUnitLightAttenuation"))


# D2R's own act4_fort day key light (power 25) at its level 103 ambient (140 white): #2324's accepted look. A level whose
# stock day file has no key light (act2_sewer under 171) takes this scale for its own row instead of 0 (#2397)
REF_KEY = (25.0, (140, 255, 255, 255))
MIN_SHARE = 0.25   # a key light under this share of REF_KEY's scale for its row fails the build (#2397)


def linear_top(ambient) -> float:
    """The brightest linear channel of a levels.txt ambient (Intensity, Red, Green, Blue), as MXL classic_light reads it."""
    i, *rgb = ambient
    return max((i / 255.0 * c / 255.0) ** 2.2 for c in rgb)


def row_key(ambient) -> float:
    """The key light power REF_KEY's stock lit dungeon gives a level of this ambient."""
    return REF_KEY[0] * linear_top(ambient) / linear_top(REF_KEY[1])


def check_key(level, power: float, ambient) -> None:
    """Fail when a level's key light is 0 or far under its own row's brightness (a near-black level, #2397)."""
    floor = MIN_SHARE * row_key(ambient)
    if not power > 0 or power < floor:
        raise LightError(f"level {level}: key light {power} is under {floor:.4f} for its row's ambient {tuple(ambient)}")


def stock_rule(vis: dict, ambient, stock_ambient) -> dict:
    """A CLASSIC_LIGHT entry (MXL's per-map override) that scales the light of D2R's own level on this biome: the key
    light's power is the stock day file's, times the level's linear ambient over the stock level's (MXL classic_light),
    and the player's light and the sky fill (image based light) are the stock ones. A level whose classic ambient
    equals the stock level's gets the stock power;
    a stock day file without a key light, or a stock level on the day cycle (no fixed ambient), gives the level row_key of its own ambient.
    MXL's LIGHT_RULE (key 250 per linear unit, player 3500 at reach 4.5) was tuned on Median's dark maps: on
    UberDiabloLvl it gave 2.7 x stock's key and a screen-wide player pool, so no pool showed (#2336 r1 check)."""
    import sprite_scene as ss
    comp = next(c for e in vis.get("entities", ()) for c in e.get("components", ()) if c.get("type") == "VisualDataComponent")
    # spec 0: the key light's specular greys the black ground and dark art; classic has no specular (#2342 / PR #2347)
    stock = ss.key_power(vis)
    gain = (stock / ss.classic_light(stock_ambient)["power"] if stock > 0 and stock_ambient
            else row_key(ambient) / ss.classic_light(ambient)["power"])   # no stock key light: the row's own (#2397)
    if gain * ss.classic_light(ambient)["power"] < MIN_SHARE * row_key(ambient):   # a dim stock one (act4_lava's 2) too (#2330)
        gain = row_key(ambient) / ss.classic_light(ambient)["power"]
    rule = {"gain": round(gain, 6), "spec": 0.0}
    rule.update({mine: comp[theirs] for mine, theirs in PLAYER_KEYS})
    # the stock fill: D2R's dungeon biomes light their floor by it alone (key 0); without it the floor past the player's
    # pool is black (#2944: Lost Temple, Fallen Gardens). Unscaled: the key light already follows the level's ambient
    rule["ibl"] = comp.get("iblIntensity", 0.0)
    return rule


KEY_LIGHT = "global_key_light"   # MXL sprite_scene.KEY_LIGHT
# D2R's act4_fort day key light (REF_KEY's): down at 45 degrees
REF_KEY_ORIENTATION = {"x": -0.212607518, "y": 0.768177748, "z": -0.318189651, "w": -0.51328}


def key_down(vis: dict) -> bool:
    """Turn a key light that points up (expansion_baallair's, unused by stock at power 0) down to REF_KEY's direction,
    in place: lit from below, the floor takes none of it (#2944). -> whether it was turned."""
    turned = False
    for e in vis.get("entities", ()):
        for c in e.get("components", ()) if e.get("name") == KEY_LIGHT else ():
            q = c.get("orientation") if c.get("type") == "TransformDefinitionComponent" else None
            if q and 2 * (q["y"] * q["z"] - q["w"] * q["x"]) >= 0:   # y of the light's direction, q * (0, 0, 1)
                c["orientation"] = dict(REF_KEY_ORIENTATION)
                turned = True
    return turned


OVERRIDES = Path(__file__).resolve().parent / "data" / "pd2_25d_light_overrides.tsv"


def read_overrides(path=OVERRIDES) -> dict:
    """The per-map key-light gain table (#2944): {map (the DS1 name without .ds1): gain}; # and blank lines are skipped."""
    rows = [(n, s) for n, s in enumerate(Path(path).read_text("utf-8").splitlines(), 1) if s.strip() and not s.startswith("#")]
    if not rows or rows[0][1].split("\t") != ["map", "gain"]:
        raise LightError(f"{path}: the first row must be the header map<TAB>gain")
    out = {}
    for n, s in rows[1:]:
        try:
            name, gain = s.split("\t")
            gain = float(gain)
        except ValueError:
            raise LightError(f"{path}:{n}: want map<TAB>gain, got {s!r}") from None
        if not name or name != name.strip() or name.endswith(".ds1"):
            raise LightError(f"{path}:{n}: bad map name {name!r} (the DS1 name without .ds1)")
        if not (math.isfinite(gain) and gain > 0):
            raise LightError(f"{path}:{n}: gain {gain} for {name} must be a number above 0")
        if name in out:
            raise LightError(f"{path}:{n}: {name} has a second row")
        out[name] = gain
    return out


def with_override(rule: dict, stem: str, path=OVERRIDES) -> dict:
    """RULE with map STEM's gain from the override table (#2944); a map without a row keeps RULE as it is."""
    gain = read_overrides(path).get(stem)
    return rule if gain is None else {**rule, "gain": gain}


def add_lamps(scene: dict, lamps: list) -> list:
    """Append one MXL point light per lamp to `scene` (ids past the scene's own); -> the entities added."""
    import itertools
    import sprite_scene as ss
    # past every id in the scene: MXL count_ids leaves its own mxt_/mxc_ ids out of the used set, so it would repeat them
    ids = itertools.count(max([ss.ID_BASE - 1] + [int(e["id"]) for e in scene.get("entities", ()) if "id" in e]) + 1)
    ents = [ss.point_entity(x, y, n, next(ids), r, rgb, STOCK_LAMP) for n, (x, y, r, rgb) in enumerate(lamps)]
    if any(c.get("type") == "PointLightDefinitionComponent" for e in scene.get("entities", ()) for c in e.get("components", ())):
        raise LightError("the scene already has point lights; light a fresh stage build")
    scene["entities"] = list(scene.get("entities", ())) + ents   # the stage's mxc_ floor chunks stay
    return ents


def light(a) -> dict:
    mxl_path(a.mxl)
    import ds1_remap
    import map_tint
    import maps_hd
    import sprite_scene as ss
    stage, out, d2r = Path(a.stage), Path(a.out), Path(a.d2r)
    sm = json.loads((stage / "manifest.json").read_text("utf-8"))
    if out.exists() and any(out.iterdir()):
        raise LightError(f"--out {out} is not empty; a clean build needs a new folder")
    rows = maps_hd.read_table(Path(a.levels))
    ambient = ss.level_ambient(rows, [a.level])
    if ambient is None:
        raise LightError(f"levels.txt row {a.level} has no fixed ambient (Intensity 0 follows classic's day cycle)")
    shutil.copytree(stage, out, dirs_exist_ok=True)
    data = out / "data"
    key = sm["name"][:-len(".ds1")]
    scene_path = data / "hd/env/preset" / (key + ".json")
    scene = json.loads(scene_path.read_text("utf-8-sig"))
    biome_name = Path(str(scene.get("biomeFilename") or "")).stem
    if biome_name != ss.CLASSIC_PREFIX + key.rsplit("/", 1)[-1]:
        raise LightError(f"the stage's scene is not on its classic biome ({biome_name}); build it with --classic")

    def read(rel):
        return (d2r / rel).read_bytes()
    # the classic biome again from the stage's biome (sprite_scene's base), now with the level's ambient
    base_biome = {"biomeFilename": ss.BIOME % sm["biome"]}
    day = map_tint.day_vis(json.loads(read(base_biome["biomeFilename"])))
    stock_ambient = ss.level_ambient(maps_hd.read_table(d2r / "data/global/excel/levels.txt"), [a.stock_level])
    stem = key.rsplit("/", 1)[-1]
    rule = with_override(stock_rule(json.loads(read(day)), ambient, stock_ambient), stem)   # check_key's floor still applies
    ss.CLASSIC_LIGHT[stem] = rule       # MXL's own per-map override, read by write_classic_biome (this process only)
    name, lit = ss.write_classic_biome(data, None, base_biome, read, stem, ambient)
    if name != biome_name or not lit:
        raise LightError(f"write_classic_biome gave {name} / {lit}; expected {biome_name} with a light")
    check_key(a.level, lit["power"], ambient)
    vis = data / (ss.VIS % name)[len("data/"):]
    vis_json = json.loads(vis.read_text("utf-8"))
    if key_down(vis_json):
        vis.write_text(json.dumps(vis_json, separators=(",", ":")), encoding="utf-8")
    ds = ds1_remap.Ds1(Path(a.ds1).read_bytes())
    lamps = lamps_of(ds, Path(a.excel), d2r / "data/global/excel")
    ents = add_lamps(scene, lamps)
    scene_path.write_text(json.dumps(scene, separators=(",", ":")), encoding="utf-8")
    manifest = {
        "schema": "pd2r.25d-light/1", "name": sm["name"], "level": a.level, "stage_manifest": sha(stage / "manifest.json"),
        "inputs": {"levels": sha(a.levels), "ds1": sha(a.ds1), "biome": sha(d2r / base_biome["biomeFilename"]),
                   "day_vis": sha(d2r / day)},
        "ambient": dict(zip(("intensity", "red", "green", "blue"), ambient)), "light": lit,
        "stock": {"level": a.stock_level, "ambient": list(stock_ambient) if stock_ambient else None, "rule": rule, "lamp": STOCK_LAMP},
        "lamps": [{"subtile": [x, y], "light": r, "rgb": list(rgb), "entity": e["name"]}
                  for (x, y, r, rgb), e in zip(lamps, ents)],
        "vis": vis.relative_to(out).as_posix(),
        "outputs": {p.relative_to(out).as_posix(): sha(p) for p in sorted(data.rglob("*")) if p.is_file()},
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


# ---- verify ------------------------------------------------------------------------------------------------------------
VIEW = (math.sqrt(1.5), 1.0, math.sqrt(1.5))   # toward the camera (sprite_scene: it looks along (-S, -1, -S))
EPS = 2.5e-3   # model positions are int16-quantised by their largest coordinate: half a step at a 16-cell floor chunk (160 units) is 2.44e-3


def model_class(path: str) -> str:
    """'wall', 'prop', 'tree', 'roof', 'lower', 'rock' (floor art) or 'other' from an MXL sprite model path."""
    stem = path.rsplit("/", 1)[-1].split("_", 1)[0].rstrip("0123456789")
    stem = stem[:-1] if stem.endswith("v") else stem
    return stem if stem in ("wall", "prop", "tree", "roof", "lower", "rock") else "other"


def face_normal(a, b, c):
    u = [b[i] - a[i] for i in range(3)]
    v = [c[i] - a[i] for i in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    m = math.sqrt(sum(x * x for x in n))
    return tuple(x / m for x in n) if m > 1e-12 else None


def check_mesh(cls: str, pos, tris, lifts, normals=()) -> list:
    """Problems of one model's LOD0 mesh: depth (lower walls at their lift, under floor art; roofs over the floor),
    and normals (unit shading normals the key light reaches from above; every face toward the camera: no back face;
    flats facing up)."""
    out = []
    if not tris:
        return ["no triangles"]
    bad = sum(1 for n in normals if abs(math.sqrt(sum(c * c for c in n)) - 1) > 0.02 or n[1] <= 0)
    if bad:
        out.append(f"{bad} shading normals not unit or not lit from above")
    ys = [p[1] for p in pos]
    if cls == "lower":
        lo, hi = lifts["lower"]   # pd2_25d_stage.lower_lift: falls from its picture's top to its bottom
        if min(ys) < lo - EPS or max(ys) > hi + EPS:
            out.append(f"lower wall off its lift {lo}..{hi}: y {min(ys):.3f}..{max(ys):.3f}")
        if hi >= lifts["floor"]:
            out.append("lower wall lift not under the floor art's")
    # floor art: FLOOR_LIFT plus 0.01 per floor layer (sprite_scene write_floor), over lower walls, under the skirts
    if cls == "rock" and not (lifts["floor"] - EPS <= min(ys) and max(ys) < lifts["skirt"] - EPS):
        out.append(f"floor art outside {lifts['floor']}..{lifts['skirt']}: y {min(ys):.3f}..{max(ys):.3f}")
    if cls == "roof" and min(ys) <= 0:
        out.append(f"roof at or under the floor (y {min(ys):.3f})")
    back = flat_down = 0
    for t in tris:
        n = face_normal(*(pos[i] for i in t))
        if n is None:
            continue
        if sum(n[i] * VIEW[i] for i in range(3)) < -EPS:
            back += 1
        if cls in ("lower", "roof", "rock") and n[1] < 1 - EPS:
            flat_down += 1
    if back:
        out.append(f"{back} faces turned away from the camera")
    if flat_down:
        out.append(f"{flat_down} flat faces not facing straight up")
    return out


def zfight(entities: list, classes: dict) -> list:
    """Pairs of flat pieces (lower, roof, rock) that sit at the same place in the same cell, so their coplanar pictures
    overlap at one depth. Upright pieces get MXL's LAYER_GAP per layer and are not listed."""
    seen, out = {}, []
    for e in entities:
        comps = e.get("components", ())
        model = next((c.get("filename") for c in comps if c.get("type") == "ModelDefinitionComponent"), None)
        if not model or classes.get(model.lower()) not in ("lower", "roof", "rock"):
            continue
        p = next((c.get("position") for c in comps if c.get("type") == "TransformDefinitionComponent"), {})
        k = (classes[model.lower()], round(p.get("x", 0), 3), round(p.get("y", 0), 3), round(p.get("z", 0), 3))
        if k in seen:
            out.append((seen[k], e.get("name")))
        else:
            seen[k] = e.get("name")
    return out


def duplicate_ids(scene: dict) -> list:
    """Entity ids that more than one entity of the scene carries."""
    seen, out = set(), set()
    for e in scene.get("entities", ()):
        i = e.get("id")
        (out if i in seen else seen).add(i)
    return sorted(out)


def verify(a) -> dict:
    mxl_path(a.mxl)
    import d2r_model as dm
    import maps_terrain
    import walls_sprite as ws
    import sprite_scene as ss
    checked = 0
    root = Path(a.overlay)
    data = root / "data"
    m = json.loads((root / "manifest.json").read_text("utf-8"))
    key = m["name"][:-len(".ds1")]
    scene = json.loads((data / "hd/env/preset" / (key + ".json")).read_text("utf-8-sig"))
    from pd2_25d_stage import LOWER_BOTTOM, LOWER_TOP
    lifts = {"lower": (LOWER_BOTTOM, LOWER_TOP), "floor": ws.FLOOR_LIFT, "skirt": ss.SKIRT_LIFT}
    models, problems, per_class = {}, [], {}
    fade = {"with": {}, "without": {}}
    for e in scene.get("entities", ()):
        comps = e.get("components", ())
        model = next((c.get("filename") for c in comps if c.get("type") == "ModelDefinitionComponent"), None)
        if not model:
            continue
        cls = model_class(model.lower())
        models[model.lower()] = cls
        per_class[cls] = per_class.get(cls, 0) + 1
        k = "with" if any("Transparency" in str(c.get("type")) for c in comps) else "without"
        fade[k][cls] = fade[k].get(cls, 0) + 1
    for model, cls in sorted(models.items()):
        f = data / (model[len("data/"):-len(".model")] + "_lod0.model")
        if not f.is_file():
            continue
        blob = f.read_bytes()
        pos, tris = maps_terrain.read_model(blob)
        normals = [tuple(c / 127.0 for c in v["Normal"][:3]) for m in dm.parse_tree(dm.Gr2File.read(blob))["Meshes"]
                   for v in m["PrimaryVertexData"]["Vertices"].obj]   # NormalInt8 (MXL writes 127 = 1)
        problems += [f"{model}: {p}" for p in check_mesh(cls, pos, tris, lifts, normals)]
        checked += 1
    if fade["with"].get("lower") or fade["with"].get("rock"):
        problems.append("a lower wall or floor piece fades in front of the player (classic fades upright walls and roofs only)")
    problems += [f"entity id used twice: {i}" for i in duplicate_ids(scene)]
    pairs = zfight(scene.get("entities", ()), models)
    problems += [f"z-fight: {x} and {y}" for x, y in pairs]
    biome = json.loads((data / "hd/env/biome" / (Path(scene["biomeFilename"]).stem + ".json")).read_text("utf-8-sig"))
    black = json.dumps(biome).count("wallsprite/black_")
    if not black:
        problems.append("the biome's ground is not the black ground (cells without a floor would show D2R ground)")
    lights = [e for e in scene.get("entities", ()) if any(c.get("type") == "PointLightDefinitionComponent"
                                                          for c in e.get("components", ()))]
    stock = []
    if getattr(a, "d2r", None):   # light stays in this level: no output but the merged LOD table replaces a D2R file
        names = {ln.strip().lower() for ln in (Path(a.d2r) / "filelist.txt").read_text("utf-8", "replace").splitlines()}
        stock = [p for p in m["outputs"] if p.lower() != "data/hd/model_lod_desc.bin" and "data:" + p.lower() in names]
        problems += [f"replaces a D2R file other levels read: {p}" for p in stock]
    if checked < len(models):
        problems.append(f"only {checked} of {len(models)} models have a LOD0 file in the overlay")
    return {"pieces": dict(sorted(per_class.items())), "models": len(models), "meshes_checked": checked, "lifts": lifts,
            "fade": {k: dict(sorted(v.items())) for k, v in fade.items()}, "black_ground_refs": black,
            "point_lights": len(lights), "zfight_pairs": len(pairs), "stock_files_replaced": len(stock) if getattr(a, "d2r", None) else None,
            "problems": problems}


# ---- command line ------------------------------------------------------------------------------------------------------
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("survey")
    s.add_argument("--mxl", required=True)
    s.add_argument("ds1", nargs="+")
    s.add_argument("--json", action="store_true")
    li = sub.add_parser("light")
    for k in ("mxl", "stage", "ds1", "levels", "excel", "d2r", "out"):
        li.add_argument("--" + k, required=True)
    li.add_argument("--level", type=int, required=True)
    li.add_argument("--stock-level", type=int, required=True,
                    help="the D2R level whose own scene uses the stage's biome (act4_fort: 103); its light is the scale")
    v = sub.add_parser("verify")
    v.add_argument("--mxl", required=True)
    v.add_argument("--d2r", help="a D2R extract with filelist.txt: also check no output replaces a stock file")
    v.add_argument("overlay")
    a = ap.parse_args(argv)
    if a.cmd == "survey":
        mxl_path(a.mxl)
        import ds1_remap
        res = {f: survey_ds(ds1_remap.Ds1(Path(f).read_bytes())) for f in a.ds1}
        if a.json:
            print(json.dumps(res, indent=1))
        else:
            for f, r in res.items():
                print(Path(f).name, r["size"], r["classes"], "shadow", r["shadow_cells"], "objects", r["objects"])
        return 0
    if a.cmd == "light":
        m = light(a)
        print(json.dumps({k: m[k] for k in ("ambient", "light", "lamps", "vis")}, indent=1))
        return 0
    r = verify(a)
    print(json.dumps(r, indent=1))
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
