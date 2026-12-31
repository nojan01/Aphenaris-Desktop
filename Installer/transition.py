# SPDX-License-Identifier: GPL-2.0-or-later
"""One-time bridge for the signed 0.6.x updater. No network or root scripts."""
import os, shutil, subprocess as sp, sys, tempfile
from pathlib import Path
from gi.repository import GLib
base=Path(__file__).resolve().parent
de=next((x for x in GLib.get_language_names() if x in ('de','en')),'en')=='de'

def installed(name):
    result=sp.run(['dpkg-query','-W','-f=${db:Status-Status}',name],capture_output=True,text=True)
    return result.stdout=='installed'

def plan(folder):
    main=folder/'aphenaris-installer_1.0.0~rc1_all.deb'
    shutil.copyfile(base/main.name,main)
    sp.run(['dpkg-deb','-x',main,folder],check=True)
    paths=[main]
    old={'velunaris-installer'}
    for deb in (folder/'usr/share/aphenaris-installer').rglob('*.deb'):
        name=deb.name.split('_')[0]
        before=name.replace('aphenaris-','velunaris-')
        if installed(before):
            paths.append(deb)
            if name!=before:old.add(before)
    args=['--no-install-recommends','install',*map(str,paths)]
    output=sp.check_output(['/usr/bin/apt-get','-s',*args],env=dict(os.environ,LC_ALL='C'),text=True)
    removed={line.split()[1] for line in output.splitlines() if line.startswith('Remv ')}
    if removed!=old:raise RuntimeError('APT '+str(removed))
    return args,sorted(old)

def main():
    if os.getuid()==0:raise SystemExit(1)
    if '--check' in sys.argv:print(1);return
    with tempfile.TemporaryDirectory() as d:
        args,old=plan(Path(d))
        if '--simulate' in sys.argv:
            print(old)
            return
        text=('Diese Pakete durch Aphenaris ersetzen und das persönliche Profil übernehmen?'
              if de else 'Replace these packages with Aphenaris and migrate your desktop profile?')
        text+='\n\n'+'\n'.join(old)
        if installed('weckpilot-qt6'):text+='\n+ Pulsar'
        if 'velunaris-boot' in old:
            text+='\n\n'+('GRUB und initramfs werden neu erstellt. Stromversorgung sicherstellen.' if de else 'GRUB and initramfs will be rebuilt. Keep power connected.')
        if sp.call(['zenity','--question','--default-cancel','--title=Aphenaris','--text='+text]):
            raise SystemExit(1)
        sp.run(['/usr/bin/pkexec','/usr/bin/apt-get','-y',*args],cwd='/',check=True)
    sp.run(['/usr/bin/python3','/usr/share/aphenaris-installer/Installer/setup_user.py','--refresh-profile'],check=True)
    sp.call(['zenity','--info','--title=Aphenaris','--text='+('Migration abgeschlossen. Bitte neu anmelden.' if de else 'Migration complete. Sign out and back in.')])

if __name__=='__main__':
    try:main()
    except Exception as error:
        print(error,file=sys.stderr)
        sp.call(['zenity','--error','--title=Aphenaris','--text='+('Migration nicht abgeschlossen. Bitte den Aphenaris-Assistenten öffnen.' if de else 'Migration incomplete. Please open Aphenaris Setup.')])
        raise
