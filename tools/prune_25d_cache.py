"""Inventory the shared 2.5D cache (PD2R_25D_CACHE) and, only with --delete, remove what nothing uses (#2506).

    py -3 tools/prune_25d_cache.py --game D2R_DIR [--cache DIR] [--checkout DIR ...] --slots DIR [--delete]

A dry run by default: it prints what is live, what is orphaned and the bytes a delete would free (a file hard-linked
from outside the orphans frees nothing). Live, so never deleted:
- CACHE/installed/<key> trees a directory junction points at (every Slot*/mods under --slots and every checkout's
  files/data are scanned without entering a junction; a junction leading outside the cache is scanned at its target);
- the installed key and every map step entry (stage 1x, upscale, stage 4x, light) of each checkout's own
  tools/pd2_25d_install.py on its own files/data, with and without PD2R_25D_FINE_KEYS (default: every git worktree);
- anything changed in the last --min-age hours, and a <key>.<pid>.tmp whose process runs.
Never touched: the Real-ESRGAN tile cache (esrgan/objects, esrgan/tiles), the tool downloads and devices.json.
--delete refuses while any 2.5D build runs or any checkout's keys could not be computed; each orphan is renamed to
<name>.del first (whole or not at all for a reader) and removed without entering a junction. The file name has no
pd2_25d_ prefix on purpose: the installed tree's key hashes every pd2_25d_*.py.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parent
sys.path.insert(0, str(TOOLS))
import pd2_25d_install as I  # noqa: E402

# Run in each checkout's own tools/ (its key code may differ from this one): -> {"installed": key, "maps": [keys]}.
# Read only: it never probes the GPU (the stored devices.json keys the steps) and never writes a .sha file.
KEYS = r'''
import json, os, sys, tempfile
from pathlib import Path
checkout, game, toolkit, cache = map(Path, sys.argv[1:5])
sys.path.insert(0, str(checkout / "tools"))
import pd2_25d_install as I
data = checkout / "files" / "data"
todo = I.maps(data)
out = {"installed": [], "maps": []}
for fine in ([False, True] if hasattr(I, "FINE_KEYS") else [False]):
    I.FINE_KEYS = fine
    out["installed"].append(I.cache_key({".build.info": I.sha_bytes((game / ".build.info").read_bytes())}, data,
                                        I.MXL_REV, json.dumps(I.U.PINS, sort_keys=True), todo))
if todo:
    store = cache / "maps"
    with tempfile.TemporaryDirectory(prefix="prune_25d_") as tmp:
        d2r = I.d2r_extract(game, toolkit, Path(tmp), I.d2r_files(todo))
    mxl = Path(os.environ["PD2R_MXL"]) if os.environ.get("PD2R_MXL") else cache / f"pd2r25d-{I.MXL_REV[:12]}"
    env = {"mxl_code": {f.relative_to(mxl).as_posix(): I.sha_bytes(f.read_bytes()) for f in sorted((mxl / "tools").rglob("*.py"))},
           "runtime": I.U.runtime(), "devices": json.loads((cache / "devices.json").read_text("utf-8"))["devices"]}
    def kept(key, sub=""):
        f = store / key / (f".sha-{sub}" if sub else ".sha")
        return f.read_text("utf-8").strip() if f.exists() else I.tree_sha(store / key / "out" / sub)
    for fine in ([False, True] if hasattr(I, "FINE_KEYS") else [False]):
        I.FINE_KEYS = fine
        for m in todo:
            k1 = I.map_key(m, data, d2r, env)
            out["maps"].append(k1)
            if not (store / k1 / ".done").exists():
                continue
            ku = I.step_key(step="upscale", export=kept(k1, "export"), code=I.code_of("pd2_25d_upscale.py"), mxl=I.MXL_REV,
                            esrgan=I.U.PINS, env=env)
            out["maps"].append(ku)
            if not (store / ku / ".done").exists():
                continue
            k4 = I.step_key(step="stage 4x", stage1=k1, out1=kept(k1, "1x"), atlas=kept(ku))
            out["maps"].append(k4)
            if (store / k4 / ".done").exists():
                out["maps"].append(I.light_key(m, data, d2r, kept(k4), env))
print(json.dumps(out))
'''


def checkouts(repo: Path) -> list:
    """Every worktree of REPO's git repository that has the 2.5D install."""
    r = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"], capture_output=True, text=True, check=True)
    trees = [Path(ln[len("worktree "):]) for ln in r.stdout.splitlines() if ln.startswith("worktree ")]
    return [t for t in trees if (t / "tools/pd2_25d_install.py").is_file()]


