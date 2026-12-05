import re, subprocess, pathlib, collections, sys
root = pathlib.Path('.')
files = subprocess.run(['git','ls-files'],capture_output=True,text=True).stdout.split('\n')
tools = [f for f in files if re.fullmatch(r'tools/[^/]+\.(py|ps1)', f)]
text_ext = ('.py','.ps1','.md','.yml','.yaml','.toml','.json','.txt','.cmake','.cpp','.h','.allow')
texts = {}
for f in files:
    if f.endswith(text_ext) or f.endswith('CMakeLists.txt'):
        if f.startswith('files/') or f.startswith('docs/research/'): continue
        try: texts[f] = pathlib.Path(f).read_text(encoding='utf-8', errors='replace')
        except Exception: pass
def cat(f):
    if f.startswith('.github/'): return 'wf'
    if f.startswith('tools/tests/'): return 'test'
    if f.startswith('tools/'): return 'tool'
    if f.startswith('docs/') or f.endswith('.md'): return 'doc'
    if f.startswith('plugin/'): return 'plugin'
    if f.startswith('tests/'): return 'gametest'
    return 'other'
print('tool\tloc\ttool\ttest\twf\tdoc\tplugin\tgametest\tother')
for t in sorted(tools):
    stem = pathlib.Path(t).stem; name = pathlib.Path(t).name
    pat = re.compile(r'(?<![\w])' + re.escape(stem) + r'(?![\w])')
    c = collections.Counter()
    for f, s in texts.items():
        if f == t: continue
        if pat.search(s): c[cat(f)] += 1
    loc = texts.get(t,'').count('\n')
    print(f"{name}\t{loc}\t{c['tool']}\t{c['test']}\t{c['wf']}\t{c['doc']}\t{c['plugin']}\t{c['gametest']}\t{c['other']}")
# toolkit imports
print('\n## toolkit/modkit imports per tool')
for t in sorted(tools):
    s = texts.get(t,'')
    m = sorted(set(re.findall(r'^\s*(?:from|import)\s+((?:modkit|release|testing|pd2_\w+|toolkit_\w+|shared)[\w.]*)', s, re.M)))
    if m: print(pathlib.Path(t).name, '->', ' '.join(m))
