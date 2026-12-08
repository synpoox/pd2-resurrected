"""Stored per-tile repaint art in the 2.5D build (#2920, HR-03 of #2842): one optional step between the upscale and the
stage 4x (pd2_25d_install.py build_map; research doc 03 section D).

    py -3 tools/pd2_25d_art.py apply --map NAME --mxl DIR --export DIR --up DIR --out DIR [--manifest M.json] [--store DIR]

The manifest (tools/data/pd2_25d_art/manifest.json) maps a tile to its art: {"tiles": {"<tile sha256>": {"art":
"<sha256>", "size": [w, h], "provenance": "<sha256>", "maps": ["<map>", ...]}}}, the tile keyed by
pd2_art_register.tile_sha (its 1x cell's size, alpha and opaque RGB), so one picture can serve every map that lays the
tile. A row applies only to the maps it lists (#2924): a shared stock tile must not repaint, and move the keys of, a map
nobody qualified. The art is a PNG in the art store
(objects/sha256/<2 hex>/<sha256>, written by pd2_art_register.py), the 4x cell's size.

apply copies the upscale output (UP) to OUT and, in each atlas, for every cell whose tile has a row: puts the art's
colour on the opaque pixels (the pipeline's alpha stays), bleeds the colour 8 px out again (MXL monster_upscale.bleed,
as maps_upscale.upscale_atlas does) and runs pd2_25d_upscale.check_atlas, whose gates the art must pass. OUT/art.json
records which art each atlas took. A row whose blob is missing or does not hash to its name fails the step: the keys
already name the art, so a fallback to Real-ESRGAN would publish another picture under the same key. No network.
Store: --store, else PD2R_ART_STORE, else the `art` folder next to the 2.5D cache (<PD2R_CACHE>/art, which is also
the sibling of PD2R_25D_CACHE when that is <PD2R_CACHE>/25d).
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile  # noqa: F401  (unused since #3090; kept: dropping it moves the art key)
from pathlib import Path

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pd2_25d_upscale as U  # noqa: E402
from pd2_art_register import ACCEPTED, tile_sha  # noqa: E402

MANIFEST = HERE / "data" / "pd2_25d_art" / "manifest.json"
BLEED = 8   # px at 4x, as maps_upscale.upscale_atlas (a tile owns 16 px of padding at 4x, so no neighbour is reached)


class ArtError(SystemExit):
    def __init__(self, msg):
        super().__init__("pd2_25d_art: " + msg)


def store_root() -> Path:
    if os.environ.get("PD2R_ART_STORE"):
        return Path(os.environ["PD2R_ART_STORE"])
    from pd2_25d_install import default_cache   # here, not at the top: the install imports this module
    return Path(default_cache()).parent / "art"


def rows(manifest: Path = None, map_name: str = None) -> dict:
    """The manifest's rows; with map_name (a DS1 stem, or the install's 'pd2r25d/<stem>.ds1') only those that list it."""
    tiles = json.loads(Path(manifest or MANIFEST).read_text("utf-8"))["tiles"]
    if map_name is None:
        return tiles
    stem = Path(map_name).stem
    return {t: r for t, r in tiles.items() if stem in r.get("maps", ())}


def art_for(export: Path, map_name: str, manifest: Path = None) -> dict:
    """{tile sha: art sha} for the tiles of map_name's stage 1x export folder that have a row for that map; {} without
    reading an atlas when it has none."""
    tiles, out = rows(manifest, map_name), {}
    if not tiles:
        return out
    for js in sorted(Path(export).glob("*_atlas.json")):
        small = U.load(js.with_name(js.name[:-len(".json")] + ".png"))
        for _tile, ax, ay, w, h in U.cells(json.loads(js.read_text("utf-8"))):
            t = tile_sha(small[ay:ay + h, ax:ax + w])
            if t in tiles:
                out[t] = tiles[t]["art"]
    return out


def unused(used: set, manifest: Path = None) -> list:
    """The manifest's tiles not in `used` (no map of the build lays them), sorted."""
    return sorted(set(rows(manifest)) - set(used))


def blob(store: Path, sha: str):
    """The art PNG `sha` from the store, hash checked -> rgba."""
    obj = store / "objects" / "sha256" / sha[:2] / sha
    if not obj.is_file():
        raise ArtError(f"art {sha} is missing from the store ({obj}): copy it from the art store it was registered in "
                       f"(PD2R_ART_STORE) or register it again with pd2_art_register.py")
    data = obj.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ArtError(f"store object {obj} does not hash to its name: stop and report it (never rewrite it)")
    return U.load(io.BytesIO(data))


