"""Automap (minimap) rows and checks for a staged PD2 fixed preset (#2325, 2.5D phase 2C).

    py -3 tools/pd2_25d_automap.py build --mxl MXL --dhc DHC --ds1 INSTALLED_DS1 --source-ds1 PD2_DS1 --name REL
        --dt1 REL --level ID --excel PD2R_EXCEL --d2r D2R_EXTRACT [--borrow "4 Mesa" ...] --out NEW_DIR

D2R matches automap.txt rows to its 36 built-in level types and looks every revealed tile up by its level's type, so a
fixed level shares its type's rows with the stock levels of that type (level 170 with the Pandemonium Fortress). To get
rows of its own, the level's tiles move to keys nobody else draws: every wall key, and every floor or lower-wall key a
--borrow type has a row for, gets a free main index (style) of the type's DT1s. --dt1 is the PD2R tile set that holds
copies of those tiles under the new keys (tile data and collision unchanged); the level type lists it (lvltypes File N)
and only this level's lvlprest Dt1Mask loads it. OUT/data holds the remapped DS1 and that DT1 (both local, never in Git).
Rows: walls from MXL2012-D2R `tools/automap_rows.py`, run as it is on the remapped map; floors and lower walls are the
--borrow type's own rows for the same tile (MXL adds wall rows only), with the style moved. OUT/data/global/excel/
automap.txt is the base table plus those rows: it is files/data's automap.txt. A D2R map of the type whose lookup
changes fails the build. Then this checks, on the remapped DS1 and its DT1 flags:

  cels        every cel of the level type's rows is 0..CEL_MAX (D2R's atlas; a higher one hangs the map save)
  duplicates  no two rows of one (type, code, style) overlap in sequence (the game takes the first: the other is dead);
              no tile draws the same cel twice at one cell (two layers stacking one line)
  alignment   an added row's cel is its code's template or bright cel in MXL's plan (a wl tile never gets a wr line)
  layer       levels.txt Layer is 1..LAYER_MAX (the map memory has 100 buckets) and no level of the same act on that
              Layer overlaps the level's rectangle (shared buckets are fine apart, as Cartographer's are)
  collision   walkable subtiles (a floor drawn, walk bit clear) and their components; the boundary tiles (blocked
              subtiles next to walkable ones) and how many get a line; a line on a tile with no blocked subtile fails
  markers     preset objects with an objects.txt AutoMap cel in the source DS1 and in the installed copy
Nothing here reveals the map or draws a full-map picture: the game reveals the rows as the player explores, as stock.

lookup() follows MXL2012-D2R tools/automap_render.py (https://github.com/Nugwa628/mxl2012-d2r, MIT, Copyright (c) 2026
mxl2012-d2r contributors; see NOTICE.md). Docs: docs/research/pd2-original-maps-25d/phase2c-automap.md.
"""
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from dataclasses import replace
from pathlib import Path

sys.dont_write_bytecode = True  # the MXL checkout stays read-only
CEL_MAX = 1498
LAYER_MAX = 99
FLOOR_CODES = ("fl", "sh")


class AutomapError(SystemExit):
    def __init__(self, msg):
        super().__init__("pd2_25d_automap: " + msg)


# ---- checks on plain data (tests: tools/tests/test_pd2_25d_automap.py) -------------------------------------------------
def read_rows(text: str) -> dict:
    """{LevelName: [(code, style, start, end, [cels])]} of an automap.txt, in file order."""
    lines = text.splitlines()
    head = lines[0].split("\t")
    out = {}
    for ln in lines[1:]:
        r = dict(zip(head, ln.split("\t")))
        if not r.get("LevelName") or not r.get("Style", "").lstrip("-").isdigit():
            continue
        cels = [int(r["Cel%d" % i]) for i in range(1, 5) if r.get("Cel%d" % i, "").strip().lstrip("-").isdigit()]
        out.setdefault(r["LevelName"], []).append((r["TileName"], int(r["Style"]), int(r["StartSequence"]),
                                                   int(r["EndSequence"]), [c for c in cels if c >= 0]))
    return out


