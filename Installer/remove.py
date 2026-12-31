"""Remove only known Aphenaris components. Never traverse the desktop folder."""
from pathlib import Path
import json, os, re, shutil, subprocess, tempfile, fcntl
from contextlib import ExitStack
from gi.repository import Gio
from vel_text import tr
import setup_user as s

CACHE=Path(os.environ.get('XDG_CACHE_HOME') or s.HOME/'.cache')/'aphenaris/wallpapers'
THEMES=('Aphenaris-Local-A','Aphenaris-Local-B')
MONITOR_MARK=s.BACKUPS/'monitor-installed'
PULSAR_MARK=s.BACKUPS/'pulsar-installed'
VOYAGER_MARK=s.BACKUPS/'voyager-installed'
DING_MARK=s.BACKUPS/'ding-installed'
SYSTEM=('aphenaris-boot','aphenaris-gdm','aphenaris-installer')
WM='org.gnome.desktop.wm.preferences'
BG='org.gnome.desktop.background'

VOYAGER_ID='local.aphenaris.Voyager.desktop'
FOLDER_TYPE='inode/directory'
DEFAULT_MARK=s.BACKUPS/'previous-folder-handler'

def desktop_app(name):
    try: return Gio.DesktopAppInfo.new(name)
    except TypeError: return None

def folder_handler():
    app=Gio.AppInfo.get_default_for_type(FOLDER_TYPE,False)
    return app.get_id() if app else ''

def use_voyager():
    app=desktop_app(VOYAGER_ID)
    if not app:
        raise OSError(tr('Voyager wurde nicht gefunden.'))
    old=folder_handler()
    if old==VOYAGER_ID:
        return
    s.BACKUPS.mkdir(mode=0o700,parents=True,exist_ok=True)
    if DEFAULT_MARK.is_symlink():
        raise OSError(str(DEFAULT_MARK))
    DEFAULT_MARK.write_text(old or '')
    app.set_as_default_for_type(FOLDER_TYPE)
    if folder_handler()!=VOYAGER_ID:
        raise OSError(tr('Der Standard-Dateimanager konnte nicht geändert werden.'))

def forget_voyager(path):
    """Prune the removed handler without changing other MIME choices."""
    if path.parent.is_symlink() or path.is_symlink() or not path.is_file():
        return
    original=path.read_bytes()
    lines=[]
    active=False
    for line in original.splitlines(keepends=True):
        if line.strip().startswith(b'['):
            active=line.strip() in (b'[Default Applications]',b'[Added Associations]')
        key,sep,value=line.partition(b'=')
        if active and sep and key.strip()==FOLDER_TYPE.encode():
            ids=[v.strip() for v in value.strip().split(b';') if v.strip()]
            if VOYAGER_ID.encode() in ids:
                ids=[v for v in ids if v!=VOYAGER_ID.encode()]
                if not ids: continue
                line=key+sep+b';'.join(ids)+b';\n'
        lines.append(line)
    updated=b''.join(lines)
    if updated!=original:
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            stage=Path(tmp)/'mimeapps.list'
            stage.write_bytes(updated)
            shutil.copymode(path,stage)
            if path.is_symlink() or path.read_bytes()!=original:
                raise OSError(str(path))
            stage.replace(path)


def restore_folder_handler(was_default,removed):
    if DEFAULT_MARK.is_file() and not DEFAULT_MARK.is_symlink():
        if was_default and (removed or folder_handler()==VOYAGER_ID):
            old=DEFAULT_MARK.read_text().strip()
            app=desktop_app(old) if old else None
            if app:
                app.set_as_default_for_type(FOLDER_TYPE)
            else:
                voyager=desktop_app(VOYAGER_ID)
                if voyager:
                    voyager.remove_supports_type(FOLDER_TYPE)
        if removed:
            forget_voyager(s.CONFIG/'mimeapps.list')
        DEFAULT_MARK.unlink()

def packages():
    candidates=list(SYSTEM)
    if MONITOR_MARK.is_file() and not MONITOR_MARK.is_symlink() and MONITOR_MARK.read_text().strip()=='aphenaris-monitor':
        candidates.insert(0,'aphenaris-monitor')
    if PULSAR_MARK.is_file() and not PULSAR_MARK.is_symlink() and PULSAR_MARK.read_text().strip()=='weckpilot-qt6':
        candidates.insert(0,'weckpilot-qt6')
    if VOYAGER_MARK.is_file() and not VOYAGER_MARK.is_symlink() and VOYAGER_MARK.read_text().strip()=='aphenaris-voyager':
        candidates.insert(0,'aphenaris-voyager')
    if DING_MARK.is_file() and not DING_MARK.is_symlink() and DING_MARK.read_text().strip()==s.DING_PACKAGE:
        candidates.insert(0,s.DING_PACKAGE)
    result=[]
    for name in candidates:
        info=subprocess.run(['/usr/bin/dpkg-query','-W','-f=${db:Status-Status}',name],capture_output=True,text=True)
        if info.stdout in ('installed','config-files'):
            result.append(name)
    return result

