"""Per-user language preferences, shared by Aphenaris applications."""
import json, os, re, string, sys
from pathlib import Path
from gi.repository import GLib

path=Path(GLib.get_user_config_dir())/'aphenaris'/'language.json'
base=Path(__file__).resolve().parent

def preferences():
    try:
        data=json.loads(path.read_text(encoding='utf-8'))
        if isinstance(data,dict) and data.get('language') in ('auto','de','en','custom'):
            return data
    except (OSError,ValueError,RecursionError):
        pass
    return {'language':'auto'}

def read_language(available):
    data=preferences()
    mode=data['language']
    if mode=='custom':
        return 'en',data.get('translations',{})
    if mode=='auto':
        return next((x for x in GLib.get_language_names() if x=='de' or x in available),'en'),{}
    os.environ['LANGUAGE']=mode
    return mode,{}

def unique(items):
    result=dict(items)
    if len(result)!=len(items):
        raise ValueError('duplicate')
    return result

def signature(text):
    return (sorted((k,s,c or '') for _,k,s,c in string.Formatter().parse(text) if k is not None),
            re.findall(r'%[1-9][0-9]*|%[ds%]|%(?![ )])',text),text.count('\n'))

def validate(filename,keys):
    with open(filename,'rb') as stream:
        raw=stream.read(1048577)
    if len(raw)>1048576:
        raise ValueError('size')
    data=json.loads(raw.decode('utf-8-sig'),object_pairs_hook=unique)
    if not isinstance(data,dict) or data.keys()-keys:
        raise ValueError('keys')
    result={}
    for key,value in data.items():
        if not isinstance(value,str):
            raise ValueError('type')
        if not value.strip():
            continue
        if len(value)>4096 or re.search(r'[<>\x00-\x09\x0b-\x1f]',value) or signature(key)!=signature(value):
            raise ValueError(key)
        result[key]=value
    if not result:
        raise ValueError('empty')
    return result

def update(mode,filename=None):
    data=preferences()
    if mode=='import':
        keys=set(json.loads((base/'language-template.json').read_text()))
        data['translations']=validate(filename,keys)
        mode='custom'
    if mode not in ('de','en','auto','custom') or (mode=='custom' and not data.get('translations')):
        raise ValueError('language')
    data['language']=mode
    path.parent.mkdir(parents=True,exist_ok=True)
    GLib.file_set_contents(str(path),json.dumps(data,ensure_ascii=False).encode())
    return len(data.get('translations',{}))

if __name__=='__main__':
    update(*sys.argv[1:])