def mxl_bleed(mxl: Path):
    """MXL monster_upscale.bleed, bit for bit, ~4.6x faster (#3090): slices for its np.roll copies, and no `* known`
    (rgb is 0 wherever not known, so the sum is the same float32 sum in the same order). The art step's key keeps the
    replaced definition's hash (pd2_25d_install.SAME_CODE); tools/tests/test_pd2_25d_art.py checks it against MXL's code."""
    import numpy as np
    dirs = ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1))   # MXL's order: the sum's order

    def bleed(rgba, steps=12):
        rgb = rgba[..., :3].astype(np.float32)
        known = rgba[..., 3] > 0
        rgb[~known] = 0
        h, w = known.shape
        for _ in range(steps):
            if known.all():
                break
            total = np.zeros_like(rgb)
            count = np.zeros(known.shape, np.float32)
            for dy, dx in dirs:   # np.roll((dy, dx)) with the wrapped row/column dropped: a slice
                to = (slice(max(dy, 0), h + min(dy, 0)), slice(max(dx, 0), w + min(dx, 0)))
                fr = (slice(max(-dy, 0), h + min(-dy, 0)), slice(max(-dx, 0), w + min(-dx, 0)))
                total[to] += rgb[fr]
                count[to] += known[fr]
            new = (count > 0) & ~known
            rgb[new] = total[new] / count[new][:, None]
            known = known | new
        return np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    return bleed


def apply(a, bleed=None) -> dict:
    """bleed(rgba, steps) -> rgb: MXL's by default (tests pass their own)."""
    export, up, out = Path(a.export), Path(a.up), Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise ArtError(f"--out {out} is not empty; a clean run needs a new folder")
    tiles = rows(a.manifest, a.map)
    store = a.store or store_root()
    shutil.copytree(up, out, dirs_exist_ok=True)
    from PIL import Image
    done, problems = {}, []
    accepted = json.loads(ACCEPTED.read_text("utf-8")) if ACCEPTED.is_file() else {}   # the owner's named gate misses (#2925)
    for js in sorted(export.glob("*_atlas.json")):
        name = js.name[:-len("_atlas.json")]
        table, small = json.loads(js.read_text("utf-8")), U.load(export / f"{name}_atlas.png")
        dest = out / f"{name}_atlas.png"
        big, took, owner = None, {}, {}
        for tile, ax, ay, w, h in U.cells(table):
            t = tile_sha(small[ay:ay + h, ax:ax + w])
            if t not in tiles:
                continue
            if big is None:
                big = U.load(dest)
            s = U.SCALE
            x0, y0, x1, y1 = ax * s, ay * s, (ax + w) * s, (ay + h) * s
            px = blob(Path(store), tiles[t]["art"])
            if px.shape[:2] != (y1 - y0, x1 - x0):
                raise ArtError(f"{name}/{tile}: art {tiles[t]['art']} is {px.shape[1]} x {px.shape[0]}, the cell "
                               f"{x1 - x0} x {y1 - y0}")
            B = big[y0:y1, x0:x1]
            op = B[..., 3] > 0
            B[..., :3][op] = px[..., :3][op]
            # the colour outside the art again, from this cell only (a crop BLEED px past it)
            c0, c1 = (max(y0 - BLEED, 0), max(x0 - BLEED, 0)), (min(y1 + BLEED, big.shape[0]), min(x1 + BLEED, big.shape[1]))
            crop = big[c0[0]:c1[0], c0[1]:c1[1]]
            clear = crop[..., 3] == 0
            bleed = bleed or mxl_bleed(a.mxl)
            crop[..., :3][clear] = bleed(crop, BLEED)[clear].astype("uint8")
            took[tile] = tiles[t]["art"]
            if t in accepted:
                owner[f"{name}/{tile}:"] = accepted[t]["gate"]
        if big is None:
            continue
        p, stats = U.check_atlas(small, big, table, U.SCALE)
        problems += [x for x in p if not any(x.startswith(k) and g in x for k, g in owner.items())]
        Image.fromarray(big, "RGBA").save(dest)
        done[name] = {"art": took, "out_png": U.sha(dest), **stats}
    if problems:
        raise ArtError("the atlases with art fail their checks:\n  " + "\n  ".join(problems[:40]))
    manifest = {"schema": "pd2r.25d-art/1", "atlases": done}
    (out / "art.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"{sum(len(d['art']) for d in done.values())} tiles of art in {len(done)} atlases -> {out}", flush=True)
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("apply", help="put the stored art on the upscale output")
    for k in ("map", "mxl", "export", "up", "out"):
        p.add_argument("--" + k, required=True)
    p.add_argument("--manifest", help="default: tools/data/pd2_25d_art/manifest.json")
    p.add_argument("--store", help="art store (default PD2R_ART_STORE, else <2.5D cache>/../art)")
    apply(ap.parse_args(argv))
    return 0


if __name__ == "__main__":
    sys.exit(main())
