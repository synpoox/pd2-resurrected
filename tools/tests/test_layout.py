"""Layout ratchet (#2863, plan W3): repository rules that fail only on new drift.

layout_baseline.json beside this file records today's violations. A new one fails; a fixed one fails until it is
dropped from the baseline. `py -3 tools/tests/test_layout.py --prune` drops fixed entries only; a new entry is added
to the JSON by hand, so the diff shows it on its own.
Rules: docs/research/architecture/assessment-2026-12/plan.md section 2 (3, 4, 6, 7, 10, 11, 13).
"""
import collections
import hashlib
import json
import posixpath
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASELINE = Path(__file__).with_name("layout_baseline.json")
MD_MAX_BYTES = 60_000  # Git blob bytes: one read stays under roughly 15k tokens
MD_MAX_LINE = 2_000
SIZE_EXEMPT = {"CHANGELOG.md"}
# shortcut: the gate-pattern table (D4) is a section of this one file; W5 gives it its own path, which joins SIZE_EXEMPT.
GATE_FILE = "docs/deviations.md"
GATE_SECTION = re.compile(rb"^## Gate patterns\n.*?(?=^## |\Z)", re.M | re.S)
ROOT_FOLDERS = ("tools", "plugin", "docs", "merge", "tests", "companions", "release", "art", ".github", "files")
# A path in another repo is tied to it: the repo just before it ("toolkit `x`", "the toolkit's own finder (x"), the next
# item of a list that starts so ("d2r-tools: `x` and `y`"), or a repo#issue after it before the next path ("x (harness#4)").
REPOS = r"d2rAI-toolkit|\btoolkit|\bMXL2012-D2R|\bMXL\w*|d2r-tools|d2r-test-harness"
FOREIGN_BEFORE = re.compile(rf"(?:{REPOS})(?:'s)?(?:\s+own(?:\s+finder)?)?:?[\s\[`(\"=]*$", re.I)
FOREIGN_AFTER = re.compile(rf"[`'\"]?\s*\(?(?:{REPOS})#\d+", re.I)  # matched right after the path token only
LIST_GLUE = re.compile(r"[\s`\"',/]*(?:and|or)?[\s`\"',]*")
PATH = re.compile(r"(?<![\w/.<>-])((?:" + "|".join(re.escape(f) for f in ROOT_FOLDERS) + r")/[\w./<>{}*-]*[\w>}*])")
PLACEHOLDER = re.compile(r"[A-Z][A-Z_]*")  # tools/NAME, tests/curse/AI: words, not paths
ALLOWED_MISSING = ("plugin/build", "tests/game/fixtures")  # build output and fixtures made at test time
SKIP_SOURCES = ("files/", "docs/research/", "docs/release-notes/", "release/notes/", "tools/tests/", "plugin/tests/")
TEXT = (".md", ".py", ".ps1", ".yml", ".toml", ".cpp", ".h")
DLL = r"(?:aa-)?(?:core-rules|core-events|core-ui|settings-host)(?:\.dll)?"
OWNER = re.compile(rf"\s*(?://|/\*|--)\s*{DLL}(?:\s*(?:,|and)\s*{DLL})*\s*:")  # "// core-ui: ..." or "// core-rules, core-ui: ..."
SCRIPT = r"[^/`\s]+\.(?:py|ps1)"
# The target roots plugin/CMakeLists.txt globs (#2866); settings-host keeps its hand list, so rule 6 skips it.
TARGET_ROOTS = ("plugin/core-rules", "plugin/core-events", "plugin/core-ui")


def tracked():
    out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, capture_output=True, check=True).stdout
    return [f for f in out.decode("utf-8").split("\0") if f]


def read(f):
    # core.autocrlf checkouts add CR; dropping it gives the blob bytes for every text file outside the -text paths
    return (ROOT / f).read_bytes().replace(b"\r\n", b"\n")


def _markdown(files, read):
    for f in files:
        if f.endswith(".md") and not f.startswith("files/") and f not in SIZE_EXEMPT:
            raw = read(f)
            yield f, GATE_SECTION.sub(b"", raw) if f == GATE_FILE else raw


def oversized_markdown(files, read):
    """Rule 3: no tracked Markdown file above 60 KB (the gate-pattern section not counted)."""
    return [f for f, raw in _markdown(files, read) if len(raw) > MD_MAX_BYTES]


