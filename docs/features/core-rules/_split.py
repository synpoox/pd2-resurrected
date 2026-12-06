"""Split the core-rules and PD2 patch-table ledgers into section files (#2867, plan W4).

    py -3 docs/features/core-rules/_split.py [--ref origin/next]   # split, from the ledgers as they are on REF
    py -3 docs/features/core-rules/_split.py --check [--ref REF]   # prove nothing was lost against REF

Run from the repository root. The source is read from git (REF, default origin/next), so a rerun on merge day picks up
every row added to the old files meanwhile. Each H2 section becomes one file; a section over 60 KB splits again:
core-rules "Skill functions" by class (skills.txt charclass of the skill the Rule cell starts with), other tables by
row order, the patch-table sections at H3 groups. The old paths become pointers to the new README.md index.
Relative links are rebased one folder down; #anchor links into either ledger go to the file holding that heading.
"""
import argparse
import csv
import posixpath
import re
import subprocess
import sys
from pathlib import Path

SPLIT_AT = 60_000  # tools/tests/test_layout.py MD_MAX_BYTES
PART_BYTES = 45_000  # packed parts leave room for new rows
LEDGERS = {  # old path -> (new folder, {H2 heading start: file stem})
    "docs/features/core-rules.md": ("docs/features/core-rules", {
        "Work items": "work-items", "Skill functions": "skill-functions", "Start functions": "start-functions",
        "Missile functions": "missile-functions", "Item events": "item-rules", "Hot-path log lines": "hot-path-log-lines",
        "Cube ops": "cube-ops", "Server rules": "server-rules"}),
    "docs/pd2/patch-table-audit.md": ("docs/pd2/patch-table", {
        "Summary": "summary", "Missing features": "missing-features", "Open questions": "open-questions",
        "Patch records by feature": "records-by-feature", "Records outside": "records-outside-range",
        "Installer table writes": "installer-table-writes"}),
}
CLASSES = {"ama": "Amazon", "sor": "Sorceress", "nec": "Necromancer", "pal": "Paladin", "bar": "Barbarian",
           "dru": "Druid", "ass": "Assassin"}
# Rows whose first word is a skill name but the rule is not that class's.
NOT_CLASS = ("Stun length", "Teleport blocked areas")
LINK = re.compile(r"(\]\()([^)\s]+)(\))")
SCAFFOLD = "<!-- split by docs/features/core-rules/_split.py (#2867) -->"


