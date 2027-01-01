import argparse, ast, gettext, io, json, re, string, subprocess
from pathlib import Path
base=Path(__file__).resolve().parent
def read(p):
    def pairs(items):
        assert len(dict(items))==len(items),f'{p}: duplicate keys'
        return dict(items)
    return json.loads(p.read_text(),object_pairs_hook=pairs)
def fields(text):
    return sorted((key,spec,conversion) for _,key,spec,conversion in string.Formatter().parse(text) if key is not None)
def check():
    english=read(base/'en.json')
    for p in sorted(base.glob('*.json')):
        if not re.fullmatch('[a-z]{2,3}(_[A-Z]{2})?',p.stem) or p.stem=='de':
            raise ValueError(p)
        d=read(p)
        if d.keys()-english.keys():raise ValueError((p,d.keys()-english.keys()))
        for key,text in d.items():
            if not isinstance(text,str) or (text and (fields(text)!=fields(key) or text.count('\n')!=key.count('\n'))):
                raise ValueError((p,key))
        missing=[s for s in english if not d.get(s)]
        print(p.name,len(english)-len(missing),'/',len(english),'missing:',len(missing))
        if missing: print(*missing[:5],sep='\n')
        if missing and p.stem=='en': raise ValueError('English fallback incomplete')

def literal_keys(path, names):
    for node in ast.walk(ast.parse(path.read_text(encoding='utf-8'))):
        if isinstance(node, ast.Call) and getattr(node.func, 'id', getattr(node.func, 'attr', '')) in names and node.args:
            arg = node.args[0]
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                yield arg.value

def templates(write=False):
    root = base.parent
    english = read(base/'en.json')
    raw = subprocess.check_output(['msgfmt', '--check-format', '-o', '-', root/'Voyager/en.po'])
    voyager = {k for k in gettext.GNUTranslations(io.BytesIO(raw))._catalog if k}
    monitor = {key for name in ('main', 'details', 'inventory')
               for key in literal_keys(root/'Monitor'/(name+'.py'), {'tr', 'field'})}
    clock = {json.loads(m) for m in re.findall(r'\bt\s*\(\s*("(?:[^"\\]|\\.)*")',
                                               (root/'Pulsar/src/main.cpp').read_text())}
    if not clock or not monitor or not voyager:
        raise ValueError('Missing application translations')
    for name in (root/'Installer/public-files.txt').read_text().splitlines():
        path = root/name
        if name.startswith('Monitor/'):
            continue
        if path.suffix == '.py':
            keys = set(literal_keys(path, {'_', 'tr'}))
        elif path.suffix == '.js':
            keys = set(re.findall(r"""\b(?:tr|vText)\(\s*['"]([^'"\n]+)['"]\s*\)""", path.read_text()))
        else:
            continue
        missing = keys - (voyager if name.startswith('Voyager/') else english.keys())
        if missing:
            raise ValueError((name, sorted(missing)))
    combined = english.keys() | voyager | clock | monitor
    files = {'blank.json': dict.fromkeys(english, ''),
             'clock-keys.json': sorted(clock),
             'Aphenaris.json': dict.fromkeys(sorted(combined), '')}
    for name, data in files.items():
        path = base/'templates'/name
        content = json.dumps(data, ensure_ascii=False, indent=2) + '\n'
        if not path.exists() or path.read_bytes() != content.encode():
            if not write:
                raise ValueError(f'{path} outdated. Run python3 i18n/check.py --update')
            path.write_text(content, encoding='utf-8')
        print(name, len(data))
    return base/'templates/Aphenaris.json'

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--update', action='store_true')
    check()
    templates(parser.parse_args().update)
