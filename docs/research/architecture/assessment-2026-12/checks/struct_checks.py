"""Read-only structural checks for the PD2R tree (run from the repo root). Prototype, not integrated."""
import collections
import hashlib
import pathlib
import re
import subprocess
import sys

files = [f for f in subprocess.run(["git", "ls-files"], capture_output=True, text=True).stdout.split("\n") if f]
fileset = set(files)
dirs = set()
for f in files:
    p = pathlib.PurePosixPath(f)
    for parent in p.parents:
        dirs.add(str(parent))


def read(f):
    return pathlib.Path(f).read_text(encoding="utf-8", errors="replace")


def section(title):
    print(f"\n## {title}")


which = set(sys.argv[1:]) or {"links", "index", "paths", "includes", "cdup", "pydup", "bin", "names"}

md = [f for f in files if f.endswith(".md") and not f.startswith("files/")]

if "links" in which:
    section("broken relative markdown links")
    n = 0
    for f in md:
        base = pathlib.PurePosixPath(f).parent
        for m in re.finditer(r"\]\(([^)\s]+)\)", read(f)):
            t = m.group(1).split("#")[0]
            if not t or re.match(r"[a-z]+:", t) or t.startswith("<"):
                continue
            parts = []
            for seg in (base / t).parts:
                if seg == "..":
                    if parts:
                        parts.pop()
                elif seg != ".":
                    parts.append(seg)
            tgt = "/".join(parts)
            if tgt and tgt not in fileset and tgt not in dirs:
                n += 1
                if not f.startswith("docs/research/") or n < 40:
                    print(f"{f} -> {t}")
    print("total", n)

if "index" in which:
    section("docs not reachable from docs/README.md (non-research)")
    idx = read("docs/README.md")
    for f in sorted(files):
        if f.startswith("docs/") and f.endswith(".md") and not f.startswith(("docs/research/", "docs/release-notes/")) and f != "docs/README.md":
            rel = f[len("docs/"):]
            if rel not in idx:
                print(f)
    sub = collections.Counter()
    for f in files:
        if f.startswith("docs/research/") and f.endswith(".md") and f[len("docs/"):] not in idx:
            sub[f.split("/")[2]] += 1
    print("research docs not indexed, by folder:", dict(sub))

if "paths" in which:
    section("stale repo paths named in tracked text (backticked or bare tools/plugin/docs paths)")
    pat = re.compile(r"(?<![\w/.-])((?:tools|plugin|docs|merge|tests|companions|release|art|\.github)/[\w./-]*[\w])")
    scan = [f for f in files if f.endswith((".md", ".py", ".ps1", ".yml", ".toml", ".txt", ".cpp", ".h")) or f.endswith("CMakeLists.txt")]
    scan = [f for f in scan if not f.startswith(("files/", "docs/research/", "docs/release-notes/", "release/notes/", "CHANGELOG", "pd2-import.txt"))]
    stale = collections.defaultdict(set)
    for f in scan:
        for m in pat.finditer(read(f)):
            p = m.group(1).rstrip(".")
            if "<" in p or "*" in p or "{" in p:
                continue
            if p in fileset or p in dirs:
                continue
            # allow generated/ignored locations and extension-less module mentions
            if p.startswith(("plugin/build", "tests/game/fixtures")) or p.endswith(("/out", "/build")):
                continue
            if any(x.startswith(p) for x in fileset):
                continue
            stale[p].add(f)
    for p in sorted(stale):
        srcs = sorted(stale[p])
        print(f"{p}  <- {', '.join(srcs[:3])}{' +' + str(len(srcs) - 3) if len(srcs) > 3 else ''}")
    print("total distinct", len(stale))