def live_keys(trees: list, game: Path, toolkit: Path | None, cache: Path) -> tuple:
    """-> (live keys, {checkout: error}) from KEYS run in each checkout."""
    keys, failed = set(), {}
    for t in trees:
        r = subprocess.run([sys.executable, "-c", KEYS, str(t), str(game), str(toolkit or ""), str(cache)],
                           capture_output=True, text=True)
        try:
            got = json.loads(r.stdout.strip().splitlines()[-1])
            keys.update(got["installed"], got["maps"])
        except (ValueError, IndexError, KeyError, TypeError):
            if not (t / "tools/pd2_25d_install.py").is_file():
                continue   # removed while this ran (a lane's worktree): it references nothing now
            failed[str(t)] = (r.stderr.strip().splitlines() or ["no output"])[-1]
    return keys, failed


def junction_targets(roots: list, cache: Path) -> set:
    """Resolved targets inside CACHE of every junction or symlink below ROOTS. No link is entered; one leading outside
    the cache is scanned at its target (a slot's mods may be a junction to another drive)."""
    cache = os.path.normcase(os.path.realpath(cache))
    found, seen, todo = set(), set(), [str(r) for r in roots if os.path.isdir(r)]
    while todo:
        d = todo.pop()
        key = os.path.normcase(os.path.realpath(d))
        if key in seen:
            continue
        seen.add(key)
        try:
            entries = list(os.scandir(d))
        except OSError:
            continue
        for e in entries:
            if e.is_junction() or e.is_symlink():
                target = os.path.normcase(os.path.realpath(e.path))
                if target == cache or target.startswith(cache + os.sep):
                    found.add(target)
                elif os.path.isdir(target):
                    todo.append(target)
            elif e.is_dir(follow_symlinks=False):
                todo.append(e.path)
    return found


def running_builds() -> list:
    """Command lines of running processes that run a pd2_25d tool (an install, a step, a lane's build)."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | ForEach-Object { $_.CommandLine }"], capture_output=True, text=True)
    return [c for c in r.stdout.splitlines() if "pd2_25d_" in c and "prune_25d_cache" not in c]


def candidates(cache: Path) -> list:
    """(kind, path) of everything this may remove: map step entries, installed trees, their .tmp/.del leftovers and
    the upscale's temporary folders."""
    out = []
    for kind in ("maps", "installed"):
        if (cache / kind).is_dir():
            out += [(kind, p) for p in (cache / kind).iterdir() if p.is_dir() and not p.is_junction()]
    if (cache / "esrgan/tmp").is_dir():
        out += [("esrgan tmp", p) for p in (cache / "esrgan/tmp").iterdir()]
    return out


def is_live(kind: str, p: Path, keys: set, linked: set, now: float, min_age: float) -> str:
    """Why P stays ('' when it is orphaned)."""
    if any(t == os.path.normcase(os.path.realpath(p)) or t.startswith(os.path.normcase(os.path.realpath(p)) + os.sep)
           for t in linked):
        return "junction"
    name = p.name
    if name.endswith(".tmp") and name.count(".") >= 2 and name.split(".")[1].isdigit() and I.pid_running(int(name.split(".")[1])):
        return "building"
    if kind != "esrgan tmp" and name in keys:
        return "key"
    if now - newest_mtime(p) < min_age * 3600:
        return "recent"
    return ""


def newest_mtime(p: Path) -> float:
    """P's own mtime and its top-level children's (a build touches the entry folder and its .done/out)."""
    try:
        return max([p.stat().st_mtime] + [c.stat().st_mtime for c in p.iterdir()]) if p.is_dir() else p.stat().st_mtime
    except OSError:
        return time.time()


