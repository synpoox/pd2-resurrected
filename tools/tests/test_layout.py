"""Layout ratchet (#2863, plan W3): repository rules that fail only on new drift.

layout_baseline.json beside this file records today's violations. A new one fails; a fixed one fails until it is
dropped from the baseline. After a fix, rewrite it with `py -3 tools/tests/test_layout.py --write` and review the diff.
Rules: docs/research/architecture/assessment-2026-12/plan.md section 2 (3, 4, 7, 10, 11, 13).
Rule 6 (no source in a plugin target root) is not checked until W2 globs the target folders.
"""
import json
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).with_name("layout_baseline.json")
MD_MAX_BYTES = 60_000  # Git blob bytes: one read stays under roughly 15k tokens
MD_MAX_LINE = 2_000
# shortcut: the gate-pattern table is still a section of docs/deviations.md (baselined); add its own path here when W5 splits it out.
SIZE_EXEMPT = {"CHANGELOG.md"}
ROOT_FOLDERS = ("tools", "plugin", "docs", "merge", "tests", "companions", "release", "art", ".github")
FOREIGN = re.compile(r"toolkit|d2rAI|MXL|mxl2012|d2r-tools|launcher|harness|upstream", re.I)
PATH = re.compile(r"(?<![\w/.<>-])((?:" + "|".join(re.escape(f) for f in ROOT_FOLDERS) + r")/[\w./-]*\w)")
PLACEHOLDER = re.compile(r"[A-Z][A-Z_]*")  # tools/NAME, tests/curse/AI: words, not paths
SKIP_SOURCES = ("files/", "docs/research/", "docs/release-notes/", "release/notes/", "tools/tests/", "plugin/tests/")
TEXT = (".md", ".py", ".ps1", ".yml", ".toml", ".cpp", ".h")
DLLS = re.compile(r"core-rules|core-events|core-ui|placements|settings-host")


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [f for f in out.decode("utf-8").split("\0") if f]


def read(f):
    # core.autocrlf checkouts add CR; dropping it gives the blob bytes for every text file outside the -text paths
    return (ROOT / f).read_bytes().replace(b"\r\n", b"\n")


def oversized_markdown(files, read):
    """Rule 3: no tracked Markdown file above 60 KB or line above 2,000 bytes."""
    out = []
    for f in files:
        if f.endswith(".md") and not f.startswith("files/") and f not in SIZE_EXEMPT:
            raw = read(f)
            if len(raw) > MD_MAX_BYTES or max(map(len, raw.split(b"\n"))) > MD_MAX_LINE:
                out.append(f)
    return out


def dangling_paths(files, read):
    """Rule 4: a repo path named in tracked text exists, or its line names the repo it belongs to."""
    fileset = set(files)
    prefixes = {f[:i] for f in files for i, c in enumerate(f) if c == "/"}
    out = set()
    for f in files:
        if f.startswith(SKIP_SOURCES) or f in ("CHANGELOG.md", "plugin/CMakeLists.txt") or not f.endswith(TEXT):
            continue
        for line in read(f).decode("utf-8", "replace").split("\n"):
            if FOREIGN.search(line):
                continue
            for m in PATH.finditer(line):
                p = m.group(1).rstrip(".")
                # tools/pd2_table.pd2_extract names a function in tools/pd2_table.py
                if p in fileset or p in prefixes or re.sub(r"\.\w+$", ".py", p) in fileset or any(c in p for c in "<*{"):
                    continue
                if any(PLACEHOLDER.fullmatch(part) for part in p.split("/")):
                    continue
                if f.startswith("plugin/") and ("plugin/" + p in fileset or "plugin/" + p in prefixes):
                    continue  # plugin sources name plugin/tests/... as tests/...
                if p.startswith(("plugin/build", "tests/game/fixtures")) or any(x.startswith(p) for x in fileset):
                    continue
                out.add(f"{f}: {p}")
    return sorted(out)


def unindexed_docs(files, read):
    """Rule 13: docs/README.md links every doc outside adr/, research/ and release-notes/."""
    index = read("docs/README.md").decode("utf-8", "replace")
    return sorted(f for f in files if f.startswith("docs/") and f.endswith(".md") and f != "docs/README.md"
                  and not f.startswith(("docs/research/", "docs/release-notes/", "docs/adr/"))
                  and f[len("docs/"):] not in index)