def long_markdown_lines(files, read):
    """Rule 3: no tracked Markdown line above 2,000 bytes (the gate-pattern section not counted).

    One entry per long line, keyed by its content hash, so inserting other lines does not move it."""
    out = []
    for f, raw in _markdown(files, read):
        seen = collections.Counter()
        for line in raw.split(b"\n"):
            if len(line) > MD_MAX_LINE:
                key = f"{f}: {hashlib.sha1(line).hexdigest()[:12]}"
                seen[key] += 1
                out.append(key if seen[key] == 1 else f"{key} #{seen[key]}")  # an exact copy is a new entry
    return sorted(out)


def _module_member(p, fileset, read):
    """tools/pd2_table.pd2_extract: a function, class or name defined in tools/pd2_table.py."""
    m = re.fullmatch(r"(.+)\.(\w+)", p)
    return bool(m) and m[1] + ".py" in fileset and re.search(
        rf"^(?:def|class)\s+{m[2]}\b|^{m[2]}\s*=", read(m[1] + ".py").decode("utf-8", "replace"), re.M) is not None


def dangling_paths(files, read):
    """Rule 4: a repo path named in tracked text exists, or the repo it belongs to is named just before it."""
    fileset = set(files)
    prefixes = {f[:i] for f in files for i, c in enumerate(f) if c == "/"}
    out = set()
    for f in files:
        if f.startswith(SKIP_SOURCES) or f in ("CHANGELOG.md", "plugin/CMakeLists.txt") or not f.endswith(TEXT):
            continue
        for line in read(f).decode("utf-8", "replace").split("\n"):
            matches = list(PATH.finditer(line))
            prev_end, prev_foreign = 0, False
            for i, m in enumerate(matches):
                after = line[m.end():matches[i + 1].start() if i + 1 < len(matches) else len(line)]
                foreign = bool(FOREIGN_BEFORE.search(line[:m.start()]) or FOREIGN_AFTER.match(after)
                               or (prev_foreign and LIST_GLUE.fullmatch(line[prev_end:m.start()])))
                prev_end, prev_foreign = m.end(), foreign
                p = m.group(1).rstrip(".")
                if p in fileset or p in prefixes or any(c in p for c in "<>*{}") or p.startswith(ALLOWED_MISSING):
                    continue
                if any(PLACEHOLDER.fullmatch(part) for part in p.split("/")):
                    continue
                if f.startswith("plugin/") and ("plugin/" + p in fileset or "plugin/" + p in prefixes):
                    continue  # plugin sources name plugin/tests/... as tests/...
                if p.endswith("_") and any(x.startswith(p) for x in fileset):
                    continue  # a family prefix: tools/pd2_25d_
                if foreign or _module_member(p, fileset, read):
                    continue
                out.add(f"{f}: {p}")
    return sorted(out)


PUNCT = set("!\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~")


def _skip_ws(s, i):
    """Spaces and tabs with at most one line ending (CommonMark 6.3); None at a blank line."""
    while i < len(s) and s[i] in " \t":
        i += 1
    if i < len(s) and s[i] == "\n":
        i += 1
        while i < len(s) and s[i] in " \t":
            i += 1
        if i < len(s) and s[i] == "\n":
            return None
    return i


def _inline_link(s, i):
    """The destination of an inline link whose "(" ends at s[i - 1], or None when it is not one (CommonMark 0.31 6.3)."""
    i = _skip_ws(s, i)
    if i is None:
        return None
    out = []
    if s.startswith("<", i):  # <dest>: no line ending, no unescaped < or >
        i += 1
        while i < len(s) and s[i] != ">":
            if s[i] in "<\n":
                return None
            if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in PUNCT:
                i += 1
            out.append(s[i])
            i += 1
        if i >= len(s):
            return None
        i += 1
    else:  # bare dest: no space or control character, parentheses balanced to any depth
        depth = 0
        while i < len(s) and not (s[i].isspace() or ord(s[i]) < 0x20 or s[i] == "\x7f"):
            if s[i] == "\\" and i + 1 < len(s) and s[i + 1] in PUNCT:
                i += 1
            elif s[i] == "(":
                depth += 1
            elif s[i] == ")":
                if depth == 0:
                    break
                depth -= 1
            out.append(s[i])
            i += 1
        if depth:
            return None
    j = _skip_ws(s, i)
    if j is not None and j > i and j < len(s) and s[j] in "\"'(":  # a title needs whitespace before it
        close = ")" if s[j] == "(" else s[j]
        j += 1
        while j < len(s) and s[j] != close:
            if s[j] == "\\":
                j += 1
            elif s[j] == "(" and close == ")":
                return None
            elif s[j] == "\n" and _skip_ws(s, j) is None:
                return None  # no blank line in a title
            j += 1
        if j >= len(s):
            return None
        i = j + 1
    i = _skip_ws(s, i)
    return "".join(out) if i is not None and i < len(s) and s[i] == ")" else None


