"""Build the old -> new migration map with referrer counts (read-only; run from the repo root; prints TSV)."""
import collections
import pathlib
import re
import subprocess

files = [f for f in subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split("\n") if f]
text_ext = (".md", ".py", ".ps1", ".yml", ".toml", ".json", ".txt", ".cpp", ".h", ".allow")
texts = {}
for f in files:
    # The assessment folder names every path it maps; counting it would count the map itself.
    if (f.endswith(text_ext) or f.endswith("CMakeLists.txt")) and not f.startswith(("files/", "docs/research/architecture/")):
        texts[f] = pathlib.Path(f).read_text(encoding="utf-8", errors="replace")


def referrers(old):
    """Files naming the full path, and (for sources) files including the bare header name."""
    c = collections.Counter()
    name = old.rsplit("/", 1)[1]
    for f, s in texts.items():
        if f == old:
            continue
        hit = old in s or (old.startswith("plugin/") and old.split("/", 1)[1] in s) or (old.startswith("docs/") and name in s)
        if not hit and old.endswith(".h") and f.startswith("plugin/") and re.search(r'#include\s+"(?:\.\./)*' + re.escape(name) + '"', s):
            hit = True
        if hit:
            top = f.split("/")[0] if "/" in f else "root"
            c["plugin" if top == "plugin" else "tools+tests" if top in ("tools", "tests") else "docs" if top == "docs" or f.endswith(".md") else "ci+config"] += 1
    return c


rows = []

# --- core-events root -> feature folders, by who includes each header ---
ce = "plugin/core-events/"
root = sorted(f for f in files if f.startswith(ce) and f.count("/") == 2 and f.endswith((".cpp", ".h")))
stems = sorted({pathlib.PurePosixPath(f).stem for f in root})
inc = collections.defaultdict(set)   # stem -> set of files that include <stem>.h
for f, s in texts.items():
    if f.startswith(ce):
        for m in re.finditer(r'#include\s+"(?:\.\./)?(\w+)\.h"', s):
            if m.group(1) in stems and pathlib.PurePosixPath(f).stem != m.group(1):
                inc[m.group(1)].add(f)
keep_root = {"plugin", "part_registry", "parts_shared", "ai_hooks", "ai_common", "entity_pool", "death_steps", "test_item", "test_kill"}
# reach[s]: the feature folders that use <s>.h, directly or through root files that include it (fixpoint, so
# mutual includes such as lucion <-> lucion_ai resolve). One folder: it owns the file. None or several: shared root.
reach = {s: set() for s in stems}
for s in stems:
    for u in inc[s]:
        if u.count("/") == 3:
            reach[s].add(u.split("/")[2])
        elif pathlib.PurePosixPath(u).stem in ("plugin", "parts_shared"):
            reach[s].add("root")
changed = True
while changed:
    changed = False
    for s in stems:
        for u in inc[s]:
            dep = pathlib.PurePosixPath(u).stem
            if u.count("/") == 2 and dep in reach and not reach[dep] <= reach[s]:
                reach[s] |= reach[dep]
                changed = True
final = {}
for s in stems:
    final[s] = "root" if s in keep_root or len(reach[s]) != 1 else next(iter(reach[s]))
count = collections.Counter(final.values())
for f in root:
    s = pathlib.PurePosixPath(f).stem
    if final[s] != "root":
        rows.append(("W7", f, ce + final[s] + "/" + f.rsplit("/", 1)[1], "git mv"))
print("# core-events stems by owner:", dict(count), file=__import__("sys").stderr)
print("# stays in root:", sorted(s for s in stems if final[s] == "root"), file=__import__("sys").stderr)

# --- docs and release moves ---
for v in ("0.2.7", "0.2.8", "0.3.0", "0.3.1", "0.3.2"):
    rows.append(("W6", f"docs/release-notes/{v}-alpha.md", f"release/notes/{v}-alpha.md", "delete duplicate"))
rows += [
    ("W1", "docs/process/next-main-cutover.md", "docs/process/next-main-cutover.md", "git mv from the agents folder (done, #2864)"),
    ("W1", "docs/process/contributor-qualification.md", "docs/process/contributor-qualification.md", "git mv from the agents folder (done, #2864)"),
    ("W1", "docs/testing/TESTING.md", "docs/features/ (three notes, one per feature doc)", "fold"),
    ("W1", "docs/features/core-rules-inventory.md", "docs/research/skills/core-rules-inventory.md", "git mv"),
    ("W1", "docs/cartographer/contracts.md", "docs/features/encounter-placements.md + docs/research/maps/cartographer-contracts.md", "split"),
    ("W4", "docs/features/core-rules.md", "docs/features/core-rules/README.md + 7 section files", "scripted split; old path becomes a pointer"),
    ("W4", "docs/pd2/patch-table-audit.md", "docs/pd2/patch-table/README.md + 5 section files", "scripted split; old path becomes a pointer"),
    ("W5", "docs/deviations.md", "docs/deviations/README.md + 4 section files", "scripted split; needs toolkit folder input"),
    ("W10", "plugin/core-events/part_registry.h", "<toolkit>/shared/plugin-common/src/part_registry.h", "upstream, then delete"),
    ("W10", "plugin/core-events/part_registry.cpp", "<toolkit>/shared/plugin-common/src/part_registry.cpp", "upstream, then delete"),
    ("W10", "tools/stray_companions.ps1", "<toolkit>/release/companions.py (prune)", "upstream, then delete"),
    ("W10", "tools/ci_toolkit.ps1", "<toolkit>/tools/", "upstream, then delete"),
    ("W10", "tools/gate_docs_only.py", "<toolkit>/templates/workflows/ (gate input)", "upstream, then delete"),
]
print("lane\told\tnew\taction\tref_plugin\tref_tools_tests\tref_docs\tref_ci_config")
for lane, old, new, action in rows:
    c = referrers(old) if old in texts or old in files else collections.Counter()
    print(f"{lane}\t{old}\t{new}\t{action}\t{c['plugin']}\t{c['tools+tests']}\t{c['docs']}\t{c['ci+config']}")
