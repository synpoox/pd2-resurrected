"""A map's 4x atlases put together from 4x cells the cache already holds (#3082): no Real-ESRGAN run.

The upscale step's key is a map's whole stage-1x export (pd2_25d_install build_map), so a repacked atlas misses even
when every tile in it was upscaled before. Each 4x cell is made from that tile's own pixels (MXL maps_upscale
upscale_atlas: tile by tile, the colour bleed and back-projection reach PAD px around it), so a cell, with its PAD
gutter, can be cut out of any finished upscale atlas whose 1x tile has the same tile_sha (pd2_art_register) and put
into the new atlas at the new place.

  py -3 tools/pd2_25d_assemble.py preflight --game D2R --map pd2r25d/poisonedwell.ds1 [--map ...] [--extra DIR]
  py -3 tools/pd2_25d_assemble.py new --game D2R --map ... --out EXPORT_DIR
  py -3 tools/pd2_25d_assemble.py assemble --game D2R --map ... --extra DIR [--extra DIR]

preflight: runs the install's own build_map steps up to the upscale step (stage 1x as the install keys and caches it)
and prints, per map, the upscale key, hit or miss and on a miss the cells no cached 4x atlas holds. new: those cells as
one stage-1x export (a floor atlas and a sprite atlas, each cell with its PAD gutter as cut from its map's export),
the only input a Real-ESRGAN run of pd2_25d_upscale.py atlas needs. assemble: writes each missing upscale entry into
CACHE/maps/<key> as the install's cached_step would, from known cells only, after check_atlas passes; a cell no source
holds stops it. --extra DIR: a folder holding export/ (1x) and up/ (pd2_25d_upscale.py atlas output) used as a source.
Only the maps named are touched; the install and the step tools are unchanged, so no other map's key moves.
"""
import argparse
import json
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import pd2_25d_install as I  # noqa: E402
import pd2_25d_upscale as U  # noqa: E402

PAD = 4          # MXL walls_sprite.PAD: atlas px around each tile
WIDTH = 2048     # the new export's atlas width (pd2_25d_stage.FLOOR_FIT)


class Stop(Exception):
    """build_map ends after its upscale step."""


def tile_sha(rgba) -> str:
    from pd2_art_register import tile_sha as key
    return key(rgba)


def cells(png: Path, table: dict):
    """-> [(tile_sha, name, (x, y), (w, h))] of one 1x atlas."""
    small = U.load(png)
    out = []
    for name, v in sorted(table["tiles"].items()):
        (x, y), r = v["atlas_xy"], v["sprite_rect"]
        w, h = r[2] - r[0], r[3] - r[1]
        out.append((tile_sha(small[y:y + h, x:x + w]), name, (x, y), (w, h)))
    return out


def atlases(export: Path):
    """-> [(name, png, table)] of a stage-1x export folder."""
    return [(js.name[:-len("_atlas.json")], js.with_name(js.name[:-len(".json")] + ".png"), json.loads(js.read_text("utf-8")))
            for js in sorted(Path(export).glob("*_atlas.json"))]


def sources(cache: Path, names: set, extra=()) -> dict:
    """{tile_sha: (4x png, (x, y))} of every cell in a finished upscale (not an art step's copy) of an atlas called one of
    `names` (the same tile files, so the only atlases that can hold these tiles), and in each --extra folder."""
    up = {}
    for uj in (cache / "maps").glob("*/out/upscale.json"):
        if (uj.parents[1] / ".done").exists() and not (uj.parent / "art.json").exists():
            for atlas, info in json.loads(uj.read_text("utf-8")).get("atlases", {}).items():
                if atlas in names and uj.with_name(atlas + "_atlas.png").is_file():
                    up.setdefault(info["in_png"], uj.with_name(atlas + "_atlas.png"))
    pairs = []
    for name in sorted(names):
        for png in sorted((cache / "maps").glob(f"*/out/export/{name}_atlas.png")):
            big = up.get(U.sha(png))
            if big:
                pairs.append((png, big))
    for d in extra:
        for name, png, _t in atlases(Path(d) / "export"):
            pairs.append((png, Path(d) / "up" / png.name))
    out = {}
    for png, big in pairs:
        for sha, _n, xy, _wh in cells(png, json.loads(png.with_name(png.name[:-4] + ".json").read_text("utf-8"))):
            out.setdefault(sha, (big, xy))
    return out


def base_name(name: str) -> str:
    """'poisonedwell_x1_floor' -> 'poisonedwell_floor': the atlas a map had before pd2_25d_stage cut its floor."""
    head, sep, tail = name.rpartition("_x")
    return head + tail[tail.index("_"):] if sep and "_" in tail and tail[:tail.index("_")].isdigit() else name