def files(p: Path):
    """Every file below P, never entering a junction."""
    if p.is_file():
        yield p
        return
    for root, dirs, names in os.walk(p):
        dirs[:] = [d for d in dirs if not os.path.isjunction(os.path.join(root, d)) and not os.path.islink(os.path.join(root, d))]
        for n in names:
            yield Path(root) / n


def freed_bytes(paths: list) -> tuple:
    """(bytes all of PATHS hold, bytes deleting all of them frees): a file whose hard links are not all inside PATHS
    frees nothing."""
    inodes = {}
    for p in paths:
        for f in files(p):
            try:
                st = os.stat(f, follow_symlinks=False)
            except OSError:
                continue
            got = inodes.setdefault((st.st_dev, st.st_ino), [st.st_size, st.st_nlink, 0])
            got[2] += 1
    return sum(v[0] for v in inodes.values()), sum(v[0] for v in inodes.values() if v[2] >= v[1])


def remove(p: Path):
    """P renamed to <name>.del (a reader sees it whole or not at all), then removed without entering a junction."""
    gone = p if p.suffix == ".del" else p.rename(p.with_name(p.name + ".del"))
    shutil.rmtree(gone, onexc=I.writable)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", required=True, help="a D2R folder (its .build.info and CASC are read, never written)")
    ap.add_argument("--cache", default=I.default_cache())
    ap.add_argument("--toolkit", help="the toolkit checkout with modkit (default: modkit importable)")
    ap.add_argument("--checkout", action="append", help="a checkout whose keys stay (repeat; default: every git worktree)")
    ap.add_argument("--slots", default=os.environ.get("PD2R_SLOTS_DIR"),
                    help="the folder of the game slots (default: PD2R_SLOTS_DIR); each Slot*/mods is scanned for junctions")
    ap.add_argument("--min-age", type=float, default=24, help="hours: anything changed since stays")
    ap.add_argument("--delete", action="store_true", help="remove the orphans (default: report only)")
    a = ap.parse_args(argv)
    if not a.slots:
        ap.error("--slots (or PD2R_SLOTS_DIR) is required: the trees the slots' junctions point at must stay")
    cache, game = Path(a.cache), Path(a.game)
    trees = [Path(c) for c in a.checkout] if a.checkout else checkouts(TOOLS.parent)
    keys, failed = live_keys(trees, game, Path(a.toolkit) if a.toolkit else None, cache)
    roots = [*Path(a.slots).glob("Slot*/mods"), *(t / "files/data" for t in trees)]
    linked = junction_targets(roots, cache)
    now, kept, orphans = time.time(), {}, []
    for kind, p in candidates(cache):
        why = is_live(kind, p, keys, linked, now, a.min_age)
        if why:
            kept[f"{kind} {why}"] = kept.get(f"{kind} {why}", 0) + 1
        else:
            orphans.append((kind, p))
    total, freed = freed_bytes([p for _k, p in orphans])
    by_kind = {}
    for kind, _p in orphans:
        by_kind[kind] = by_kind.get(kind, 0) + 1
    print(json.dumps({"checkouts": len(trees), "checkouts_failed": failed, "live_keys": len(keys),
                      "junction_targets": sorted(linked), "kept": kept, "orphans": by_kind,
                      "orphan_bytes": total, "reclaimable_bytes": freed,
                      "reclaimable_gib": round(freed / 2**30, 2)}, indent=1))
    if not a.delete:
        return 0
    busy = running_builds()
    if busy or failed:
        print("not deleting: " + ("a 2.5D build runs: " + busy[0] if busy else f"{len(failed)} checkouts have no keys"))
        return 1
    linked = junction_targets(roots, cache)
    for kind, p in orphans:
        if is_live(kind, p, keys, linked, time.time(), a.min_age):
            continue   # used since the inventory
        try:
            remove(p)
        except OSError as e:
            print(f"kept {p}: {e}")   # a file still open: the next run takes the rest
    print(f"deleted {len(orphans)} orphans")
    return 0


if __name__ == "__main__":
    sys.exit(main())
