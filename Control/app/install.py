"""Install the standalone Control application from the same build as Shell."""
from pathlib import Path
import os, shutil, zipfile, re
base=Path(__file__).resolve().parent
data=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
target=data/'aphenaris-control'
target.mkdir(parents=True,exist_ok=True)
appid='local.aphenaris.Control'
with zipfile.ZipFile(base.parent/'control@aphenaris.local.shell-extension.zip') as package:
    for name in package.namelist():
        if re.fullmatch(r'[a-z]{2,3}(_[A-Z]{2})?\.json',name) or name.startswith(('schemas/','locale/','notices/')) or name in ('drive_smart.py','devices.py','setup_panel.py','desktopModes.js','profiles.js','profiles.py','licenses.js','language.js','language.py','language-template.json','vel_text.py','en.json','velText.js','aphenaris.css','Settings.ui','layout.js','prefs.js','auroraPrefs.js','dockPrefs.js','copyright','Aphenaris-LICENSE.txt','GPL-2','HINWEISE.md'):
            dest=target/name
            dest.parent.mkdir(parents=True,exist_ok=True)
            content=package.read(name)
            if name in ('auroraPrefs.js','dockPrefs.js'):
                resource=b'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js'
                assert resource in content
                content=content.replace(resource,b'./runtime.js')
            tmp=dest.with_suffix(dest.suffix+'.new')
            tmp.write_bytes(content)
            tmp.replace(dest)
for name in ['main.js','runtime.js']:
    shutil.copy2(base/name,target/name)
icon=data/'icons/hicolor/scalable/apps'/(appid+'.svg')
icon.parent.mkdir(parents=True,exist_ok=True)
shutil.copy2(base/(appid+'.svg'),icon)
launcher=data/'applications'/(appid+'.desktop')
launcher.parent.mkdir(parents=True,exist_ok=True)
path=str(target/'main.js').replace('%','%%')
for char in ['\\','"','`','$']:
    path=path.replace(char,'\\'+char)
launcher.write_text((base/(appid+'.desktop.in')).read_text().replace('@MAIN@',path.replace('\\','\\\\')))

# These launchers are available for selection but are never pinned by installation.
for name in ['aphenaris-lock','aphenaris-suspend']:
    shutil.copy2(base.parent.parent/'assets/icons'/(name+'.svg'),icon.parent/(name+'.svg'))
shutil.copy2(base/'actions/suspend.sh',target/'suspend.sh')
shutil.copy2(base/'actions/aphenaris-lock.desktop',launcher.parent/'aphenaris-lock.desktop')
(launcher.parent/'aphenaris-suspend.desktop').write_text(
    (base/'actions/aphenaris-suspend.desktop.in').read_text().replace('@SCRIPT@',path.removesuffix('main.js')+'suspend.sh'))

manager=base.parent.parent/'AppManager'
manager_id='local.aphenaris.AppManager'
for name in ['manager.py','processes.py','MIT-Process-Manager.txt']:
    shutil.copy2(manager/name,target/name)
shutil.copy2(base.parent.parent/'assets/icons'/(manager_id+'.svg'),icon.parent/(manager_id+'.svg'))
(launcher.parent/(manager_id+'.desktop')).write_text(
    (manager/(manager_id+'.desktop.in')).read_text().replace('@MAIN@',path.removesuffix('main.js')+'manager.py'))
kernel=base.parent.parent/'KernelLog'
shutil.copy2(kernel/'kernel_log.py',target/'kernel_log.py')
(launcher.parent/'local.aphenaris.KernelLog.desktop').write_text(
    (kernel/'local.aphenaris.KernelLog.desktop.in').read_text().replace('@MAIN@',path.removesuffix('main.js')+'kernel_log.py'))

docs=base.parent.parent/'Docs'
for file in [docs/'help.py',docs/'LICENSE.txt',docs/'GPL-2.txt',docs/'CC-BY-4.0.txt',*docs.glob('help-*.html')]:
    shutil.copy2(file,target/file.name)
(launcher.parent/'local.aphenaris.Help.desktop').write_text(
    (docs/'local.aphenaris.Help.desktop.in').read_text().replace('@MAIN@',path.removesuffix('main.js')+'help.py'))

# Hide the extra launcher only for accounts with working Control integration.
wizard='local.aphenaris.Installer.desktop'
system=Path('/usr/share/applications')/wizard
override=launcher.parent/wizard
if system.is_file() and (target/'setup_panel.py').is_file() and not os.path.lexists(override):
    content=system.read_text().replace('[Desktop Entry]','[Desktop Entry]\nNoDisplay=true\nX-Aphenaris-Control=true',1)
    with override.open('x') as out:
        out.write(content)