def assemble_atlas(small: np.ndarray, table: dict, have: dict, open_big) -> np.ndarray:
    """The 4x picture of one 1x atlas: each cell with its PAD gutter copied from its source; KeyError on an unknown cell."""
    s = U.SCALE
    big = np.zeros((small.shape[0] * s, small.shape[1] * s, 4), np.uint8)
    for name, v in table["tiles"].items():
        (x, y), r = v["atlas_xy"], v["sprite_rect"]
        w, h = r[2] - r[0], r[3] - r[1]
        src, (sx, sy) = have[tile_sha(small[y:y + h, x:x + w])]
        part = open_big(src)[(sy - PAD) * s:(sy + h + PAD) * s, (sx - PAD) * s:(sx + w + PAD) * s]
        big[(y - PAD) * s:(y + h + PAD) * s, (x - PAD) * s:(x + w + PAD) * s] = part
    return big


def assemble(export: Path, out: Path, have: dict, cache: Path):
    """pd2_25d_upscale.py atlas's output for `export`, cut from known cells (its upscale.json names each source)."""
    from PIL import Image
    opened = {}

    def open_big(p):
        if p not in opened:
            opened[p] = U.load(p)
        return opened[p]
    out.mkdir(parents=True)
    done, problems, heads = {}, [], []
    for name, png, table in atlases(export):
        small = U.load(png)
        big = assemble_atlas(small, table, have, open_big)
        dest = out / png.name
        Image.fromarray(big, "RGBA").save(dest)
        shutil.copyfile(png.with_name(png.name[:-4] + ".json"), out / (name + "_atlas.json"))
        p, stats = U.check_atlas(small, U.load(dest), table, U.SCALE)
        problems += p
        used = sorted({str(have[s][0]) for s, *_ in cells(png, table)})
        done[name] = {"in_png": U.sha(png), "in_json": U.sha(png.with_name(png.name[:-4] + ".json")), "key": "assembled",
                      "out_png": U.sha(dest), "assembled_from": used, **stats}
        heads += [Path(u).with_name("upscale.json") for u in used]
    if problems:
        raise SystemExit("pd2_25d_assemble: the assembled atlases fail their checks:\n  " + "\n  ".join(problems[:40]))
    meta = [{k: v for k, v in json.loads(h.read_text("utf-8")).items() if k in ("method", "pins", "mxl", "schema")}
            for h in sorted(set(heads))]
    if any(m != meta[0] for m in meta):
        raise SystemExit("pd2_25d_assemble: the source upscales differ in method, pins or MXL code")
    first = json.loads(sorted(set(heads))[0].read_text("utf-8"))
    manifest = {**{k: first[k] for k in ("schema", "method", "scale", "tool", "pins", "runtime", "devices", "mxl") if k in first},
                "atlases": done}
    (out / "upscale.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")


def pack(cut: list) -> tuple:
    """[(sha, kind, rgba with its PAD gutter)] -> (rgba atlas WIDTH wide, {sha: (x, y)}), shelf packed tallest first."""
    x = y = shelf = 0
    places = {}
    for sha, _k, px in sorted(cut, key=lambda c: (-c[2].shape[0], -c[2].shape[1], c[0])):
        h, w = px.shape[:2]
        if x + w > WIDTH:
            x, y, shelf = 0, y + shelf, 0
        places[sha] = (x + PAD, y + PAD)
        x, shelf = x + w, max(shelf, h)
    height = 1 << max(6, int(np.ceil(np.log2(max(y + shelf, 1)))))
    atlas = np.zeros((height, WIDTH, 4), np.uint8)
    for sha, _k, px in cut:
        ax, ay = places[sha]
        atlas[ay - PAD:ay - PAD + px.shape[0], ax - PAD:ax - PAD + px.shape[1]] = px
    return atlas, places


def write_new(missing: dict, out: Path, loaded: dict):
    """missing {sha: (1x png, (x, y), (w, h), floor)} -> out: l3082new_floor and l3082new-sprites atlases + tables."""
    from PIL import Image
    out.mkdir(parents=True, exist_ok=False)
    for floor, name in ((True, "new_floor"), (False, "new-sprites")):
        cut = []
        for sha, (png, (x, y), (w, h), fl) in sorted(missing.items()):
            if fl == floor:
                if png not in loaded:
                    loaded[png] = U.load(png)
                cut.append((sha, fl, loaded[png][y - PAD:y + h + PAD, x - PAD:x + w + PAD]))
        if not cut:
            continue
        atlas, places = pack(cut)
        Image.fromarray(atlas, "RGBA").save(out / f"{name}_atlas.png")
        tiles = {sha: {"atlas_xy": list(places[sha]), "sprite_rect": [0, 0, missing[sha][2][0], missing[sha][2][1]]} for sha in places}
        (out / f"{name}_atlas.json").write_text(json.dumps({"atlas": name, "size": [WIDTH, atlas.shape[0]], "maps": [],
                                                            "tiles": tiles}, indent=0), encoding="utf-8")
        print(f"{name}: {len(cut)} tiles, {WIDTH} x {atlas.shape[0]}")