if "includes" in which:
    section("plugin cross-target includes (quoted includes resolved by path)")
    src = [f for f in files if f.startswith("plugin/") and f.endswith((".cpp", ".h"))]
    by_name = collections.defaultdict(list)
    for f in src:
        by_name[pathlib.PurePosixPath(f).name].append(f)

    def target(f):
        return f.split("/")[1]

    edges = collections.Counter()
    examples = collections.defaultdict(set)
    fan = collections.Counter()
    for f in src:
        for m in re.finditer(r'^\s*#include\s+"([^"]+)"', read(f), re.M):
            inc = m.group(1)
            cand = None
            local = str(pathlib.PurePosixPath(f).parent / inc)
            norm = []
            for seg in pathlib.PurePosixPath(local).parts:
                if seg == "..":
                    norm.pop()
                elif seg != ".":
                    norm.append(seg)
            local = "/".join(norm)
            if local in fileset:
                cand = local
            else:
                hits = [x for x in src if x.endswith("/" + inc)]
                if len(hits) == 1:
                    cand = hits[0]
            if cand:
                fan[cand] += 1
                if target(cand) != target(f):
                    edges[(target(f), target(cand))] += 1
                    examples[(target(f), target(cand))].add(pathlib.PurePosixPath(cand).name)
    for (a, b), n in sorted(edges.items(), key=lambda kv: -kv[1]):
        ex = sorted(examples[(a, b)])
        print(f"{a} -> {b}: {n} includes of {len(ex)} headers: {' '.join(ex[:14])}{' ...' if len(ex) > 14 else ''}")
    print("most-included in-repo headers:", ", ".join(f"{pathlib.PurePosixPath(k).name}={v}" for k, v in fan.most_common(12)))

if "cdup" in which:
    section("C++ helper names defined (static/inline/anon) in 3+ plugin .cpp files")
    defs = collections.defaultdict(set)
    for f in files:
        if f.startswith("plugin/") and f.endswith(".cpp") and "/tests/" not in f:
            for m in re.finditer(r"^(?:static|inline)\s+[\w:<>*&\s]+?\b(\w+)\s*\([^;{]*\)\s*(?:noexcept\s*)?\{", read(f), re.M):
                defs[m.group(1)].add(f)
    rows = sorted(((len(v), k, v) for k, v in defs.items() if len(v) >= 3), reverse=True)
    for n, k, v in rows[:40]:
        print(n, k, "|", " ".join(sorted(pathlib.PurePosixPath(x).name for x in v)[:6]))
    print("names in 3+ files:", len(rows))

if "pydup" in which:
    section("Python functions with identical bodies in 2+ tools modules")
    import ast
    bodies = collections.defaultdict(list)
    for f in files:
        if re.fullmatch(r"(tools|tests/game)/[^/]+\.py", f):
            try:
                tree = ast.parse(read(f))
            except SyntaxError:
                continue
            for node in tree.body:
                if isinstance(node, ast.FunctionDef) and len(node.body) >= 3:
                    h = hashlib.sha1(ast.dump(ast.Module(body=node.body, type_ignores=[])).encode()).hexdigest()
                    bodies[h].append((f, node.name, node.end_lineno - node.lineno + 1))
    for h, v in bodies.items():
        if len({x[0] for x in v}) > 1:
            print(", ".join(f"{a}:{b}({c}l)" for a, b, c in v))

if "bin" in which:
    section("tracked non-text files outside files/ (count, bytes by dir+ext)")
    agg = collections.Counter()
    size = collections.Counter()
    for f in files:
        if f.startswith("files/"):
            continue
        ext = pathlib.PurePosixPath(f).suffix.lower()
        if ext in (".png", ".dc6", ".bin", ".zip", ".dll", ".exe", ".pdf", ".jpg", ".ico", ".sprite", ".flac", ".svg"):
            key = (str(pathlib.PurePosixPath(f).parent), ext)
            agg[key] += 1
            size[key] += pathlib.Path(f).stat().st_size
    for k, n in sorted(agg.items()):
        print(k[0], k[1], n, size[k])
    tot = collections.Counter()
    for f in files:
        tot[f.split("/")[0]] += pathlib.Path(f).stat().st_size
    print("bytes by top dir:", {k: round(v / 1e6, 1) for k, v in tot.most_common(8)})

if "names" in which:
    section("naming styles (outside files/)")
    style = collections.defaultdict(collections.Counter)
    for f in files:
        if f.startswith("files/"):
            continue
        p = pathlib.PurePosixPath(f)
        top = p.parts[0] if len(p.parts) > 1 else "."
        stem = p.stem
        s = "kebab" if "-" in stem and "_" not in stem else "snake" if "_" in stem and "-" not in stem else "mixed" if "-" in stem and "_" in stem else "plain"
        style[(top, p.suffix)][s] += 1
    for k in sorted(style):
        if sum(style[k].values()) >= 3 and len([s for s in style[k] if s != "plain"]) > 1:
            print(k, dict(style[k]))
    dstyle = collections.Counter()
    for d in dirs:
        if d.startswith("files") or d == ".":
            continue
        name = d.split("/")[-1]
        dstyle["kebab" if "-" in name else "snake" if "_" in name else "plain"] += 1
        if "_" in name:
            print("snake dir:", d)
    print("dir styles:", dict(dstyle))