def markdown_links(s):
    """Destinations of the inline links [text](dest) in s, not images; link text holds no bracket or line ending."""
    found = []
    for m in re.finditer(r"(?<![!\\])\[(?:\\.|[^\[\]\\\n])*\]\(", s):
        dest = _inline_link(s, m.end())
        if dest is not None:
            found.append(dest)
    return found


def unindexed_docs(files, read):
    """Rule 13: docs/README.md links every doc outside adr/, research/ and release-notes/ (a Markdown link to the file)."""
    index = read("docs/README.md").decode("utf-8", "replace")
    index = re.sub(r"`[^`\n]*`", "", re.sub(r"^```.*?^```", "", index, flags=re.M | re.S))  # code renders no link
    linked = {posixpath.normpath(posixpath.join("docs", d.split("#")[0])) for d in markdown_links(index)}
    return sorted(f for f in files if f.startswith("docs/") and f.endswith(".md") and f != "docs/README.md"
                  and not f.startswith(("docs/research/", "docs/release-notes/", "docs/adr/")) and f not in linked)


def common_without_owner(files, read):
    """Rule 7 (D5): every plugin/common file's first comment line starts with the DLL or DLLs that use it."""
    out = []
    for f in files:
        if f.startswith("plugin/common/"):
            first = next((s for s in read(f).decode("utf-8", "replace").split("\n")
                          if s.lstrip().startswith(("//", "/*", "--"))), "")
            if not OWNER.match(first):
                out.append(f)
    return out


def target_root_sources(files, read):
    """Rule 6: a globbed plugin target root takes no new source; new code goes in plugin/<target>/<feature>/."""
    return sorted(f for f in files if f.endswith((".cpp", ".h")) and posixpath.dirname(f) in TARGET_ROOTS)


RULES = {r.__name__: r for r in (oversized_markdown, long_markdown_lines, dangling_paths, unindexed_docs,
                                 common_without_owner, target_root_sources)}


def compare(found, known):
    """Returns ({rule: new violations}, {rule: baseline entries no longer found})."""
    new = {k: sorted(set(v) - set(known.get(k, []))) for k, v in found.items()}
    fixed = {k: sorted(set(known.get(k, [])) - set(v)) for k, v in found.items()}
    return {k: v for k, v in new.items() if v}, {k: v for k, v in fixed.items() if v}


def scan():
    files = tracked()
    return {name: rule(files, read) for name, rule in RULES.items()}


def index_problems(scripts, index, tests):
    """Rules 10 and 11 over tools/README.md: (unlisted, listed but gone, .py with no test and no reason)."""
    lines = {m.group(1): m.group(0) for m in re.finditer(rf"^- `({SCRIPT})`.*$", index, re.M)}
    untested = [s for s in scripts if s.endswith(".py") and not re.search(rf"\b{re.escape(s[:-3])}\b", tests)
                and not re.search(r"No test:\s*\w", lines.get(s, ""))]
    return sorted(set(scripts) - set(lines)), sorted(set(lines) - set(scripts)), untested