def lookup(rows: list, code: str, style: int, seq: int):
    """The cels of the row for this tile: exact sequence range first, then the style's any-sequence row."""
    anyseq = None
    for c, st, a, b, cels in rows:
        if c != code or st not in (style, -1):
            continue
        if a == -1:
            anyseq = anyseq or cels
        elif a <= seq <= b:
            return cels
    return anyseq


def bad_cels(rows: list) -> list:
    return ["%s %d %d-%d cel %d" % (c, st, a, b, cel) for c, st, a, b, cels in rows for cel in cels
            if not 0 <= cel <= CEL_MAX]


def duplicate_rows(rows: list) -> list:
    out = []
    for i, (c, st, a, b, _) in enumerate(rows):
        for c2, st2, a2, b2, _ in rows[i + 1:]:
            if (c, st) == (c2, st2) and (a == a2 == -1 or (a != -1 and a2 != -1 and a <= b2 and a2 <= b)):
                out.append("%s %d: %d-%d and %d-%d" % (c, st, a, b, a2, b2))
    return out


def drawn(tiles, rows: list) -> list:
    """[(x, y, code, cel)] the automap draws for these (x, y, code, style, seq) tiles (cel pick as MXL's render)."""
    out = []
    for x, y, code, st, sq in tiles:
        cels = lookup(rows, code, st, sq)
        if cels:
            out.append((x, y, code, cels[(x * 31 + y * 17) % len(cels)]))
    return out


def duplicate_lines(cells: list) -> list:
    n = Counter((x, y, cel) for x, y, _c, cel in cells)
    return ["cel %d twice at (%d, %d)" % (cel, x, y) for (x, y, cel), k in sorted(n.items()) if k > 1]


def misaligned(added: list, plan_type: dict) -> list:
    """Added rows (level, code, style, seq, cel) whose cel is not their code's template or bright cel."""
    tpl, bright = plan_type.get("template", {}), plan_type.get("bright", {})
    return ["%s %d %d cel %d" % (code, st, sq, cel) for _lt, code, st, sq, cel in added
            if cel not in (tpl.get(code), bright.get(code))]


def layer_problems(levels: list, level_id: int) -> list:
    """levels: dicts with Id, Act, Layer, OffsetX/Y, SizeX/Y (strings, as levels.txt)."""
    def n(r, k):
        v = (r.get(k) or "").strip()
        return int(v) if v.lstrip("-").isdigit() else None
    me = next((r for r in levels if n(r, "Id") == level_id), None)
    if me is None:
        return ["level %d is not in levels.txt" % level_id]
    lay = n(me, "Layer")
    if lay is None or not 1 <= lay <= LAYER_MAX:
        return ["level %d Layer %s is not 1..%d" % (level_id, me.get("Layer"), LAYER_MAX)]

    def rect(r):
        x, y = n(r, "OffsetX"), n(r, "OffsetY")
        w, h = n(r, "SizeX") or n(r, "SizeX(N)"), n(r, "SizeY") or n(r, "SizeY(N)")
        return None if None in (x, y, w, h) or x < 0 or y < 0 else (x, y, x + w, y + h)
    a = rect(me)
    out = []
    for r in levels:
        if n(r, "Id") in (level_id, None) or n(r, "Layer") != lay or n(r, "Act") != n(me, "Act"):
            continue
        b = rect(r)
        if a is None or b is None:
            out.append("level %d shares Layer %d with level %s and one has no fixed offset" % (level_id, lay, r["Id"]))
        elif a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
            out.append("level %d overlaps level %s on Layer %d" % (level_id, r["Id"], lay))
    return out