def run(a) -> int:
    data, cache = Path(a.data).resolve() / "files" / "data", Path(a.cache)
    todo = [m for m in I.maps(data) if m["name"] in a.map]
    if len(todo) != len(set(a.map)):
        raise SystemExit(f"pd2_25d_assemble: no shipped map called {sorted(set(a.map) - {m['name'] for m in todo})}")
    mxl = I.pd2r_names(I.fetch_zip(I.MXL_ZIP, cache / f"mxl-{I.MXL_REV[:12]}"), cache / f"pd2r25d-{I.MXL_REV[:12]}")
    esrgan = cache / "realesrgan-v0.2.5.0" / "realesrgan-ncnn-vulkan.exe"   # never started: the steps stop before it
    report, s1, have, write, failed = {}, {}, {}, [False], {}
    original = I.cached_step

    def step(store, key, out, make, hits, miss=None):   # build_map's steps: stage 1x as the install runs it, then stop
        if out.name == "s1":
            try:
                s1[out.parent] = original(store, key, out, make, hits, miss)
            except Exception as e:   # pool.map raises only the first error in map order: keep every map's own
                failed[todo[int(out.parent.name)]["name"]] = str(e).strip().splitlines()[-1]
                raise
            return s1[out.parent]
        if out.name != "4x":
            raise Stop()
        m = todo[int(out.parent.name)]
        export = s1[out.parent] / "export"
        report.setdefault(m["name"], {}).update(key=key, hit=(store / key / ".done").exists(), export=Path(export))
        if write[0] and not report[m["name"]]["hit"]:
            original(store, key, out, lambda o: assemble(export, o, have, cache), hits, miss)
            report[m["name"]]["assembled"] = True
        raise Stop()

    def walk(tmp, n):
        I.cached_step = step
        try:
            I.build(data, d2r, mxl, esrgan, cache, Path(tmp) / f"work{n}", todo, sha)
        except Stop:
            pass
        finally:
            I.cached_step = original
    with tempfile.TemporaryDirectory(prefix="pd2_25d_assemble_") as tmp:
        d2r = Path(tmp) / "d2r"
        sha = I.d2r_extract(Path(a.game), Path(a.toolkit) if a.toolkit else None, d2r, I.d2r_files(todo))
        walk(tmp, 0)
        if len(report) != len(todo):
            raise SystemExit(f"pd2_25d_assemble: only {sorted(report)} reached their upscale step; failed: {failed}")
        have.update(sources(cache, {f(n) for r in report.values() for n, *_ in atlases(r["export"]) for f in (str, base_name)}, a.extra))
        missing, loaded = {}, {}
        for name, r in sorted(report.items()):
            unknown = 0
            n = 0
            for atlas, png, table in atlases(r["export"]):
                for s, _n, xy, wh in cells(png, table):
                    n += 1
                    if s not in have:
                        unknown += 1
                        missing.setdefault(s, (png, xy, wh, atlas.endswith("_floor")))
            r["cells"], r["unknown"] = n, unknown
        if a.cmd == "assemble":
            if missing:
                raise SystemExit(f"pd2_25d_assemble: {len(missing)} tiles have no cached 4x (run new, upscale it, pass --extra)")
            write[0] = True
            walk(tmp, 1)
    for name, r in sorted(report.items()):
        print(f"{name}: upscale {r['key']} {'HIT' if r['hit'] else 'MISS'}{' -> assembled' if r.get('assembled') else ''}; "
              f"{r['cells']} cells, {r['cells'] - r['unknown']} with a cached 4x, {r['unknown']} without")
    print(f"{len(missing)} unique tiles without a cached 4x")
    if a.cmd == "new":
        write_new(missing, Path(a.out), loaded)
    return 1 if a.cmd == "preflight" and not all(r["hit"] for r in report.values()) else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("preflight", "new", "assemble"))
    ap.add_argument("--game", required=True)
    ap.add_argument("--map", action="append", required=True, help="a shipped map, e.g. pd2r25d/poisonedwell.ds1")
    ap.add_argument("--data", default=str(TOOLS.parent))
    ap.add_argument("--cache", default=I.default_cache())
    ap.add_argument("--toolkit", default=os.environ.get("D2R_TOOLKIT"))
    ap.add_argument("--extra", action="append", default=[], help="a folder with export/ and up/ (an upscale run's)")
    ap.add_argument("--out", help="new: the export folder to write")
    a = ap.parse_args(argv)
    if a.cmd == "new" and not a.out:
        ap.error("new needs --out")
    return run(a)


if __name__ == "__main__":
    sys.exit(main())
