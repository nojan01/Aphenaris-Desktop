from html import escape
from pathlib import Path
import shutil
base=Path(__file__).parent
import re
langs=sorted(p.suffix[1:] for p in base.glob('guide.*') if re.fullmatch(r'guide\.[a-z]{2,3}(_[A-Z]{2})?',p.name))
labels={'de':'Deutsch','en':'English'}
for lang in langs:
    links=' · '.join(f'<a href="help-{other}.html" hreflang="{other.replace("_","-")}">{labels.get(other,other)}</a>' for other in langs if other!=lang)
    title,tag,*lines=(base/('guide.'+lang)).read_text().splitlines()
    headings=[s[2:] for s in lines if s.startswith('# ')]
    assert len(headings)==14 and len(set(headings))==14,lang
    title,tag=escape(title),escape(tag)
    nav=''.join(f'<a href="#s{i}">{escape(s)}</a>' for i,s in enumerate(headings))
    body=''
    for s in lines:
        if s.startswith('# '):
            body+=f'<h2 id="s{headings.index(s[2:])}">{escape(s[2:])}</h2>'
        elif s.startswith(('*','+','#')):
            a,b=s.split(' — ',1)
            body+=f'<p><code>{escape(a)}</code> {escape(b)}</p>'
        else:
            body+='<p>'+escape(s)+'</p>'
    css="""body{background:#0b1223;color:#e3edf8;margin:auto;padding:3vw;max-width:1120px;font:17px/1.6 system-ui}a,code{color:#7ee9ff}header{background:linear-gradient(115deg,#113754,#30205b);padding:24px;border-radius:20px}header span{float:right}h1{margin:0}main{display:grid;grid-template-columns:16em 1fr;gap:4vw}nav{position:sticky;top:1em;align-self:start;max-height:92vh;overflow:auto;padding-top:1em}nav a{display:block;text-decoration:none;padding:.28em}nav a:hover{text-decoration:underline}h2{scroll-margin:1em;border-bottom:1px solid #36465c;padding-bottom:.4em;margin-top:1.75em}p{overflow-wrap:anywhere}code{background:#183451;border-radius:.4em;padding:.2em .5em}footer{color:#b4c6df}@media(max-width:800px){main{display:block}nav{position:static;max-height:none}}@media print{body{color:black;background:white}main{display:block}nav{display:none}a,code{color:black}}"""
    (base/f'help-{lang}.html').write_text(f'<!doctype html><html lang="{lang}"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title><style>{css}</style><header><span>{links}</span><h1>{title}</h1>{tag}</header><main><nav>{nav}</nav><article>{body}<a href="LICENSE.txt">Copyright</a> · <a href="GPL-2.txt">GPL 2</a> · <a href="CC-BY-4.0.txt">CC BY 4.0</a></article></main><footer>© 2026 N. Jander</footer></html>')
shutil.copyfile(base.parent/'LICENSES/CC-BY-4.0.txt',base/'CC-BY-4.0.txt')
shutil.copyfile(base.parent/'LICENSE',base/'LICENSE.txt')
shutil.copyfile(base.parent/'LICENSES/GPL-2.0-or-later.txt',base/'GPL-2.txt')
