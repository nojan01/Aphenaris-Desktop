"""Load available languages, preferring the session locale, then English."""
from gi.repository import GLib
import json
from pathlib import Path
import re
base=Path(__file__).resolve().parent
available={p.stem:p for p in base.glob('*.json') if re.fullmatch('[a-z]{2,3}(_[A-Z]{2})?',p.stem)}
from language import read_language
language,custom=read_language(available)
_catalog={}
if language!='de':
    for key in dict.fromkeys(['en',language]):
        if key in available:
            _catalog.update({k:v for k,v in json.loads(available[key].read_text()).items() if v})

def tr(text):
    return custom.get(text) or _catalog.get(text,text)
