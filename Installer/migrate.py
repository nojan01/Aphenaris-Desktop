# SPDX-License-Identifier: GPL-2.0-or-later
"""One-time, local profile migration. Never copy signing material."""
import os, shutil, subprocess
from gi.repository import Gio

def brand(s):
    return s.replace('velunaris','aphenaris').replace('Velunaris','Aphenaris')

def migrate(s):
    old=s.EXT.parent/'control@velunaris.local'
    done=s.BACKUPS/'migration-complete'
    if done.exists() or not (old/'metadata.json').is_file():
        return False
    backup=s.BACKUPS/'legacy'
    backup.mkdir(mode=0o700,exist_ok=True)
    def transfer(src,dst):
        if src.is_file() and not src.is_symlink() and not os.path.lexists(dst):
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(src,dst)
    for folder in ('velunaris','velunaris-voyager'):
        src=s.CONFIG/folder
        for name in ('language.json','columns.json','thumbnail-percent'):
            transfer(src/name,s.CONFIG/brand(folder)/name)
    for icon in (s.CONFIG/'velunaris/icons').glob('*'):
        if icon.suffix in ('.png','.svg'):
            transfer(icon,s.CONFIG/'aphenaris/icons'/brand(icon.name))
    windows=s.STATE/'velunaris/windows'
    if (windows/'original.json').exists() and not s.WINDOWS['windows'].exists():
        shutil.copytree(windows,s.WINDOWS['windows'],symlinks=True)
    for name in ('previous-folder-handler','pulsar-installed','voyager-installed','ding-installed'):
        src=s.STATE/'velunaris/installer'/name
        dst=s.BACKUPS/name
        if src.is_file() and not os.path.lexists(dst):
            dst.write_text(brand(src.read_text()))
    for suffix in ('control','dock','wallpapers'):
        path='/org/gnome/shell/extensions/velunaris-'+suffix+'/'
        def dump(key):
            return subprocess.check_output(['dconf','dump',key],text=True)
        data=dump(path)
        if data and not dump(brand(path)):
            (backup/(suffix+'.ini')).write_text(data)
            subprocess.run(['dconf','load',brand(path)],input=brand(data),text=True,check=True)
    ui=s.settings(s.UI)
    shell=s.settings(s.SHELL)
    prior=ui['icon-theme']
    if prior in ('Velunaris-Local-A','Velunaris-Local-B'):
        marker=s.DATA/'icons'/prior/'.velunaris'
        if marker.is_file(): ui['icon-theme']=marker.read_text().strip() or 'Adwaita'
    try:
        s.install(dict(modules=None,ding=None,windows=(windows/'original.json').exists(),
                       cursor=ui['cursor-theme']=='Velunaris-Cyan'))
    except Exception:
        ui['icon-theme']=prior
        Gio.Settings.sync()
        raise
    for key in ('enabled-extensions','disabled-extensions'):
        shell[key]=[v for v in shell[key] if v!=old.name]
    shell['favorite-apps']=[brand(v) for v in shell['favorite-apps']]
    Gio.Settings.sync()
    for path in [s.CONFIG/'mimeapps.list',s.DATA/'applications/mimeapps.list',s.CONFIG/'autostart/weckpilot-qt6.desktop']:
        if path.is_file() and not path.is_symlink():
            text=path.read_text()
            updated=text.replace('local.velunaris.Voyager.desktop','local.aphenaris.Voyager.desktop').replace('Name=Velunaris Pulsar','Name=Aphenaris Pulsar')
            if text!=updated:
                transfer(path,backup/(path.parent.name+'-'+path.name))
                path.write_text(updated)
    apps=s.DATA/'applications'
    for name in ('local.velunaris.Control','local.velunaris.Help','local.velunaris.AppManager','local.velunaris.KernelLog','local.velunaris.Installer','velunaris-lock','velunaris-suspend','velunaris-hibernate'):
        src=apps/(name+'.desktop')
        if src.is_file() and not src.is_symlink() and 'velunaris' in src.read_text().lower():
            if name=='velunaris-hibernate':
                dst=apps/(brand(name)+'.desktop')
                if not dst.exists():
                    dst.write_text(brand(src.read_text()))
                    transfer(s.DATA/'velunaris-control/hibernate.sh',s.DATA/'aphenaris-control/hibernate.sh')
            if not (backup/src.name).exists(): shutil.move(src,backup/src.name)
    if not (backup/old.name).exists(): shutil.move(old,backup/old.name)
    done.touch()
    return True
