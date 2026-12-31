"""Only offer the fixed Debian packages shipped with the installed assistant."""
from vel_text import tr
from pathlib import Path
import subprocess

SYSTEM=Path('/usr/share/aphenaris-installer')
PARTS={
    'monitor':(tr('Aphenaris Systemmonitor'),'aphenaris-monitor','0.1.5','Monitor'),
    'voyager':(tr('Dateimanager Aphenaris Voyager'),'aphenaris-voyager','0.4.20','Voyager'),
    'pulsar':(tr('Wecker Aphenaris Pulsar'),'weckpilot-qt6','0.5.4','Pulsar'),
    'gdm':(tr('Anmeldung und Benutzerbilder'),'aphenaris-gdm','1.0.7','Login'),
    'boot':(tr('Bootmenü und Ladebildschirm'),'aphenaris-boot','1.0.11','Boot'),
}

def archive(key):
    _,name,version,folder=PARTS[key]
    arch='amd64' if key=='pulsar' else 'all'
    return SYSTEM/folder/f'{name}_{version}_{arch}.deb'

def status(key):
    _,name,version,_=PARTS[key]
    if key=='pulsar' and subprocess.check_output(['/usr/bin/dpkg','--print-architecture'],text=True).strip()!='amd64':
        return tr('Nur für 64-Bit-PCs (amd64)'),False
    p=subprocess.run(['/usr/bin/dpkg-query','-W','-f=${Status} ${Version}',name],capture_output=True,text=True)
    old=p.stdout.removeprefix('install ok installed ').strip() if p.stdout.startswith('install ok installed ') else ''
    if old and subprocess.run(['/usr/bin/dpkg','--compare-versions',old,'ge',version]).returncode==0:
        return tr('Bereits installiert · ')+old,False
    if not archive(key).is_file():
        return tr('Verfügbar nach Installation des Assistenten als Debian-Paket'),False
    if key=='boot' and not Path('/boot/grub').is_dir():
        return tr('Kein GRUB-Verzeichnis gefunden'),False
    return (tr('Update von {old} auf {version}').format(old=old,version=version) if old else 'Version '+version),True

def command(keys):
    if not keys or not all(status(key)[1] for key in keys):
        raise ValueError(tr('Bitte die Paketauswahl erneut prüfen.'))
    return ['/usr/bin/pkexec','/usr/bin/apt-get','-y','--no-remove','-o','DPkg::Lock::Timeout=90','install',*[str(archive(k)) for k in keys]]
