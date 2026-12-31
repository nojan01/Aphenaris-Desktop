"""Apply the Aphenaris catalog to the bundled JS modules, leaving upstream gettext intact."""
from pathlib import Path
import json,re,shutil,sys
base=Path(__file__).parent
out=Path(sys.argv[1])
from check import check,read,templates
check()
catalogs={p.stem:read(p) for p in base.glob('*.json')}
data=catalogs['en']
for file in ['vel_text.py','language.py','language.js']:shutil.copy(base/file,out)
shutil.copyfile(templates(write=True),out/'language-template.json')
for p in base.glob('*.json'):shutil.copy(p,out)
(out/'velText.js').write_text("""import GLib from 'gi://GLib';
import {preference} from './language.js';
const catalogs = """+json.dumps(catalogs,ensure_ascii=False)+""";
const pref=preference();
const lang = pref.language==='auto' ? (GLib.get_language_names().find(s=>s==='de'||Object.hasOwn(catalogs,s)) ?? 'en') : pref.language==='custom' ? 'en' : pref.language;
const custom = pref.language==='custom' ? pref.translations : {};
export const tr = text => lang === 'de' ? text : (custom?.[text] || catalogs[lang]?.[text] || catalogs.en[text] || text);
""")
for module in 'prefs auroraPrefs classic panel spaces orbit extension aurora screens meters'.split():
    path=out/(module+'.js')
    source=path.read_text()
    def wrap(m):
        return 'vText('+m[0]+')' if m[1] in data else m[0]
    source=re.sub(r"'([^'\n]*)'",wrap,source)
    path.write_text("import {tr as vText} from './velText.js';\n"+source)