def collision(walk: set, blocked: set, cells: list) -> dict:
    """walk / blocked: subtile (sx, sy) sets; cells: drawn() output. Components of the walkable subtiles (4-neighbour),
    the boundary tiles (holding a blocked subtile next to a walkable one) and the lines on and off them."""
    seen, sizes = set(), []
    for s in sorted(walk):
        if s in seen:
            continue
        todo, k = [s], 0
        seen.add(s)
        while todo:
            x, y = todo.pop()
            k += 1
            for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if nb in walk and nb not in seen:
                    seen.add(nb)
                    todo.append(nb)
        sizes.append(k)
    edge = {(x // 5, y // 5) for x, y in blocked
            if any(nb in walk for nb in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)))}
    stop = {(x // 5, y // 5) for x, y in blocked}
    lines = {(x, y) for x, y, code, _cel in cells if code not in FLOOR_CODES}
    return {"walkable_subtiles": len(walk), "components": sorted(sizes, reverse=True), "boundary_tiles": len(edge),
            "boundary_tiles_with_line": len(edge & lines),
            "lines_on_open_tiles": sorted("(%d, %d)" % t for t in lines - stop)}


def check(tiles, rows: list, added: list, plan_type: dict, walk: set, blocked: set, levels: list, level_id: int,
          markers: dict) -> dict:
    """The report; report["problems"] empty = pass."""
    cells = drawn(tiles, rows)
    col = collision(walk, blocked, cells)
    rep = {"tiles": len(tiles), "rows_of_type": len(rows), "rows_added": len(added),
           "drawn": dict(Counter(c for _x, _y, c, _cel in cells)), "no_row": dict(Counter(
               "%s %d %d" % (c, st, sq) for x, y, c, st, sq in tiles if c not in FLOOR_CODES
               and not lookup(rows, c, st, sq)).most_common()), "collision": col, "markers": markers}
    rep["problems"] = (["bad cel: " + p for p in bad_cels(rows)] + ["duplicate row: " + p for p in duplicate_rows(rows)]
                       + ["duplicate line: " + p for p in duplicate_lines(cells)]
                       + ["misaligned row: " + p for p in misaligned(added, plan_type)]
                       + ["layer: " + p for p in layer_problems(levels, level_id)]
                       + ["line on an open tile " + p for p in col["lines_on_open_tiles"]]
                       + ["bad marker cel %d" % c for c in markers.get("installed_cels", []) if not 0 < c <= CEL_MAX])
    return rep


# ---- the remap (plain data; same tests) -------------------------------------------------------------------------------
STYLE = (20, 0x3F)      # a DS1 floor/wall dword: main index (style) at bits 20-25, sequence at 8-13, bit 31 hidden
WALL_CODES = ("wl", "wr", "wtlr", "wtll", "wtr", "wbl", "wbr", "wld", "wrd", "wle", "wre", "co")   # MXL automap_rows


def pick_keys(tiles, borrow: list, stop: set) -> set:
    """(code, style, seq) keys to move: wall keys whose every tile blocks a subtile (stop: tiles (x, y) that do; a wall
    piece you walk through gets no line), and the other keys a borrow row covers."""
    open_walls = {(c, st, sq) for x, y, c, st, sq in tiles if c in WALL_CODES and (x, y) not in stop}
    return {(c, st, sq) for _x, _y, c, st, sq in tiles
            if (c in WALL_CODES and (c, st, sq) not in open_walls) or (c not in WALL_CODES and lookup(borrow, c, st, sq))}


def free_styles(used: set, styles) -> dict:
    """{style: new main index}: the highest main indexes (0..63) no tile of the type's DT1s uses, in style order."""
    free = [m for m in range(STYLE[1], -1, -1) if m not in used]
    styles = sorted(set(styles))
    if len(free) < len(styles):
        raise AutomapError(f"only {len(free)} free main indexes for {len(styles)} styles")
    return dict(zip(styles, free))


def remap_dword(c: int, orient: int, keys: set, new: dict, codes) -> int:
    st, sq = c >> STYLE[0] & STYLE[1], c >> 8 & 0x3F
    code = codes[orient] if orient < len(codes) else None
    if not c & 0xFF or (code, st, sq) not in keys:
        return c
    return c & ~(STYLE[1] << STYLE[0]) | new[st] << STYLE[0]


def borrowed_rows(keys: set, new: dict, borrow: list, level: str) -> list:
    """[(level, code, new style, seq, [cels])]: the borrow type's row for each moved floor or lower-wall key."""
    return [(level, c, new[st], sq, lookup(borrow, c, st, sq)) for c, st, sq in sorted(keys)
            if c not in WALL_CODES and lookup(borrow, c, st, sq)]


def stock_changes(base: list, built: list, stock_keys) -> list:
    """Keys a stock map of the type draws whose cels differ between the base rows and the built ones."""
    return ["%s %d %d" % k for k in sorted(stock_keys) if lookup(base, *k) != lookup(built, *k)]


def append_rows(text: str, rows: list) -> str:
    """automap.txt text with these (level, code, style, seq, [cels]) rows added at the end (its own line ends)."""
    nl = "\r\n" if "\r\n" in text else "\n"
    head = text.splitlines()[0].split("\t")
    lines = text.rstrip("\r\n").split(nl)
    for lt, code, st, sq, cels in rows:
        v = {"LevelName": lt, "TileName": code, "Style": str(st), "StartSequence": str(sq), "EndSequence": str(sq),
             "*Type1": "pd2r25d %s" % code}
        for i in range(4):
            v["Cel%d" % (i + 1)] = str(cels[i]) if i < len(cels) else "-1"
        lines.append("\t".join(v.get(h, "") for h in head))
    return nl.join(lines) + nl


# ---- the build (reads the MXL checkout and the extracts) -----------------------------------------------------------------
def sha(p) -> str:
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def need(p, what: str) -> Path:
    p = Path(p)
    if not p.exists():
        raise AutomapError(f"{what} is missing: {p}")
    return p


def table(path: Path) -> list:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    head = lines[0].split("\t")
    return [dict(zip(head, ln.split("\t"))) for ln in lines[1:]]




SCRUB_ENV = ("MXL_SLOT", "MXL_D2R_GAME", "MXL_EXTRACT", "MXL_D2R_BASE", "MXL2012_D2R_EXTRACT", "MXL_TABLES")


def _stage(stage: Path, excel: Path, d2r: Path, tiles: dict):
    """The layout MXL reads (MXL2012_EXTRACT): the PD2R tables and these {rel: bytes} under data/global/tiles."""
    (stage / "data/global/excel").mkdir(parents=True)
    for f in sorted(excel.iterdir()):
        if f.suffix.lower() == ".txt":
            shutil.copyfile(f, stage / "data/global/excel" / f.name.lower())
    for rel, data in tiles.items():
        p = stage / "data/global/tiles" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    for k in SCRUB_ENV:
        os.environ.pop(k, None)     # as pd2_25d_stage: only the staged inputs reach MXL
    os.environ.update(MXL2012_EXTRACT=str(stage), MXL_D2R_EXTRACT=str(d2r), MXL_TMP=str(stage / "tmp"),
                      PYTHONDONTWRITEBYTECODE="1", PYTHONHASHSEED="0")


def _open(mxl: Path, key: str, ds1_path=None):
    """(MapSource, automap_render) through MXL's map reader on the current stage."""
    if str(mxl / "tools") not in sys.path:
        sys.path.insert(0, str(mxl / "tools"))
    import automap_render as ar
    from hdkit.view.mapview import world
    ar.D2R = Path(os.environ["MXL_D2R_EXTRACT"]) / "data"
    roots = world.Roots(casc=False)
    src = world.MapSource(key, "mod", roots=roots, tables=world.Tables(roots, "mod"), ds1_path=ds1_path)
    if not src.levels:
        raise AutomapError(f"no lvlprest row names {key}.ds1")
    return src, ar


def _tiles(src, ar) -> list:
    return [(x, y, ar.CODES[o] if o < len(ar.CODES) else "o%d" % o, st, sq) for x, y, o, st, sq in ar.tiles(src.ds)]


def _walk(src) -> tuple:
    from hdkit.view.mapview import classic
    floor = {(x, y) for f in src.ds.floors() for y in range(src.ds.height) for x in range(src.ds.width)
             if int(f[y, x]) & 0xFF and not int(f[y, x]) >> 31 & 1}
    walk, blocked = set(), set()
    for y in range(src.ds.height):
        for x in range(src.ds.width):
            g = classic.cell_flags(src, x, y)
            for sy in range(5):
                for sx in range(5):
                    s = (x * 5 + sx, y * 5 + sy)
                    if int(g[sy, sx]) & 1:
                        blocked.add(s)
                    elif (x, y) in floor:
                        walk.add(s)
    return walk, blocked


def _new_dt1(dt1, picked: list) -> bytes:
    """A DT1 of these ds1-hd-compiler tiles (main already moved), laid out gap-free."""
    out, cur = [], dt1.HEADER_SIZE + dt1.TILE_SIZE * len(picked)
    for i, t in enumerate(picked):
        off, blocks = len(t.blocks) * dt1.BLOCK_SIZE, []
        for b in t.blocks:
            blocks.append(replace(b, data_offset=off))
            off += len(b.data)
        out.append(replace(t, record_index=i, block_headers_offset=cur, block_data_length=off, blocks=tuple(blocks)))
        cur += off
    return dt1.encode(dt1.Dt1("", bytes(260), dt1.HEADER_SIZE, tuple(out)))


def _rev(repo) -> str:
    r = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
    return r.stdout.strip() or "unknown"


def build(a) -> dict:
    mxl, dhc = need(Path(a.mxl), "--mxl"), need(Path(a.dhc), "--dhc")
    need(mxl / "tools" / "automap_rows.py", "--mxl (an MXL2012-D2R checkout)")
    need(dhc / "compiler" / "legacy" / "dt1.py", "--dhc (a ds1-hd-compiler checkout)")
    d2r = Path(a.d2r).resolve()
    base = need(Path(a.base) if a.base else d2r / "data/global/excel/automap.txt", "the base automap.txt")
    need(d2r / "data/global/ui/automap/maximap.dc6", "D2R's automap art in --d2r (global/ui/automap, hd/global/ui/automap)")
    ds1, src_ds1, excel = need(a.ds1, "--ds1"), need(a.source_ds1, "--source-ds1"), need(a.excel, "--excel")
    out = Path(a.out)
    if out.exists() and any(out.iterdir()):
        raise AutomapError(f"--out {out} is not empty; a clean build needs a new folder")
    name, dt1_rel = a.name.replace("\\", "/").lower(), a.dt1.replace("\\", "/").lower()
    key = name[:-len(".ds1")] if name.endswith(".ds1") else name
    sys.path.insert(0, str(dhc))
    from compiler.legacy import ds1 as dhc_ds1, dt1 as dhc_dt1
    base_rows = read_rows(base.read_bytes().decode("utf-8", errors="replace"))
    borrow = [r for b in a.borrow for r in base_rows.get(b, [])]
    with tempfile.TemporaryDirectory(prefix="pd2_25d_am_") as tmp:
        _stage(Path(tmp) / "a", excel, d2r, {key + ".ds1": ds1.read_bytes()})
        src, ar = _open(mxl, key)
        lt = ar.level_type_name(src.levels[0]["level_type"])
        if dt1_rel not in [r.lower() for r, _p in src.files]:
            raise AutomapError(f"--dt1 {dt1_rel} is not a tile set the level loads (lvltypes File N, lvlprest Dt1Mask)")
        tiles = _tiles(src, ar)
        _w, stop = _walk(src)
        keys = pick_keys(tiles, borrow, {(x // 5, y // 5) for x, y in stop})
        lib = {r: dhc_dt1.decode(Path(p).read_bytes(), r) for r, p in src.files if p is not None and r != dt1_rel}
        new = free_styles({t.main for d in lib.values() for t in d.tiles}, [k[1] for k in keys])
        picked = []
        for code, st, sq in sorted(keys):
            o = ar.CODES.index(code)
            picked += [replace(t, main=new[st]) for t in lib[src.lib.file_of[(o, st, sq)]].tiles if t.key == (o, st, sq)]
        ir = dhc_ds1.decode(ds1.read_bytes())
        ir.floors = [[remap_dword(c, 0, keys, new, ar.CODES) for c in f] for f in ir.floors]
        for w in ir.walls:
            w.tiles = [remap_dword(c, o & 0xFF, keys, new, ar.CODES) for c, o in zip(w.tiles, w.orientations)]
        moved = {key + ".ds1": dhc_ds1.encode(ir), dt1_rel: _new_dt1(dhc_dt1, picked)}
        _stage(Path(tmp) / "b", excel, d2r, moved)
        am = out / "data/global/excel/automap.txt"
        r = subprocess.run([sys.executable, str(mxl / "tools/automap_rows.py"), str(am), "--plan",
                            str(out / "automap_plan.json"), "--map", key, "--base", str(base), "--d2r", str(d2r)],
                           cwd=tmp, capture_output=True, text=True)
        if r.returncode:
            raise AutomapError("automap_rows failed (a stock level would change, or an input is wrong):\n"
                               + (r.stdout + r.stderr)[-3000:])
        plan = json.loads((out / "automap_plan.json").read_text("utf-8"))
        tpl = plan["types"].get(lt, {}).get("template", {})
        # shortcut: MXL's bright cels (a dim type's walls) need its automap_art sheets; the template cels need no art
        added = [(r[0], r[1], r[2], r[3], tpl.get(r[1], r[4])) for r in plan["rows"]]
        lent = borrowed_rows(keys, new, borrow, lt)
        am.write_bytes(append_rows(base.read_bytes().decode("utf-8"), [(lt_, c, st, sq, [cel]) for lt_, c, st, sq, cel
                                                                       in added] + lent).encode("utf-8"))
        src, ar = _open(mxl, key)
        tiles2 = _tiles(src, ar)
        if sorted((x, y, c, new[st] if (c, st, sq) in keys else st, sq) for x, y, c, st, sq in tiles) != sorted(tiles2):
            raise AutomapError("the remapped DS1 does not hold the same tiles under the new keys")
        walk, blocked = _walk(src)
        old, _ = _open(mxl, key, src_ds1)
        markers = {"source": len(ar.object_cells(old)), "installed_cels": [c for _x, _y, c in ar.object_cells(src)]}
        markers["installed"] = len(markers["installed_cels"])
        import automap_rows as amr
        stock = set().union(*[amr._d2r_map_keys(k) for k, lts in amr.d2r_maps().items() if lt in lts])
    for rel, data in moved.items():
        p = out / "data/global/tiles" / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    rows = read_rows(am.read_text("utf-8", errors="replace")).get(lt, [])
    rep = check(tiles2, rows, added, plan["types"].get(lt, {}), walk, blocked, table(excel / "levels.txt"), a.level,
                markers)
    rep["problems"] += ["stock key changes: " + p for p in stock_changes(base_rows.get(lt, []), rows, stock)]
    rep["problems"] += ["moved key without a row: %s %d %d" % (c, new[st], sq) for c, st, sq in sorted(keys)
                        if not lookup(rows, c, new[st], sq)]
    rep.update(level=a.level, level_type=lt, name=name, dt1=dt1_rel, styles_moved=new, keys_moved=len(keys),
               tiles_in_dt1=len(picked), rows_borrowed=len(lent), stock_keys_checked=len(stock))
    manifest = {"schema": "pd2r.25d-automap/2", "report": rep, "borrow": a.borrow,
                "inputs": {"ds1": sha(ds1), "source_ds1": sha(src_ds1), "base_automap": sha(base),
                           **{f: sha(excel / (f + ".txt")) for f in ("levels", "lvlprest", "lvltypes")}},
                "tools": {"mxl": _rev(mxl), "ds1_hd_compiler": _rev(dhc)},
                "outputs": {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob("*")) if p.is_file()}}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return rep


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build")
    for k in ("mxl", "dhc", "ds1", "source_ds1", "name", "dt1", "excel", "d2r", "out"):
        b.add_argument("--" + k.replace("_", "-"), required=True)
    b.add_argument("--level", type=int, required=True)
    b.add_argument("--borrow", action="append", default=[], help="an automap LevelName whose floor rows to reuse")
    b.add_argument("--base", default=None, help="the automap.txt to add to (default: the D2R extract's)")
    a = ap.parse_args(argv)
    rep = build(a)
    print(json.dumps(rep, indent=1, default=str))
    return 1 if rep["problems"] else 0


if __name__ == "__main__":
    sys.exit(main())
