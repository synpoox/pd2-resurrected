"""Extract the PD2 baseline's data files into git-ignored pd2-data/ (ADR 0007: the gate and tools/pd2_import.py read it).

    python tools/pd2_extract.py [--install DIR]

The PD2 install is --install, else the PD2R_PD2_INSTALL environment variable (the runner's repository variable of that
name on CI). pd2-baseline.json pins only what the install must hold, never where it is, so its stamp (the shared
extract's key) is the same on every machine and drive.

d2rAI-toolkit's shared/classic_import extract does the work: it refuses an install whose archives differ from
pd2-baseline.json, then writes the files the baseline's "extract" patterns name (every file of pd2data.mpq, the skill
icon sheets, the item pictures, the missile DCC, the automap cels, animdata.d2, the DT1 tiles and the WAVs of
pd2assets.mpq, and the DS1 maps of pd2maps.mpq; ADR 0002 amendment) to pd2-data/data/... (lower-case paths, forward
slashes), then baseline.json last, which pd2_merge reads to refuse a stale extract. With a cache root (PD2R_CACHE)
and no --out, it fills the cache's extract for this stamp, <cache>/extract/<stamp>, which every checkout finds from its
pd2-baseline.json (pd2_table.pd2_extract): no checkout links to it, so deleting a worktree never empties it (#2858). A
run holds the cache's lock, so extracts never run at once (#440), and extracts into a sibling folder that replaces the
old one only when complete, so an interrupted run leaves the previous extract in place.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import pd2_table  # noqa: F401  (first: puts the toolkit on sys.path)
from shared.classic_import import cache, extract

ROOT = Path(__file__).resolve().parent.parent


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--install", type=Path, help="PD2 folder (default: $PD2R_PD2_INSTALL)")
    ap.add_argument("--out", type=Path, help="output folder (default: the shared cache's extract for this stamp, "
                                                  "else pd2-data/)")
    ap.add_argument("--baseline", type=Path, default=ROOT / "pd2-baseline.json")
    a = ap.parse_args(argv)
    # a baseline file that still names its install (the toolkit's format allows it) is the last resort
    given = a.install or os.environ.get("PD2R_PD2_INSTALL") or json.loads(a.baseline.read_text("utf-8")).get("install")
    if not given:
        ap.error("no PD2 install: pass --install DIR or set PD2R_PD2_INSTALL")
    install = Path(given)
    legacy = ROOT / "pd2-data"
    if cache.is_link(legacy):  # the junction older runs made (#2858): readers no longer follow it
        os.rmdir(legacy) if os.name == "nt" else legacy.unlink()  # the link only, never the target's files
        print(f"removed the link {legacy}")
    return extract_atomic(install, a.out or pd2_table.pd2_extract(ROOT), a.baseline)


def extract_atomic(install: Path, out: Path, baseline: Path) -> int:
    """The toolkit's extract into out.new, then swapped in for out, under the cache's lock (#440): the toolkit's
    extract() empties its folder first, so a run stopped there would leave every reader an empty extract (#2858).
    shortcut: the swap lives here, not in the toolkit's extract(); move it upstream when another project needs it."""
    stamp = extract.stamp(baseline.read_bytes())
    new, old = out.with_name(out.name + ".new"), out.with_name(out.name + ".old")
    with cache.lock((cache.root() or out.parent) / "extract.lock"):
        if cache.is_link(out):
            print(f"{out} is a junction: remove only the link (cmd /c rmdir, never rm -r), then run again (#2858)",
                  file=sys.stderr)
            return 1
        if old.is_dir():  # a run stopped mid-swap: its old folder is the last complete extract
            shutil.rmtree(old) if out.exists() else old.rename(out)
        done = out / "baseline.json"
        if done.is_file() and done.read_bytes() == stamp:
            print(f"{out} is current, skipping extract")
            return 0
        if out.is_dir() and any(out.iterdir()) and not done.is_file():
            print(f"{out} holds files but no baseline.json, so it is not an extract: move it away by hand", file=sys.stderr)
            return 1
        if new.exists():
            shutil.rmtree(new)  # an unfinished run's
        rc = extract.extract(install, new, baseline)
        if rc:
            return rc
        if out.exists():
            out.rename(old)
        new.rename(out)
        shutil.rmtree(old, ignore_errors=True)
        print(f"{out} replaced")
        return 0


if __name__ == "__main__":
    sys.exit(main())
