"""Prototype layout check for pd2-resurrected (NOT integrated; proposed home: tools/tests/test_layout.py).

A ratchet: it compares today's violations with a recorded baseline, so it can land green and only fails on NEW drift.

    py -3 check_layout.py                 # report against the baseline beside this file
    py -3 check_layout.py --write         # record today's violations as the baseline

Run from the repository root. Reads tracked files only (git ls-files); writes nothing but its own baseline.
"""
import json
import pathlib
import re
import subprocess
import sys

BASELINE = pathlib.Path(__file__).with_name("check_layout.baseline.json")
MD_MAX_BYTES = 60_000        # one read of a tracked Markdown file stays under roughly 15k tokens
MD_MAX_LINE = 2_000          # a table row a reviewer can still read in a diff
SIZE_EXEMPT = {"CHANGELOG.md"}  # generated from changelog.d at release
ROOT_FOLDERS = ("tools", "plugin", "docs", "merge", "tests", "companions", "release", "art", ".github")
FOREIGN = re.compile(r"toolkit|d2rAI|MXL|mxl2012|d2r-tools|launcher|harness|upstream", re.I)
PATH = re.compile(r"(?<![\w/.<>-])((?:" + "|".join(re.escape(f) for f in ROOT_FOLDERS) + r")/[\w./-]*\w)")
TARGET_ROOTS = ("plugin/core-rules", "plugin/core-events", "plugin/core-ui")

files = [f for f in subprocess.run(["git", "ls-files"], capture_output=True, text=True, check=True).stdout.split("\n") if f]
fileset = set(files)
prefixes = {f[:i] for f in files for i, c in enumerate(f) if c == "/"}


def read(f):
    return pathlib.Path(f).read_text(encoding="utf-8", errors="replace")


def oversized_markdown():
    """R1: no tracked Markdown file or line beyond the read budget (the shared ledgers every lane edits)."""
    out = []
    for f in files:
        if f.endswith(".md") and not f.startswith("files/") and f not in SIZE_EXEMPT:
            raw = pathlib.Path(f).read_bytes()
            if len(raw) > MD_MAX_BYTES:
                out.append(f"{f}: {len(raw)} bytes > {MD_MAX_BYTES}")
            elif max((len(line) for line in raw.split(b"\n")), default=0) > MD_MAX_LINE:
                out.append(f"{f}: a line longer than {MD_MAX_LINE} bytes")
    return out


def dangling_paths():
    """R2: a repo path named in tracked text exists, or its line says which other repo it belongs to."""
    out = set()
    for f in files:
        if f.startswith(("files/", "docs/research/", "docs/release-notes/", "release/notes/", "tools/tests/", "plugin/tests/")):
            continue  # shipped data, dated notes, and tests full of made-up fixture paths
        if f in ("CHANGELOG.md", "pd2-import.txt", "plugin/CMakeLists.txt") or not f.endswith((".md", ".py", ".ps1", ".yml", ".toml", ".cpp", ".h")):
            continue
        for line in read(f).split("\n"):
            if FOREIGN.search(line):
                continue
            for m in PATH.finditer(line):
                p = m.group(1).rstrip(".")
                if p in fileset or p in prefixes or any(c in p for c in "<*{"):
                    continue
                if any(x.startswith(p) for x in fileset) or p.startswith(("plugin/build", "tests/game/fixtures")):
                    continue
                out.add(f"{f}: {p}")
    return sorted(out)


def unindexed_docs():
    """R3: every doc outside research and release notes is linked from docs/README.md."""
    index = read("docs/README.md")
    return sorted(f for f in files if f.startswith("docs/") and f.endswith(".md") and f != "docs/README.md"
                  and not f.startswith(("docs/research/", "docs/release-notes/", "docs/adr/")) and f[len("docs/"):] not in index)


def target_root_sources():
    """R4: a plugin target's root folder takes no new source; new code goes in a feature folder."""
    return sorted(f for f in files if f.endswith((".cpp", ".h")) and f.rsplit("/", 1)[0] in TARGET_ROOTS)


def single_target_common():
    """R5: plugin/common holds headers two targets share; a one-target header lives beside its feature."""
    src = {f: read(f) for f in files if f.startswith("plugin/") and f.endswith((".cpp", ".h"))}
    out = []
    for h in sorted(f for f in src if f.startswith("plugin/common/")):
        name = h.rsplit("/", 1)[1]
        users = {f.split("/")[1] for f, s in src.items() if f != h and re.search(r'#include\s+"(?:[\w./-]*/)?' + re.escape(name) + '"', s)}
        if len(users - {"tests", "common"}) < 2:
            out.append(h)
    return out


RULES = {"oversized_markdown": oversized_markdown, "dangling_paths": dangling_paths, "unindexed_docs": unindexed_docs,
         "target_root_sources": target_root_sources, "single_target_common": single_target_common}

found = {name: rule() for name, rule in RULES.items()}
if "--write" in sys.argv:
    BASELINE.write_text(json.dumps(found, indent=1) + "\n", encoding="utf-8")
    print("baseline written:", {k: len(v) for k, v in found.items()})
    sys.exit(0)
known = json.loads(BASELINE.read_text(encoding="utf-8")) if BASELINE.exists() else {}
failed = False
for name, now in found.items():
    old = set(known.get(name, []))
    # size entries carry a byte count that changes: compare by path
    key = (lambda s: s.split(":")[0]) if name == "oversized_markdown" else (lambda s: s)
    new = [v for v in now if key(v) not in {key(o) for o in old}]
    fixed = [o for o in old if key(o) not in {key(v) for v in now}]
    print(f"{name}: {len(now)} known, {len(new)} new, {len(fixed)} fixed (drop from the baseline)")
    for v in new:
        failed = True
        print("  NEW", v)
sys.exit(1 if failed else 0)
