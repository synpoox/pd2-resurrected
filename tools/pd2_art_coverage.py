"""Art coverage and comparison metrics of every 2.5D layout, read from the 2.5D cache (#2937, HR-20 of #2842).

    py -3 tools/pd2_art_coverage.py [--cache DIR] [--map NAME ...] [--jobs N] [--json OUT.json] [--md OUT.md]

Read only: nothing is built, upscaled or written to the cache. For each layout of files/data (pd2_25d_install.maps) it
takes the newest stage 1x export in CACHE/maps, the stock 4x upscale made from that export and the art step made from
it (all matched by the export atlases' names and sha, which upscale.json records as in_png), then reports:

- coverage, in unique tiles (pd2_art_register.tile_sha): tiles; remastered (a manifest row lists the layout); of those,
  owner-accepted gate misses; stock 4x (no row); of those, tiles with any owner-accepted.json entry (e.g. "not
  painted": the owner let it ship as stock 4x); planned in some
  tools/data/pd2_art/*.plan.json batch for the layout but without a row;
- art: "current" when the cached art step put exactly today's manifest rows on the layout, "stale" when only an older
  one is cached (its metrics are then of that older art), "none" when no art step is cached, "-" when it has no row;
- the plan's section 6 metrics (pd2_art_qa.LIMITS), per 4x atlas cell, art step against stock upscale: silhouette
  (alpha equal), registration (phase shift, px at 4x), colour (mean luma shift, dE00 of the means), detail (Laplacian
  variance of the opaque interior, art at or above stock), luma change over the art atlases' opaque pixels (stricter
  than the plan's whole frame: atlases without art would only dilute it) and the art step's own halo/seam stats.
  Joins need a rendered scene: pd2_art_qa.py per spot, not here.

Exit 1 when a layout has no cached export or its art is not current (stale, none, or no row while a plan lists tiles
for it): the final run after the rebuild must pass.

The newest export per layout stands for the installed one (shortcut: a cache holding a newer, never-installed export of
a layout would be read instead; pass the install's key list if that ever matters).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import pd2_25d_upscale as U  # noqa: E402
import pd2_art_qa as qa  # noqa: E402
from pd2_25d_art import MANIFEST, rows  # noqa: E402
from pd2_art_register import ACCEPTED, tile_sha  # noqa: E402

PLANS = HERE / "data" / "pd2_art"


def _json(p: Path):
    return json.loads(p.read_text("utf-8"))


def _mtime(d: Path) -> float:
    return (d / ".done").stat().st_mtime


def index(maps_dir: Path) -> tuple:
    """-> ({layout: [stage 1x dirs]}, {export key: [upscale dirs]}, {export key: [art dirs]}); an export key is the
    frozenset of its (atlas name, PNG sha): a floor atlas is named after its map, and v2/v3 often share its pixels."""
    s1, up, art = {}, {}, {}
    for d in maps_dir.iterdir():
        o = d / "out"
        if not (d / ".done").exists():
            continue
        if (o / "1x" / "manifest.json").exists():
            s1.setdefault(Path(_json(o / "1x" / "manifest.json")["name"]).stem, []).append(d)
        elif (o / "upscale.json").exists():
            key = frozenset((k, v["in_png"]) for k, v in _json(o / "upscale.json")["atlases"].items())
            (art if (o / "art.json").exists() else up).setdefault(key, []).append(d)
    return s1, up, art


def planned(plans: Path = PLANS) -> dict:
    """{layout: set of tile shas some plan batch listing it puts on a sheet}."""
    out = {}
    for p in sorted(plans.glob("*.plan.json")):
        for b in _json(p).get("batches", ()):
            tiles = {t for s in b.get("sheets", ()) for t in s.get("tiles", ())}
            for m in b.get("maps", ()):
                out.setdefault(m, set()).update(tiles)
    return out


def cell_metrics(stock: np.ndarray, rem: np.ndarray) -> dict:
    """One 4x cell, stock upscale against art step (same size RGBA)."""
    op = stock[..., 3] > 0
    ls, lr = qa.luma(stock) * op, qa.luma(rem) * op          # bled colour outside the alpha is not the picture
    inner = op[1:-1, 1:-1] & op[:-2, 1:-1] & op[2:, 1:-1] & op[1:-1, :-2] & op[1:-1, 2:]

    def lap(g):
        return (g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:])[inner]
    ds, dr = lap(ls), lap(lr)
    return {"alpha_equal": bool(((rem[..., 3] > 0) == op).all()),
            "shift": qa.phase_shift(ls, lr) if op.any() else 0.0,
            "luma": abs(float(lr[op].mean() - ls[op].mean())) if op.any() else 0.0,
            "de00": float(qa.de00(qa.to_lab(stock[..., :3][op].mean(0)), qa.to_lab(rem[..., :3][op].mean(0)))) if op.any() else 0.0,
            "sharper": bool(dr.var() >= ds.var()) if ds.size else True}


def measure(export: Path, up: Path, art: Path) -> dict:
    """Section 6 metrics of the cells art.json lists, over every art atlas."""
    cells, sums, done = [], np.zeros(2), _json(art / "art.json")["atlases"]
    halo, seam = [], []
    for name, a in sorted(done.items()):
        table = _json(export / f"{name}_atlas.json")
        S, R = U.load(up / f"{name}_atlas.png"), U.load(art / f"{name}_atlas.png")
        op = S[..., 3] > 0
        w = np.array([0.2126, 0.7152, 0.0722])
        sums += [sum(w[c] * S[..., c].sum(where=op, dtype=np.float64) for c in range(3)),
                 sum(w[c] * R[..., c].sum(where=op, dtype=np.float64) for c in range(3))]
        k = U.SCALE
        for tile, ax, ay, cw, ch in U.cells(table):
            if tile in a["art"]:
                sl = np.s_[ay * k:(ay + ch) * k, ax * k:(ax + cw) * k]
                cells.append(cell_metrics(S[sl], R[sl]))
        halo += [a["halo_max"]] if a.get("halo_max") is not None else []
        seam += [a["seam_ratio_max"]] if a.get("seam_ratio_max") is not None else []
    if not cells:
        return {}
    L, n = qa.LIMITS, len(cells)

    def share(f):
        return round(sum(map(f, cells)) / n, 4)
    m = {"cells": n,
         "silhouette": share(lambda c: c["alpha_equal"]),
         "registration_within_2px": share(lambda c: c["shift"] <= L["registration_px4x"]),
         "registration_max_px4x": round(max(c["shift"] for c in cells), 2),
         "luma_within_1": share(lambda c: c["luma"] <= L["luma_shift"]),
         "luma_max": round(max(c["luma"] for c in cells), 3),
         "de00_within_3": share(lambda c: c["de00"] <= L["de00"]),
         "de00_max": round(max(c["de00"] for c in cells), 3),
         "atlas_luma_change": round(float(abs(sums[1] - sums[0]) / max(sums[0], 1e-6)), 5),
         "detail_at_least_stock": share(lambda c: c["sharper"]),
         "halo_max": max(halo) if halo else None, "seam_ratio_max": max(seam) if seam else None}
    m["pass"] = {"silhouette": m["silhouette"] == 1.0,
                 "registration": m["registration_within_2px"] >= L["registration_share"],
                 "colour": bool(m["luma_max"] <= L["luma_shift"] and m["de00_max"] <= L["de00"] and m["atlas_luma_change"] <= L["frame_luma"]),
                 "detail": m["detail_at_least_stock"] >= L["detail_share"]}
    return m


def layout(name: str, s1: list, up: dict, art: dict, manifest: Path, plan: set, accepted: dict) -> dict:
    """Coverage and metrics of one layout from its cached step folders (see index)."""
    s = max(s1, key=_mtime) / "out" / "export"
    rws = rows(manifest, name)
    key = frozenset((p.name[:-len("_atlas.png")], U.sha(p)) for p in s.glob("*_atlas.png"))
    tiles, want = set(), {}
    for js in sorted(s.glob("*_atlas.json")):
        small, atlas = U.load(js.with_name(js.name[:-len(".json")] + ".png")), js.name[:-len("_atlas.json")]
        for tile, ax, ay, w, h in U.cells(_json(js)):
            t = tile_sha(small[ay:ay + h, ax:ax + w])
            tiles.add(t)
            if t in rws:
                want.setdefault(atlas, {})[tile] = rws[t]["art"]
    rem = tiles & set(rws)
    stock = tiles - rem
    out = {"layout": name, "tiles": len(tiles), "remastered": len(rem),
           "remastered_owner_accepted": sum(1 for t in rem if t in accepted and accepted[t].get("gate") != "not painted"),
           "stock": len(stock), "stock_owner_accepted": sum(1 for t in stock if t in accepted),
           "planned_without_row": len((plan & tiles) - rem), "art": "-", "metrics": {}}
    ups = up.get(key)
    if not ups:
        out["art"] = "no stock upscale cached"
        return out
    cands = sorted(art.get(key, ()), key=_mtime, reverse=True)
    if not cands:
        out["art"] = "none" if rem else "-"
        return out
    cur = [d for d in cands if {a: v["art"] for a, v in _json(d / "out" / "art.json")["atlases"].items()} == want]
    out["art"] = "current" if cur else ("stale" if rem else "stale (no row now)")
    out["metrics"] = measure(s, max(ups, key=_mtime) / "out", (cur or cands)[0] / "out")
    return out


def not_current(results: list) -> list:
    """Layouts whose cached art is not exactly today's manifest rows; a layout without rows passes only when no plan
    lists tiles for it (planned but not registered yet is not done)."""
    return [r["layout"] for r in results
            if not (r["art"] == "current" or (r["art"] == "-" and not r["planned_without_row"]))]


def _pct(v):
    return "" if v is None else f"{100 * v:.1f}"


def table(results: list) -> str:
    """Markdown coverage + metrics table, one row per layout, and a totals line."""
    head = ("| layout | tiles | remastered (owner-acc.) | stock 4x (owner-acc.) | planned, no row | art | reg <=2px % | "
            "luma <=1 % / max | dE00 <=3 % / max | atlas luma % | detail % | halo max | pass |")
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for r in results:
        m = r["metrics"]
        ok = ",".join(k[:3] for k, v in m.get("pass", {}).items() if not v) or ("ok" if m else "")
        lines.append(f"| {r['layout']} | {r['tiles']} | {r['remastered']} ({r['remastered_owner_accepted']}) | "
                     f"{r['stock']} ({r['stock_owner_accepted']}) | {r['planned_without_row']} | {r['art']} | "
                     f"{_pct(m.get('registration_within_2px'))} | "
                     + (f"{_pct(m['luma_within_1'])} / {m['luma_max']} | {_pct(m['de00_within_3'])} / {m['de00_max']} | "
                        f"{100 * m['atlas_luma_change']:.2f} | {_pct(m['detail_at_least_stock'])} | {m['halo_max']} | "
                        f"{'ok' if ok == 'ok' else 'miss: ' + ok} |" if m else " |  |  |  |  |  |"))
    t = {k: sum(r[k] for r in results) for k in ("tiles", "remastered", "remastered_owner_accepted", "stock",
                                                 "stock_owner_accepted", "planned_without_row")}
    arts = {}
    for r in results:
        arts[r["art"]] = arts.get(r["art"], 0) + 1
    lines.append(f"\n{len(results)} layouts; layout-tiles {t['tiles']}: remastered {t['remastered']} "
                 f"({t['remastered_owner_accepted']} owner-accepted misses), stock 4x {t['stock']} "
                 f"({t['stock_owner_accepted']} owner-accepted), planned without row {t['planned_without_row']}; art "
                 + ", ".join(f"{k} {v}" for k, v in sorted(arts.items())) + ".")
    return "\n".join(lines)


def _job(args):
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None   # the cache's own 8192 x 16384 atlases, not untrusted input
    return layout(*args)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--cache", help="2.5D cache (default PD2R_25D_CACHE, else the install's default)")
    ap.add_argument("--map", action="append", help="layout (DS1 stem); default: all of files/data")
    ap.add_argument("--jobs", type=int, default=8,
                    help="worker processes (each holds up to two 8192 x 16384 atlases, ~1.5 GB; leave the box headroom)")
    ap.add_argument("--manifest", default=str(MANIFEST))
    ap.add_argument("--json", help="write the full report here")
    ap.add_argument("--md", help="write the markdown table here (default: stdout)")
    a = ap.parse_args(argv)
    t0 = time.time()
    import pd2_25d_install as I   # here: it is heavy and tests need only layout()
    cache = Path(a.cache or os.environ.get("PD2R_25D_CACHE") or I.default_cache())
    names = a.map or [Path(m["name"]).stem for m in I.maps(I.ROOT / "files" / "data")]
    s1, up, art = index(cache / "maps")
    plan, accepted = planned(), (_json(ACCEPTED) if ACCEPTED.is_file() else {})
    missing = [n for n in names if n not in s1]
    jobs = [(n, s1[n], up, art, Path(a.manifest), plan.get(n, set()), accepted) for n in names if n in s1]
    with ProcessPoolExecutor(max(1, a.jobs)) as ex:
        results = list(ex.map(_job, jobs))
    md = table(results) + (f"\nNo stage 1x export cached for: {', '.join(missing)}." if missing else "")
    bad = not_current(results)
    md += f"\nNot current ({len(bad)}): {', '.join(bad)}." if bad else ""
    md += f"\nMeasured in {time.time() - t0:.0f} s from {cache} (read only)."
    if a.json:
        Path(a.json).write_text(json.dumps({"schema": "pd2r.art-coverage/1", "layouts": results, "missing": missing},
                                           indent=1) + "\n", encoding="utf-8")
    if a.md:
        Path(a.md).write_text(md + "\n", encoding="utf-8")
    else:
        print(md)
    return 1 if missing or bad else 0   # the final run must show every layout's art built from today's rows


if __name__ == "__main__":
    sys.exit(main())