class LayoutRatchet(unittest.TestCase):
    def test_tree_matches_baseline(self):
        new, fixed = compare(scan(), json.loads(BASELINE.read_text(encoding="utf-8")))
        self.assertEqual(new, {}, "new layout violations: fix them (rules in this file's docstring)")
        self.assertEqual(fixed, {}, "fixed entries: drop them with `py -3 tools/tests/test_layout.py --prune`")

    def test_planted_violations_fail(self):
        long = {k: k.encode() * (MD_MAX_LINE // len(k) + 1) for k in ("gate", "after", "other", "kept", "added", "gone")}
        h = lambda f, k: f"{f}: {hashlib.sha1(long[k]).hexdigest()[:12]}"  # noqa: E731
        fake = {
            "docs/README.md": b"[ok](ok.md) [agents](agents/) [dev](deviations.md) [wide](wide.md) prose.md agents/ci.md\n"
                              b"`[CI](code.md)` ![img](image.md)\n```\n[F](fenced.md)\n```\n[open](unclosed.md\n"
                              b"[a](borrow.md [b](agents/y.md) and [c](stray.md some text) end) [t](titled.md \"T\")\n"
                              b"[a](<split.md\n\ny>)\n[p](a_(b).md#c(d)) [s](<x y.md>)\n",
            "docs/ok.md": b"see tools/pd2_table.py and toolkit `tools/elsewhere.py`, then tools/gone2.py\n"
                          b"The toolkit validates `files/data/missing2.txt` in this repo.\n"
                          b"Documented in d2r-tools: `docs/a/x.md` and `docs/a/y.md`.\n"
                          b"- `tools/pad.py` (d2r-test-harness#4) presses buttons.\n"
                          b"- tools/gone3.py is ours; see d2r-test-harness#4 for pads.\n",
            "docs/prose.md": b"", "docs/agents/ci.md": b"", "docs/code.md": b"", "docs/image.md": b"", "docs/fenced.md": b"",
            "docs/unclosed.md": b"", "docs/borrow.md": b"", "docs/stray.md": b"", "docs/agents/y.md": b"", "docs/titled.md": b"",
            "docs/split.md": b"", "docs/a_(b).md": b"", "docs/x y.md": b"",
            "docs/big.md": b"short line\n" * (MD_MAX_BYTES // 11 + 1),
            "docs/wide.md": b"y" * (MD_MAX_LINE + 1) + b"\n" + long["kept"] + b"\n" + long["added"] + b"\n" + long["kept"] + b"\n",
            "docs/deviations.md": b"## Gate patterns\n" + long["gate"] + b"\n## Next\n" + long["after"] + b"\n",
            "docs/gate.md": b"## Gate patterns\n" + long["other"] + b"\n",
            "tools/pd2_table.py": b"def pd2_extract():\n    pass\n# tools/gone.py tools/NAME tools/pd2_25d_ tools/pd2_tabl\n"
                                  b"# tools/pd2_table.ps1 tools/pd2_table.pd2_extract tools/pd2_table.nothing\n"
                                  b"# the launcher reads files/data/missing.txt\n",
            "tools/pd2_25d_stage.py": b"",
            "plugin/common/owned.h": b"#pragma once\n// core-ui, core-rules: panel math\n",
            "plugin/common/orphan.h": b"#pragma once\n// panel math\n",
            "plugin/common/negated.h": b"// not used by core-ui\n",
            "plugin/common/shared.inc": b"// table\n",
            "plugin/core-ui/x.cpp": b"// tests/x_check.cpp\n",
            "plugin/tests/x_check.cpp": b"",
            "plugin/core-ui/feature/y.cpp": b"", "plugin/settings-host/plugin.cpp": b"", "plugin/core-rules/z.h": b"",
        }
        found = {name: rule(list(fake), fake.__getitem__) for name, rule in RULES.items()}
        known = {"unindexed_docs": ["docs/old.md"], "oversized_markdown": ["docs/wide.md"],
                 "long_markdown_lines": [h("docs/wide.md", "kept"), h("docs/wide.md", "gone")]}
        new, fixed = compare(found, known)
        self.assertEqual(new, {
            "oversized_markdown": ["docs/big.md"],
            # a second long line in a baselined file, the line after the gate section, another file's "Gate patterns"
            "long_markdown_lines": sorted([h("docs/deviations.md", "after"), h("docs/gate.md", "other"),
                                           h("docs/wide.md", "added"), h("docs/wide.md", "kept") + " #2",
f"docs/wide.md: {hashlib.sha1(b'y' * (MD_MAX_LINE + 1)).hexdigest()[:12]}"]),
            "dangling_paths": ["docs/ok.md: files/data/missing2.txt", "docs/ok.md: tools/gone2.py", "docs/ok.md: tools/gone3.py",
                               "tools/pd2_table.py: files/data/missing.txt", "tools/pd2_table.py: tools/gone.py",
                               "tools/pd2_table.py: tools/pd2_tabl", "tools/pd2_table.py: tools/pd2_table.nothing",
                               "tools/pd2_table.py: tools/pd2_table.ps1"],
            "unindexed_docs": ["docs/agents/ci.md", "docs/big.md", "docs/borrow.md", "docs/code.md", "docs/fenced.md", "docs/gate.md",
                               "docs/image.md", "docs/prose.md", "docs/split.md", "docs/stray.md", "docs/unclosed.md"],
            "common_without_owner": ["plugin/common/negated.h", "plugin/common/orphan.h", "plugin/common/shared.inc"],
            "target_root_sources": ["plugin/core-rules/z.h", "plugin/core-ui/x.cpp"],
        })
        self.assertEqual(fixed, {"unindexed_docs": ["docs/old.md"], "oversized_markdown": ["docs/wide.md"],
                                 "long_markdown_lines": [h("docs/wide.md", "gone")]})

    def test_planted_markdown_links(self):
        cases = {  # CommonMark 0.31 section 6.3 link examples, plus the review's two
            "[CI]( agents/ci.md )": ["agents/ci.md"],
            "[CI](agents/ci.md )": ["agents/ci.md"],
            "[CI](agents/ci(v2(old)).md)": ["agents/ci(v2(old)).md"],
            "[CI](agents/ci.md#item(v2(old)))": ["agents/ci.md#item(v2(old))"],
            "[l](<x y.md>)": ["x y.md"],
            "[l](esc\\(.md)": ["esc(.md"],
            "[l](t.md \"T\") [m](u.md 'U') [n](v.md (V))": ["t.md", "u.md", "v.md"],
            "[l](\nnl.md\n)": ["nl.md"],
            "[l]() [m](<>)": ["", ""],
            "[l](\n\nblank.md)": [],
            "[l](<a\nb.md>)": [],
            "[l](<a.md\n\ny>)": [],
            "[l](<a.md": [],
            "[l](foo(and(bar))": [],
            "[l](a b.md)": [],
            "[l](a.md text) end)": [],
            "[l](t.md \"T\n\nU\")": [],
            "![i](img.md) \\[l](esc.md)": [],
            "[l](a.md [m](b.md)": ["b.md"],
        }
        for text, want in cases.items():
            with self.subTest(text=text):
                self.assertEqual(markdown_links(text), want)

    def test_planted_index_problems(self):
        index = "- `a-b.py`: ok\n- `gone.py`: x\n- `c.py`: x. No test:\n- `d.py`: x. No test: run once.\n"
        self.assertEqual(index_problems(["a-b.py", "c.py", "d.py", "e.ps1"], index, "a-b"),
                         (["e.ps1"], ["gone.py"], ["c.py"]))

    def test_tools_index(self):
        """Rules 10 and 11: tools/README.md lists every script; each .py is named by a test or says why not."""
        files = tracked()
        tests = "\n".join(read(f).decode("utf-8", "replace") for f in files
                          if f.startswith("tools/tests/") and f.endswith(".py") and f != "tools/tests/test_layout.py")
        scripts = [f[len("tools/"):] for f in files if re.fullmatch(rf"tools/{SCRIPT}", f)]
        unlisted, gone, untested = index_problems(scripts, read("tools/README.md").decode("utf-8"), tests)
        self.assertEqual(unlisted, [], "add each script to tools/README.md under its family")
        self.assertEqual(gone, [], "tools/README.md lists a script that is gone")
        self.assertEqual(untested, [], "name the script in a test, or give a one-line 'No test: <reason>' in tools/README.md")


if __name__ == "__main__":
    if "--prune" in sys.argv:
        found, known = scan(), json.loads(BASELINE.read_text(encoding="utf-8"))
        kept = {k: [v for v in vs if v in set(found.get(k, []))] for k, vs in known.items()}
        BASELINE.write_text(json.dumps(kept, indent=1) + "\n", encoding="utf-8")
        sys.exit(0)
    unittest.main()