def snapshots():
    folders = [p for p in s.BACKUPS.glob('*') if not p.is_symlink()
            and re.fullmatch(r'\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d_[a-z0-9_]{8}',p.name)
            and (p/'snapshot.json').is_file()]
    return sorted(folders, key=lambda p: (p.name[:19], (p/'snapshot.json').stat().st_mtime_ns))

def empty(path):
    if path.is_dir() and not path.is_symlink() and not any(path.iterdir()):
        path.rmdir()

def cleanup_cache():
    icons=s.DATA/'icons'
    for name in THEMES:
        folder=icons/name
        if folder.is_symlink() or not (folder/'.aphenaris').is_file():
            continue
        if not (folder/'index.theme').is_file() or 'Name='+name not in (folder/'index.theme').read_text().splitlines():
            continue
        shutil.rmtree(folder)
    (icons/'.aphenaris.lock').unlink(missing_ok=True)
    if CACHE.is_symlink() or CACHE.parent.is_symlink() or not CACHE.exists():
        return
    for folder in CACHE.iterdir():
        if folder.is_symlink() or not folder.is_dir():
            continue
        match=re.fullmatch(r'(\d+x\d+)-[a-f0-9]{32}',folder.name)
        if match:
            for wallpaper in ['Aurora','Deep-Space','Orbital','Eclipse','Polarnacht','Nebula-V2']:
                (folder/(wallpaper+'-'+match[1]+'.png')).unlink(missing_ok=True)
            empty(folder)
    (CACHE/'.lock').unlink(missing_ok=True)
    empty(CACHE)
    empty(CACHE.parent)

def previous(history,schema,key,default=None):
    for meta in history:
        if key in meta['values'].get(schema,{}):
            return meta['values'][schema][key]
    return default

def assign(obj,key,value):
    if value is None:
        obj.reset(key)
    else:
        obj[key]=value

def disable(history,owned):
    shell=s.settings(s.SHELL)
    prior=next((m for m in history if m['options'].get('ding') is not None),None)
    for key in ['enabled-extensions','disabled-extensions']:
        current=list(shell.get_strv(key))
        wanted=[v for v in current if v!=s.UUID]
        if prior or owned:
            old=prior['values'][s.SHELL][key] if prior else None
            wanted=[v for v in wanted if v!=s.DING]
            if not owned and s.DING in (old if old is not None else shell.get_default_value(key).unpack()):
                wanted.append(s.DING)
        if wanted!=current and not shell.set_strv(key,wanted):
            raise RuntimeError(key)
    favorites=list(shell.get_strv('favorite-apps'))
    filtered=[x for x in favorites if x not in s.FILES]
    if favorites!=filtered:shell.set_strv('favorite-apps',filtered)
    Gio.Settings.sync()

