"""Does a clean rebuild of the 2.5D maps equal the cached installed tree, by sha256 (#2938)?

    py -3 tools/check_clean_rebuild.py --game D2R34 --toolkit TOOLKIT [--map STEM ...] [--tree DIR]

The rebuild uses a throwaway cache: stage 1x, art, stage 4x and light all run again. Only the upscale step is read from
the shared cache (a miss stops it: this never starts Real-ESRGAN, #2970). The shared cache is never written.
--map: those maps only (default: all). Both directions count: with --map, the tree files that carry a map's name.
--tree: the installed tree (default: the current key's in <cache>/installed; none: it stops). Exit 1: they differ.
Not named pd2_25d_*: that would change every map cache key.
"""
import argparse
import json
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import pd2_25d_install as I  # noqa: E402


def sha(f: Path) -> str:
    return I.sha_bytes(f.read_bytes())


def atlas_aliases(built: Path, tree: Path) -> dict:
    """The atlases a build of some maps keeps that the full tree dropped as copies of another map's (dup_atlases):
    -> {dropped game path: kept game path}, as build() re-points models with."""
    alias, by_size = {}, {}
    for f in (tree / I.ATLASES).glob("*/*_alb.texture"):
        by_size.setdefault(f.stat().st_size, []).append(f)
    for f in sorted((built / I.ATLASES).glob("*/*_alb.texture")):
        if (tree / f.relative_to(built)).is_file():
            continue
        same = sorted(g.relative_to(tree).as_posix() for g in by_size.get(f.stat().st_size, ()) if sha(g) == sha(f))
        if same:
            alias["data/" + f.relative_to(built).as_posix().lower()] = "data/" + same[0]
    return alias


def compare(built: Path, tree: Path, stems: list = None) -> list:
    """The differences between BUILT's images and TREE's, both ways. STEMS (a subset build): a file only TREE has
    counts when it carries one of those maps' names (the textures all maps share carry none)."""
    have, want = I.inventory(built), I.inventory(tree)
    lacking = sorted(want.keys() - have.keys())
    if stems:
        s = "|".join(map(re.escape, stems))
        own = re.compile(rf"/wallsprite/(m/({s})(/|_floor\d*_alb\.texture$)|t/[^/]*-({s})(/|_alb\.texture$))", re.I)
        lacking = [r for r in lacking if own.search(r)]
    bad = [f"{r}: not in the cached tree" for r in sorted(have.keys() - want.keys())]
    bad += [f"{r}: differs" for r in sorted(have.keys() & want.keys()) if sha(built / r) != sha(tree / r)]
    return bad + [f"{r}: not rebuilt" for r in lacking]


def pick_tree(shared: Path, game: Path, data: Path, maps: list, explicit: Path = None) -> Path:
    """EXPLICIT, else the installed tree of the current key (every map's, as the install keys it): never a stale one."""
    tree = explicit or shared / "installed" / I.cache_key(
        {".build.info": sha(game / ".build.info")}, data, I.MXL_REV, json.dumps(I.U.PINS, sort_keys=True), maps)
    if not tree.is_dir():
        sys.exit(f"no installed tree at {tree}" + ("" if explicit else
                 " (the current key's): install the maps first, or name a tree with --tree"))
    return tree


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, help="the D2R 3.4 folder (read only)")
    ap.add_argument("--toolkit", help="the toolkit checkout with modkit")
    ap.add_argument("--map", action="append", help="a map's DS1 stem; repeatable")
    ap.add_argument("--tree", type=Path)
    a = ap.parse_args(argv)
    start = time.time()
    shared, data = Path(I.default_cache()), I.ROOT / "files" / "data"
    todo = I.maps(data)
    tree = pick_tree(shared, Path(a.game), data, todo, a.tree)
    if a.map:
        names = {n.lower() for n in a.map}
        todo = [m for m in todo if Path(m["name"]).stem.lower() in names]
        if len(todo) != len(names):
            sys.exit(f"unknown map in {a.map}")

    step = I.cached_step

    def upscales_from_shared(store, key, out, make, hits, miss=None):
        return step(shared / "maps" if out.name == "4x" else store, key, out, make, hits, miss)
    I.cached_step = upscales_from_shared

    with tempfile.TemporaryDirectory(prefix="l2938_clean_", ignore_cleanup_errors=True) as tmp:
        tmp = Path(tmp)
        cache = tmp / "cache"
        cache.mkdir()
        shutil.copyfile(shared / "devices.json", cache / "devices.json")   # keys the upscale step; never probed
        mxl = I.pd2r_names(I.fetch_zip(I.MXL_ZIP, cache / "mxl"), cache / "pd2r25d")
        d2r = tmp / "d2r"
        d2r_sha = I.d2r_extract(Path(a.game), Path(a.toolkit) if a.toolkit else None, d2r, I.d2r_files(todo))
        built = I.build(data, d2r, mxl, cache / "no-esrgan.exe", cache, tmp / "work", todo, d2r_sha)
        if a.map:
            (built / I.S.LOD_DESC).unlink()   # some maps' table is not the committed one of all maps
            alias = atlas_aliases(built, tree)
            I._set_alias(alias)
            for f in sorted((built / "hd/env/model/pd2r25d").rglob("*.model")):
                if any(r.decode().lower() in alias for r in I.S._texture_refs(f.read_bytes())):
                    I.own_model(f, f, None, mxl)
            for game_path in alias:
                next(p for p in (built / I.ATLASES).glob("*/*") if "data/" + p.relative_to(built).as_posix().lower() == game_path).unlink()
        images = I.check_against_git(built, data, Path(tempfile.gettempdir()) / "l2938_mismatch")   # scenes, DS1s, LOD table
        bad = compare(built, tree, a.map and [Path(m["name"]).stem for m in todo])
    took = time.time() - start
    print(f"{len(todo)} map(s), {len(images)} images vs {tree.name}: {len(bad)} differences, {took:.0f}s")
    print("\n".join(bad[:40]))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
