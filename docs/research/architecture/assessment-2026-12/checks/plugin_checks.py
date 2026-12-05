"""Read-only plugin structure checks (run from the repo root)."""
import collections
import pathlib
import re
import subprocess

files = [f for f in subprocess.run(["git", "ls-files", "plugin"], capture_output=True, text=True).stdout.split("\n") if f]
src = [f for f in files if f.endswith((".cpp", ".h"))]


def read(f):
    return pathlib.Path(f).read_text(encoding="utf-8", errors="replace")


text = {f: read(f) for f in src}

print("## plugin/common headers: which targets include them")
single = []
for h in sorted(f for f in src if f.startswith("plugin/common/")):
    name = pathlib.PurePosixPath(h).name
    users = collections.Counter()
    for f, s in text.items():
        if f != h and re.search(r'#include\s+"(?:[\w./-]*/)?' + re.escape(name) + '"', s):
            users[f.split("/")[1]] += 1
    prod = {k: v for k, v in users.items() if k not in ("tests", "common")}
    print(f"{name}\t{text[h].count(chr(10))}l\t{dict(users)}")
    if len(prod) <= 1:
        single.append((name, list(prod)))
print("single-target 'common' headers:", single)

print("\n## function names defined in 3+ plugin .cpp files (column-0 or one-tab definitions)")
defs = collections.defaultdict(set)
pat = re.compile(r"^\t?(?:static\s+|inline\s+|constexpr\s+)*[A-Za-z_][\w:<>,\*&\s]*?[\s\*&](\w+)\(([^;{}]*)\)\s*(?:const\s*)?(?:noexcept\s*)?\{", re.M)
skip = {"if", "for", "while", "switch", "return", "main", "catch", "sizeof"}
for f, s in text.items():
    if f.endswith(".cpp") and "/tests/" not in f:
        for m in pat.finditer(s):
            if m.group(1) not in skip and not m.group(1).startswith("Install"):
                defs[m.group(1)].add(f)
rows = sorted(((len(v), k, v) for k, v in defs.items() if len(v) >= 3), reverse=True)
for n, k, v in rows[:45]:
    print(n, k, "|", " ".join(sorted({x.split("/")[1] for x in v})))
print("names in 3+ files:", len(rows))

print("\n## registration styles")
for label, rx in [("PD2R_RULE(", r"PD2R_RULE\("), ("PD2R_PART / part registry", r"PD2R_PART\(|RegisterPart\(|PD2R_EVENT_PART\("), ("MODKIT_PART", r"MODKIT_PART\("),
                  ("explicit Install*( calls in plugin.cpp", None)]:
    if rx:
        c = collections.Counter(f.split("/")[1] + ("/" + f.split("/")[2] if f.count("/") > 2 else "") for f, s in text.items() if re.search(rx, s) and f.endswith(".cpp"))
        print(label, dict(c))
for p in ("plugin/core-rules/plugin.cpp", "plugin/core-events/plugin.cpp", "plugin/core-ui/plugin.cpp", "plugin/settings-host/plugin.cpp"):
    print(p, "Install* call sites:", len(re.findall(r"\bInstall\w+\(", text[p])), "includes:", len(re.findall(r"#include", text[p])))

print("\n## test/debug commands compiled into shipped DLLs")
for f in src:
    if re.search(r"(^|/)test_\w+\.(cpp|h)$", f) and "/tests/" not in f:
        print(f, text[f].count("\n"), "lines")

print("\n## headers without a matching .cpp and .cpp without a header, per target root")
for tgt in ("core-rules", "core-events", "core-ui"):
    stems = collections.defaultdict(set)
    for f in src:
        parts = f.split("/")
        if parts[1] == tgt and len(parts) == 3:
            stems[pathlib.PurePosixPath(f).stem].add(pathlib.PurePosixPath(f).suffix)
    print(tgt, "header-only:", sorted(k for k, v in stems.items() if v == {".h"}), "| cpp-only:", sorted(k for k, v in stems.items() if v == {".cpp"}))
