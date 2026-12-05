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
old one only when complete, so an interrupted run leaves the previous extract in place. The cache's extract is
write-once and read-only: a finished one is never replaced (a new baseline is a new stamp, so a new folder) and its
files are read-only and, on Windows, deny delete to everyone (protect), so a recursive delete that reaches it through a
link fails instead of emptying it. To delete an old one on purpose: icacls <folder> /remove:d *S-1-1-0 /t, then
attrib -r /s on its files.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import stat
import subprocess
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
    out = a.out or pd2_table.pd2_extract(ROOT, a.baseline)  # keyed by the baseline being extracted
    kit = cache.root()
    return extract_atomic(install, out, a.baseline, shared=bool(kit) and same(out.parent, kit / "extract"))


def same(a: Path, b: Path) -> bool:
    """One folder however it is spelt (.., case, links): `--out <cache>/extract/../extract/<key>` is still shared."""
    return os.path.normcase(os.path.realpath(a)) == os.path.normcase(os.path.realpath(b))


def read_only(folder: Path) -> None:
    for f in folder.rglob("*"):
        if f.is_file():
            os.chmod(f, stat.S_IREAD)


def protect(folder: Path) -> None:
    """Read-only files and, on Windows, a deny-delete entry for Everyone on everything under folder: Git Bash rm -r and
    git worktree remove clear the read-only bit and delete anyway, the deny entry stops them too (#2858)."""
    read_only(folder)
    if os.name == "nt":
        subprocess.run(["icacls", str(folder), "/deny", "*S-1-1-0:(OI)(CI)(IO)(DE)", "/deny", "*S-1-1-0:(OI)(CI)(DC)"],
                       check=True, capture_output=True)


def rmtree_staging(folder: Path) -> None:
    """Delete an unfinished run's out.new, which protect() may have reached: lift its deny entries and clear the
    read-only bit. Only ever called on staging, never on a finished shared extract."""
    if os.name == "nt":
        subprocess.run(["icacls", str(folder), "/remove:d", "*S-1-1-0", "/t"], check=True, capture_output=True)

    def again(func, path, _exc) -> None:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    shutil.rmtree(folder, **({"onexc": again} if sys.version_info >= (3, 12) else {"onerror": again}))


def extract_atomic(install: Path, out: Path, baseline: Path, shared: bool = False) -> int:
    """The toolkit's extract into out.new, then moved to out, under the cache's lock (#440): the toolkit's extract()
    empties its folder first, so a run stopped there would leave every reader an empty extract (#2858).
    shared (the cache's <stamp> folder): write-once and read-only. out.new is published only where out is absent or
    empty; a finished one is never moved or replaced, only protected again, and a folder holding anything else is
    refused. Otherwise (an --out folder its checkout owns) a finished out of another baseline is swapped out via
    out.old, so out is missing for the moment between the two renames.
    shortcut: the swap lives here, not in the toolkit's extract(); move it upstream when another project needs it."""
    stamp = extract.stamp(baseline.read_bytes())
    new, old = out.with_name(out.name + ".new"), out.with_name(out.name + ".old")
    with cache.lock((cache.root() or out.parent) / "extract.lock"):
        if cache.is_link(out):
            print(f"{out} is a junction: remove only the link (cmd /c rmdir, never rm -r), then run again (#2858)",
                  file=sys.stderr)
            return 1
        if old.is_dir() and not shared:  # an --out run stopped mid-swap: old is its last complete extract
            shutil.rmtree(old) if out.exists() else old.rename(out)
        done = out / "baseline.json"
        if done.is_file() and done.read_bytes() == stamp:
            if shared:
                protect(out)  # also an extract an older run left writable
            print(f"{out} is current, skipping extract")
            return 0
        if out.is_dir() and any(out.iterdir()) and (shared or not done.is_file()):
            print(f"{out} holds files but not this baseline's extract, and is never replaced: move it away by hand",
                  file=sys.stderr)
            return 1
        if new.exists():
            rmtree_staging(new)  # an unfinished run's
        rc = extract.extract(install, new, baseline)
        if rc:
            return rc
        if shared:
            if out.exists():
                out.rmdir()  # empty (checked above): a shared extract is published, never swapped
            protect(new)  # before the rename: out never exists unprotected, and a failure here leaves it absent
        elif out.exists():
            out.rename(old)
        new.rename(out)
        if old.exists() and not shared:
            shutil.rmtree(old, ignore_errors=True)  # an --out folder's previous extract, never a shared one
        print(f"{out} published")
        return 0


if __name__ == "__main__":
    sys.exit(main())