def git_show(ref, path):
    r = subprocess.run(["git", "show", f"{ref}:{path}"], capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        sys.exit(f"git show {ref}:{path}: {r.stderr.strip()}")
    return r.stdout.replace("\r\n", "\n")


def slug(heading):
    """GitHub's heading anchor."""
    h = heading.lstrip("#").strip().lower()
    return re.sub(r"[^\w\- ]", "", h).replace(" ", "-")


def is_row(line):
    return line.startswith("|")


def is_data_row(line, prev):
    return is_row(line) and not re.match(r"^\|[\s|:-]+\|$", line) and not (prev is not None and not is_row(prev))


def sections(text):
    lines = text.rstrip("\n").split("\n")
    starts = [i for i, l in enumerate(lines) if l.startswith("## ")]
    if not starts:
        return None, None
    return lines[:starts[0]], [lines[a:b] for a, b in zip(starts, starts[1:] + [len(lines)])]


def stem_of(heading, stems):
    for start, stem in stems.items():
        if heading[3:].startswith(start):
            return stem
    return "-".join(slug(heading).split("-")[:4])  # a new H2 nobody mapped yet


def size(lines):
    return sum(len(l.encode()) + 1 for l in lines)


def pack(blocks, limit):
    """Consecutive blocks into parts of at most limit bytes (a block bigger than limit gets its own part)."""
    parts = [[]]
    for b in blocks:
        if parts[-1] and size(sum(parts[-1], [])) + size(b) > limit:
            parts.append([])
        parts[-1].append(b)
    return [sum(p, []) for p in parts]


def table_split(sec):
    """(lines before the rows, the data rows, lines after); the section must hold one table."""
    rows = [i for i, l in enumerate(sec) if is_data_row(l, sec[i - 1] if i else None)]
    if not rows or rows != list(range(rows[0], rows[-1] + 1)):
        sys.exit(f"{sec[0]}: expected one table to split by row")
    return sec[:rows[0]], sec[rows[0]:rows[-1] + 1], sec[rows[-1] + 1:]


def class_of(row, names):
    rule = row.split("|")[1].strip().replace("`", "")
    if rule.startswith(NOT_CLASS):
        return "shared"
    low = rule.lower()
    for code, word in CLASSES.items():
        if low.startswith(word.lower()) or f"({word.lower()})" in low:
            return code
    for name, code in names:
        if re.match(re.escape(name) + r"\b", low):
            return code
    return "shared"


def skill_classes():
    with open("files/data/global/excel/skills.txt", encoding="utf-8", errors="replace", newline="") as f:
        found = {}
        for r in csv.DictReader(f, delimiter="\t"):
            if r["skill"].strip() and r["charclass"].strip() in CLASSES:
                found.setdefault(r["skill"].strip().lower(), r["charclass"].strip())
    return sorted(found.items(), key=lambda kv: -len(kv[0]))  # longest name first


def split_section(sec, stem, names):
    """[(file stem, title suffix, lines)] for one H2 section."""
    if size(sec) <= SPLIT_AT:
        return [(stem, "", sec)]
    if stem == "skill-functions":
        pre, rows, post = table_split(sec)
        order = list(CLASSES) + ["shared"]
        by = {c: [r for r in rows if class_of(r, names) == c] for c in order}
        out = [(f"{stem}-{CLASSES.get(c, 'shared').lower()}", f", {CLASSES.get(c, 'monsters and shared')}",
                pre + by[c] + (post if c == "shared" else [])) for c in order if by[c]]
        return out
    if any(l.startswith("### ") for l in sec):
        h3 = [i for i, l in enumerate(sec) if l.startswith("### ")]
        blocks = [sec[a:b] for a, b in zip([0] + h3, h3 + [len(sec)])]
        parts = pack(blocks[1:], PART_BYTES)
        parts[0] = blocks[0] + parts[0]
        parts = [parts[0]] + [[sec[0], ""] + p for p in parts[1:]]  # later parts repeat the H2 line
    else:
        pre, rows, post = table_split(sec)
        parts = [pre + p for p in pack([[r] for r in rows], PART_BYTES)]
        parts[-1] += post
    return [(f"{stem}-{n}", f", part {n} of {len(parts)}", p) for n, p in enumerate(parts, 1)]


def plan():
    """{old path: (folder, title, preamble lines, [(stem, title, lines)])} from the source ref."""
    names = skill_classes()
    out = {}
    for old, (folder, stems) in LEDGERS.items():
        pre, secs = sections(git_show(ARGS.ref, old))
        if secs is None:
            sys.exit(f"{old} on {ARGS.ref} has no sections: already split")
        files = [f for s in secs for f in split_section(s, stem_of(s[0], stems), names)]
        out[old] = (folder, pre[0][2:], pre, files)
    return out


def anchors(layout):
    """{(old path, anchor): new path}: the first new file holding that heading."""
    found = {}
    for old, (folder, _, pre, files) in layout.items():
        for stem, _, lines in [("README", "", pre)] + files:
            for l in lines:
                if l.startswith("#"):
                    found.setdefault((old, slug(l)), f"{folder}/{stem}.md")
    return found


def retarget(line, here, to, layout, amap):
    """Rewrite each relative link on a line written at `here` so it works from `to`."""
    def fix(m):
        target = m.group(2)
        if re.match(r"^[a-z]+:", target):
            return m.group(0)
        path, _, anchor = target.partition("#")
        absolute = posixpath.normpath(posixpath.join(posixpath.dirname(here), path)) if path else here
        if absolute in layout:
            if anchor and (absolute, anchor) in amap:
                absolute = amap[(absolute, anchor)]
            elif not anchor:
                absolute = layout[absolute][0] + "/README.md"
        if absolute == to and anchor:
            return f"{m.group(1)}#{anchor}{m.group(3)}"
        rel = posixpath.relpath(absolute, posixpath.dirname(to))
        return m.group(1) + rel + (f"#{anchor}" if anchor else "") + m.group(3)
    return LINK.sub(fix, line)


def write(path, lines):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def split():
    layout = plan()
    amap = anchors(layout)
    index_lines = {}
    for old, (folder, title, pre, files) in layout.items():
        for stale in Path(folder).glob("*.md"):
            stale.unlink()
        moved = lambda lines, to: [retarget(l, old, to, layout, amap) for l in lines]
        sec_list = [f"- [{s[0][3:]}{t}]({stem}.md)" for stem, t, s in files]
        write(f"{folder}/README.md", moved(pre, f"{folder}/README.md") + [SCAFFOLD, "## Sections", ""] + sec_list)
        for stem, t, lines in files:
            to = f"{folder}/{stem}.md"
            write(to, [f"# {title}: {lines[0][3:]}{t}", "", f"Part of the [{title}](README.md) index.", SCAFFOLD, ""]
                  + moved(lines, to))
        write(old, [f"# {title}", "", f"Moved to [{folder.rsplit('/', 1)[1]}/README.md]({folder.rsplit('/', 1)[1]}/README.md)"
                    " by [#2867](https://github.com/synpoox/pd2-resurrected/issues/2867): one file per section."
                    " This pointer stays for one release."])
        rel = folder[len("docs/"):]
        index_lines[old[len("docs/"):]] = (f"- [{rel}/README.md]({rel}/README.md) — {title}, by section: "
                                           + ", ".join(f"[{stem}]({rel}/{stem}.md)" for stem, _, _ in files))
    # docs/README.md links every doc (layout rule 13); the index line follows the old path's line.
    readme = Path("docs/README.md").read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    readme = [l for l in readme if not any(l.startswith(f"- [{v.split('](')[0][3:]}") for v in index_lines.values())]
    for old_rel, line in index_lines.items():
        at = next(i for i, l in enumerate(readme) if l.startswith(f"- [{old_rel}]"))
        readme.insert(at + 1, line)
    Path("docs/README.md").write_text("\n".join(readme), encoding="utf-8", newline="\n")
    # Other docs: only anchor links into an old ledger break behind a pointer; send them to the section file.
    generated = {str(p).replace("\\", "/") for folder, *_ in layout.values() for p in Path(folder).glob("*.md")}
    docs = subprocess.run(["git", "ls-files", "docs/*.md"], capture_output=True, text=True, check=True).stdout.split()
    for doc in docs:
        if doc in layout or doc in generated:
            continue
        text = Path(doc).read_text(encoding="utf-8")
        new = LINK.sub(lambda m: anchor_fix(m, doc, layout, amap), text)
        if new != text:
            Path(doc).write_text(new.replace("\r\n", "\n"), encoding="utf-8", newline="\n")
            print("relinked", doc)
    for old, (folder, _, _, files) in layout.items():
        print(old, "->", folder, [s for s, _, _ in files])


def anchor_fix(m, doc, layout, amap):
    path, _, anchor = m.group(2).partition("#")
    absolute = posixpath.normpath(posixpath.join(posixpath.dirname(doc), path))
    if not anchor or absolute not in layout or (absolute, anchor) not in amap:
        return m.group(0)
    return f"{m.group(1)}{posixpath.relpath(amap[(absolute, anchor)], posixpath.dirname(doc))}#{anchor}{m.group(3)}"


def normal(line, here, layout_dirs):
    """A line with each link target resolved to its repo path, any ledger file (old or new) shown as LEDGER."""
    def fix(m):
        path, _, anchor = m.group(2).partition("#")
        if re.match(r"^[a-z]+:", path):
            return m.group(0)
        absolute = posixpath.normpath(posixpath.join(posixpath.dirname(here), path)) if path else here
        if any(absolute == o or absolute.startswith(d + "/") for o, d in layout_dirs):
            absolute = "LEDGER"
        return f"]({absolute}#{anchor})"
    return LINK.sub(fix, line)


def check():
    layout_dirs = [(o, d) for o, (d, _) in LEDGERS.items()]
    ok = True
    for old, (folder, _) in LEDGERS.items():
        src = git_show(ARGS.ref, old).rstrip("\n").split("\n")
        new = []
        for p in sorted(Path(folder).glob("*.md")):
            rel = str(p).replace("\\", "/")
            lines = p.read_text(encoding="utf-8").replace("\r\n", "\n").rstrip("\n").split("\n")
            if rel.endswith("/README.md"):
                lines = lines[:lines.index(SCAFFOLD)]
            else:
                lines = lines[lines.index(SCAFFOLD) + 1:]
            new += [normal(l, rel, layout_dirs) for l in lines]
        old_lines = [normal(l, old, layout_dirs) for l in src]
        rows_old = sorted(l for i, l in enumerate(old_lines) if is_data_row(l, old_lines[i - 1] if i else None))
        rows_new = sorted(l for i, l in enumerate(new) if is_data_row(l, new[i - 1] if i else None))
        same_rows = rows_old == rows_new
        same_lines = set(old_lines) == set(new)
        print(f"{old}: rows {len(rows_old)} -> {len(rows_new)}, sorted rows identical: {same_rows};"
              f" distinct lines {len(set(old_lines))} -> {len(set(new))}, identical: {same_lines}")
        ok &= same_rows and same_lines
    # Every relative link in the new files, the pointers and docs/README.md resolves, anchor included.
    targets = [str(p).replace("\\", "/") for _, (d, _) in LEDGERS.items() for p in Path(d).glob("*.md")]
    targets += list(LEDGERS) + ["docs/README.md", "docs/roadmap.md"]
    count = bad = 0
    for f in targets:
        for m in LINK.finditer(Path(f).read_text(encoding="utf-8")):
            path, _, anchor = m.group(2).partition("#")
            if re.match(r"^[a-z]+:", path):
                continue
            count += 1
            absolute = posixpath.normpath(posixpath.join(posixpath.dirname(f), path)) if path else f
            if not Path(absolute).exists():
                bad += 1
                print("  missing", f, "->", m.group(2))
            elif anchor and absolute.endswith(".md") and anchor not in {
                    slug(l) for l in Path(absolute).read_text(encoding="utf-8").split("\n") if l.startswith("#")}:
                bad += 1
                print("  no anchor", f, "->", m.group(2))
    print(f"links: {count} checked in {len(targets)} files, {bad} broken")
    sys.exit(0 if ok and not bad else 1)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", default="origin/next")
    ap.add_argument("--check", action="store_true")
    ARGS = ap.parse_args()
    check() if ARGS.check else split()
