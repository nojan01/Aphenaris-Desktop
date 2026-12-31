import json,os,subprocess,tempfile,shutil
from pathlib import Path
base=Path(__file__).parent.resolve()
with tempfile.TemporaryDirectory() as work:
    root=Path(work)
    tmp=root/'i18n'
    (tmp/'templates').mkdir(parents=True)
    for entry in (base.parent/'Installer/public-files.txt').read_text().splitlines():
        if entry.startswith('i18n/') or not entry.endswith(('.py','.js','main.cpp','en.po','public-files.txt')):
            continue
        path=root/entry
        path.parent.mkdir(parents=True,exist_ok=True)
        path.symlink_to(base.parent/entry)
    for name in ['test.py','language.py','language.js','vel_text.py','check.py','en.json','translate.py']:
        shutil.copy(base/name,tmp)
    fr=tmp/'fr.json'
    fr.write_text('{"Hilfe":"Aide","Obere Leiste":""}')
    for name in 'prefs auroraPrefs classic panel spaces orbit extension aurora screens meters'.split():
        (tmp/(name+'.js')).write_text('')
    out=tmp/'out'
    out.mkdir()
    for path in tmp.glob('*.js'):shutil.copy(path,out)
    subprocess.run(['python3','translate.py',out],cwd=tmp,check=True)
    env=dict(os.environ,XDG_CONFIG_HOME=str(tmp/'config'),LANGUAGE='fr',LC_ALL='C.UTF-8')
    subprocess.run(['python3','-c',"from vel_text import tr;assert tr('Hilfe')=='Aide' and tr('Obere Leiste')=='Top bar'"],cwd=out,env=env,check=True)
    (out/'probe.js').write_text("import {tr} from './velText.js'; if(tr('Hilfe')!=='Aide'||tr('Obere Leiste')!=='Top bar') throw Error('fallback');")
    subprocess.run(['gjs','-m','probe.js'],cwd=out,env=env,check=True)
    sample=tmp/'sample.json'
    assert (out/'language-template.json').read_bytes()==(base/'templates/Aphenaris.json').read_bytes()
    full=json.loads((out/'language-template.json').read_text())
    for key in ['Hardwaredetails','Lese Hardwaredaten …','Ordnergröße berechnen','Abspieldauer','Hilfe']:
        assert key in full
        full[key]=key
    sample.write_text(json.dumps(full))
    subprocess.run(['python3','-I','language.py','import',sample],cwd=out,env=env,check=True)
    sample.write_text('{"Hilfe":"Aide"}')
    subprocess.run(['python3','-I','language.py','import',sample],cwd=out,env=env,check=True)
    for invalid in ['{"__invalid_key__":"X"}','{"Hilfe":"X","Hilfe":"Y"}','{"Update von {old} auf {version}":"X"}','{}']:
        sample.write_text(invalid)
        assert subprocess.run(['python3','-I','language.py','import',sample],cwd=out,env=env,capture_output=True).returncode
    env['LANGUAGE']='de'
    subprocess.run(['gjs','-m','probe.js'],cwd=out,env=env,check=True)
    subprocess.run(['python3','-c',"from vel_text import tr;assert tr('Hilfe')=='Aide'"],cwd=out,env=env,check=True)
    for malformed in ['{"Update von {old} auf {version}":"Mise à jour"}','{"Hilfe":"a","Hilfe":"b"}']:
        fr.write_text(malformed)
        assert subprocess.run(['python3','check.py'],cwd=tmp,capture_output=True).returncode
print('Python and GJS language fallback OK')