def common_without_owner(files, read):
    """Rule 7 (D5): a plugin/common file's first comment line names the DLL or DLLs that use it."""
    out = []
    for f in files:
        if f.startswith("plugin/common/") and f.endswith((".h", ".cpp", ".sql")):
            first = next((s for s in read(f).decode("utf-8", "replace").split("\n")
                          if s.lstrip().startswith(("//", "/*", "--"))), "")
            if not DLLS.search(first):
                out.append(f)
    return out


RULES = {r.__name__: r for r in (oversized_markdown, dangling_paths, unindexed_docs, common_without_owner)}


def compare(found, known):
    """Returns ({rule: new violations}, {rule: baseline entries no longer found})."""
    new = {k: sorted(set(v) - set(known.get(k, []))) for k, v in found.items()}
    fixed = {k: sorted(set(known.get(k, [])) - set(v)) for k, v in found.items()}
    return {k: v for k, v in new.items() if v}, {k: v for k, v in fixed.items() if v}


def scan():
    files = tracked()
    return {name: rule(files, read) for name, rule in RULES.items()}


class LayoutRatchet(unittest.TestCase):
    def test_tree_matches_baseline(self):
        new, fixed = compare(scan(), json.loads(BASELINE.read_text(encoding="utf-8")))
        self.assertEqual(new, {}, "new layout violations: fix them (rules in this file's docstring)")
        self.assertEqual(fixed, {}, "fixed entries: drop them with `py -3 tools/tests/test_layout.py --write`")

    def test_planted_violations_fail(self):
        fake = {
            "docs/README.md": b"[ok](ok.md)\n",
            "docs/ok.md": b"see tools/pd2_table.py\n",
            "docs/big.md": b"x" * (MD_MAX_BYTES + 1),
            "docs/wide.md": b"y" * (MD_MAX_LINE + 1) + b"\n",
            "tools/pd2_table.py": b"# names tools/gone.py and tools/NAME\n",
            "plugin/common/owned.h": b"#pragma once\n// core-ui: panel math\n",
            "plugin/common/orphan.h": b"#pragma once\n// panel math\n",
            "plugin/core-ui/x.cpp": b"// tests/x_check.cpp\n",
            "plugin/tests/x_check.cpp": b"",
        }
        found = {name: rule(list(fake), fake.__getitem__) for name, rule in RULES.items()}
        new, fixed = compare(found, {"unindexed_docs": ["docs/old.md"]})
        self.assertEqual(new, {
            "oversized_markdown": ["docs/big.md", "docs/wide.md"],
            "dangling_paths": ["tools/pd2_table.py: tools/gone.py"],
            "unindexed_docs": ["docs/big.md", "docs/wide.md"],
            "common_without_owner": ["plugin/common/orphan.h"],
        })
        self.assertEqual(fixed, {"unindexed_docs": ["docs/old.md"]})

    def test_tools_index(self):
        """Rules 10 and 11: tools/README.md lists every script; each .py is named by a test or says why not."""
        files = tracked()
        index = read("tools/README.md").decode("utf-8")
        tests = "\n".join(read(f).decode("utf-8", "replace") for f in files
                          if f.startswith("tools/tests/") and f.endswith(".py") and f != "tools/tests/test_layout.py")
        lines = {m.group(1): m.group(0) for m in re.finditer(r"^- `([\w.]+)`.*$", index, re.M)}
        scripts = [f[len("tools/"):] for f in files if re.fullmatch(r"tools/[^/]+\.(py|ps1)", f)]
        self.assertEqual(sorted(set(scripts) - set(lines)), [], "add each script to tools/README.md under its family")
        self.assertEqual(sorted(set(lines) - set(scripts)), [], "tools/README.md lists a script that is gone")
        untested = [s for s in scripts if s.endswith(".py") and not re.search(rf"\b{re.escape(s[:-3])}\b", tests)
                    and "No test:" not in lines[s]]
        self.assertEqual(untested, [], "name the script in a test, or give a one-line 'No test:' reason in tools/README.md")


if __name__ == "__main__":
    if "--write" in sys.argv:
        BASELINE.write_text(json.dumps(scan(), indent=1) + "\n", encoding="utf-8")
        sys.exit(0)
    unittest.main()