def remove(packages_requested):
    if packages()!=packages_requested:
        raise SystemExit(tr('Paketbestand geändert. Bitte Assistent neu starten.'))
    folders=snapshots()
    history=[json.loads((p/'snapshot.json').read_text()) for p in folders]
    win=s.WINDOWS['windows']
    original=win/'original.json'
    if win.is_symlink():
        raise SystemExit(str(win))
    styles={key:(s.ROOT/'Windows'/src).read_bytes() for key,src in
            [('gtk3','gtk3.css'),('gtk4','gtk4.css'),('dark','gtk4.css')]}
    state=json.loads(original.read_text()) if original.is_file() else {}
    for key,content in styles.items():
        path=s.WINDOWS[key]
        if state and os.path.lexists(path) and (path.is_symlink() or path.read_bytes()!=content):
            raise SystemExit(tr('Geänderte GTK-Datei zuerst sichern und verschieben: ')+str(path))
    for relative in state.get('saved',[]):
        if relative not in ('gtk-3.0/gtk.css','gtk-4.0/gtk.css','gtk-4.0/gtk-dark.css') or not os.path.lexists(win/relative):
            raise SystemExit(tr('Unvollständige Sicherung ')+str(win))
    # Resolve before dpkg can remove the application running this code.
    ui=s.settings(s.UI)
    was_default=folder_handler()==VOYAGER_ID
    if packages_requested:
        # Fixed names only. dpkg refuses to remove installed reverse dependencies.
        result=subprocess.run(['/usr/bin/pkexec','/usr/bin/dpkg','--purge',*packages_requested])
        if result.returncode:
            raise SystemExit(tr('Paketentfernung abgebrochen oder unvollständig. Benutzerdateien wurden beibehalten.'))
    if 'weckpilot-qt6' in packages_requested:
        startup=s.CONFIG/'autostart/weckpilot-qt6.desktop'
        prefix=b'[Desktop Entry]\nType=Application\nName=Aphenaris Pulsar\nExec=weckpilot-qt6'
        if (not startup.parent.is_symlink() and not startup.is_symlink()
                and startup.is_file() and startup.read_bytes() in (prefix+b'\n',prefix+b' --hidden\n')):
            startup.unlink()
    s.ding_transfers.configure(s.DING_LOCAL,False)
    restore_folder_handler(was_default,'aphenaris-voyager' in packages_requested)
    disable(history,s.DING_PACKAGE in packages_requested)
    bg=s.settings(BG)
    for key in ['picture-uri','picture-uri-dark']:
        if bg.get_string(key).startswith((CACHE.as_uri()+'/',s.EXT.as_uri()+'/')):
            assign(bg,key,previous(history,BG,key))
    if state:
        for key in styles:
            path=s.WINDOWS[key]
            relative=str(path.relative_to(s.CONFIG))
            s.replace(path,win/relative if relative in state.get('saved',[]) else None)
        wm=s.settings(WM)
        if wm.get_string('button-layout')=='close,minimize,maximize:':
            assign(wm,'button-layout',state['layout'])
        for key,installed in [('gtk-theme','Adwaita-dark'),('color-scheme','prefer-dark')]:
            if key in state.get('appearance',{}) and ui.get_string(key)==installed:
                assign(ui,key,state['appearance'][key])
        for relative in state.get('saved',[]):
            (win/relative).unlink(missing_ok=True)
            empty((win/relative).parent)
        original.unlink()
        empty(win)
    cursor=next(((folder,meta) for folder,meta in zip(folders,history) if meta['options'].get('cursor')),None)
    if cursor:
        folder,meta=cursor
        if ui.get_string('cursor-theme')==s.CURSOR.name:
            assign(ui,'cursor-theme',previous(history,s.UI,'cursor-theme'))
        if s.LINK.is_symlink() and s.LINK.resolve()==s.CURSOR.resolve():
            s.replace(s.LINK,folder/'link' if 'link' in meta['present'] else None)
        if not s.CURSOR.is_symlink() and (s.CURSOR/'index.theme').exists():
            s.replace(s.CURSOR,folder/'cursor' if 'cursor' in meta['present'] else None)
    Gio.Settings.sync()
    # Wait for the current generator before restoring the theme and
    # removing the helper. Queued workers check for it under the same lock.
    icons = s.DATA/'icons'
    icons.mkdir(parents=True, exist_ok=True)
    with ExitStack() as stack:
        lock = os.open(icons, os.O_RDONLY | os.O_DIRECTORY)
        stack.callback(os.close, lock)
        fcntl.flock(lock, fcntl.LOCK_EX)
        theme=ui.get_string('icon-theme')
        parent=previous(history,s.UI,'icon-theme')
        if theme in THEMES and (s.DATA/'icons'/theme/'.aphenaris').is_file():
            parent=(s.DATA/'icons'/theme/'.aphenaris').read_text().strip() or parent
        if parent in THEMES:parent=None
        if theme in THEMES:assign(ui,'icon-theme',parent)
        Gio.Settings.sync()
        for key,path in s.FILES.items():
            if key=='extension' and not (path/'metadata.json').is_file(): continue
            if key=='control' and not (path/'main.js').is_file(): continue
            if key.endswith('.desktop') and path.is_file() and 'aphenaris' not in path.read_text().lower() and key!='aphenaris-lock.desktop':
                continue
            if folders and key in history[0]['present'] and 'extension' not in history[0]['present'] and (folders[0]/key).exists():
                s.replace(path,folders[0]/key)
            else:
                s.replace(path)
        for name in ['aphenaris-control','aphenaris-dock','aphenaris-wallpapers']:
            subprocess.run(['/usr/bin/dconf','reset','-f','/org/gnome/shell/extensions/'+name+'/'],check=True)
        cleanup_cache()
    for folder in folders:
        shutil.rmtree(folder)
    langdir=s.CONFIG/'aphenaris'
    if not langdir.is_symlink():
        (langdir/'language.json').unlink(missing_ok=True)
        empty(langdir)
    PULSAR_MARK.unlink(missing_ok=True)
    VOYAGER_MARK.unlink(missing_ok=True)
    DING_MARK.unlink(missing_ok=True)
    (s.BACKUPS/'.lock').unlink(missing_ok=True)
    empty(s.BACKUPS)
    empty(s.BACKUPS.parent)
