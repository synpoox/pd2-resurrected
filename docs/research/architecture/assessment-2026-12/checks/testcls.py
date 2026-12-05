import re, pathlib, collections
tests = sorted(pathlib.Path('tools/tests').glob('*'))
toolstems = {p.stem for p in pathlib.Path('tools').glob('*.py')}
groups = collections.defaultdict(list)
for t in tests:
    if t.is_dir():
        groups['DIR'].append(t.name); continue
    if not t.name.startswith('test_'):
        groups['non-test file'].append(t.name); continue
    s = t.read_text(encoding='utf-8', errors='replace')
    subj = set()
    if re.search(r"plugin", s) and re.search(r"\.cpp|\.h\b|CMakeLists", s): subj.add('plugin-src')
    if re.search(r"files.{1,4}data|DATA\b", s): subj.add('data')
    if re.search(r"\.github|workflows", s): subj.add('workflow')
    if re.search(r"docs.{0,3}/|AGENTS\.md|README\.md|CONTRIBUTING", s): subj.add('docs')
    imps = set(re.findall(r'^\s*(?:from|import)\s+(\w+)', s, re.M)) & toolstems
    if imps - {'pd2_table'} or re.search(r'\.ps1', s): subj.add('tool')
    key = '+'.join(sorted(subj)) or 'none'
    groups[key].append(t.name[5:-3])
for k in sorted(groups, key=lambda k: -len(groups[k])):
    print(f"## {k} ({len(groups[k])}): " + ' '.join(groups[k]))
