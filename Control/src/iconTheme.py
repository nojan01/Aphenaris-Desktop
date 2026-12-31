"""Build a private local GTK icon theme. Never package the user's icon cache."""
import os, sys, json, shutil, tempfile, fcntl
from contextlib import ExitStack
from pathlib import Path
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gio, GLib, Gtk, GdkPixbuf

base=Path(__file__).resolve().parent
icons=base/'icons'
places={
    'vel-home':'user-home folder-home',
    'vel-folder':'folder inode-directory folder-open folder-remote',
    'vel-drive':'drive-harddisk drive-harddisk-solidstate drive-removable-media media-harddisk',
    'vel-usb':'drive-removable-media-usb drive-harddisk-usb media-flash media-flash-sd-mmc',
    'vel-network':'network-workgroup network-server network-wired folder-network',
    'vel-trash':'user-trash', 'vel-trash-full':'user-trash-full',
    'vel-document':'text-x-generic text-plain application-x-generic application-octet-stream application-msword x-office-document',
    'vel-image':'image-x-generic image-png image-jpeg image-svg+xml image-webp',
    'vel-video':'video-x-generic video-mp4 video-x-matroska',
    'vel-audio':'audio-x-generic audio-mpeg audio-x-wav audio-flac',
    'vel-pdf':'application-pdf',
    'vel-archive':'package-x-generic application-zip application-x-tar application-gzip application-x-7z-compressed application-x-compressed-tar',
    'vel-code':'text-x-script text-x-python application-x-shellscript text-html application-json',
}
# Draw from metadata only. The native settings key preserves existing profiles.
from hashlib import sha256
import re
from functools import lru_cache

motifs = {
    'WebBrowser': 'M20 50H80M50 20C30 35 30 65 50 80C70 65 70 35 50 20M50 20A30 30 0 1 0 50.1 20',
    'Email': 'M19 29H81V72H19ZM20 31L50 55L80 31',
    'TerminalEmulator': 'M25 29L46 50L25 71M49 71H76',
    'Development': 'M34 33L17 50L34 67M66 33L83 50L66 67M57 23L43 77',
    'Chat': 'M33 25H67Q81 25 81 39V54Q81 68 67 68H48L31 79V68Q19 68 19 54V39Q19 25 33 25ZM35 47H36M50 47H51M65 47H66',
    'Audio': 'M39 66V31L72 23V59M39 66A10 8 0 1 1 38.9 65M72 59A10 8 0 1 1 71.9 58',
    'Video': 'M33 21L78 50L33 79Z',
    'System': 'M20 24H80V65H20ZM50 65V77M35 77H65',
    'Settings': 'M21 32H79M21 50H79M21 68H79M37 26V38M64 44V56M46 62V74',
    'Graphics': 'M20 25H80V75H20ZM20 63L38 44L56 62L66 52L80 66M61 37H62',
    'Office': 'M29 19H59L73 33V81H29ZM57 20V35H72M40 49H61M40 62H56',
    'Virtualization': 'M20 34L50 18L80 34V66L50 82L20 66ZM20 34L50 50L80 34M50 50V82',
    'FileManager': 'M18 29H42L51 38H82V73H18ZM18 43H82',
}
@lru_cache(maxsize=1)
def frame():
    return (icons/'logout.svg').read_text().split('<g transform=')[0]

def creative(app,appid):
    categories=set((app.get_categories() or '').split(';'))
    key=next((k for k in motifs if k in categories),None)
    for token,kind in [('virtualbox','Virtualization'),('chatgpt','Chat'),('copilot','Chat'),
                       ('terminal','TerminalEmulator'),('voyager','FileManager'),('evolution','Email')]:
        if token in appid.lower():
            key=kind
            break
    letters=re.findall('[A-Za-z0-9]',app.get_name() or appid) or ['?']
    seed=sha256(appid.encode()).digest()
    accent=('#81ffff','#ffcf78','#ffa4da','#b9acff','#84ffcf')[seed[0]%5]
    body=frame()+f'<circle cx="50" cy="50" r="37" fill="url(#b)" opacity=".18"/>'
    if key:
        body+=f'<path d="{motifs[key]}" transform="translate(2 2) scale(.88)" stroke="url(#a)" stroke-linejoin="round" stroke-linecap="round" stroke-width="7" fill="none"/>'
        body+=f'<circle cx="76" cy="76" r="17" fill="#121331" stroke="{accent}" stroke-width="2"/>'
    x,y,size=(76,83,19) if key else (50,64,39)
    label=''.join(letters[:2]).upper()
    return body+f'<text x="{x}" y="{y}" text-anchor="middle" font-family="DejaVu Sans" font-weight="bold" font-size="{size}" fill="{accent}">{label}</text></svg>'

def render(target, parent, mode, desktop):
    theme=Gtk.IconTheme.new()
    theme.set_custom_theme(parent)
    aliases=json.loads((base/'aliases.json').read_text())
    glass=GdkPixbuf.Pixbuf.new_from_file_at_scale(str(icons/'vel-glass.svg'),192,192,True)
    # Optional per-user artwork stays outside the extension and distribution.
    overrides=Path(GLib.get_user_config_dir())/'aphenaris'/'icons'
    result={}
    def own(name,key):
        shutil.copyfile(icons/(key+'.svg'),target/(name+'.svg'))
        result[name]=key
    for app in Gio.AppInfo.get_all():
        if not app.should_show(): continue
        icon=app.get_icon()
        if not isinstance(icon,Gio.ThemedIcon): continue
        name=icon.get_names()[0]
        if not name or len(os.fsencode(name))>250 or '/' in name or name.endswith('-symbolic') or name in result: continue
        appid=(app.get_id() or name).removesuffix('.desktop')
        keys=[aliases.get(appid.lower()),appid,appid.lower(),name,appid.lower().replace('org.gnome.','gnome-',1)]
        key=next((k for k in keys if k and '/' not in k and (icons/(k+'.svg')).is_file()),None)
        if mode=='native':
            local=overrides/(name+'.svg')
            png=overrides/(name+'.png')
            if local.is_file() or png.is_file():
                source=local if local.is_file() else png
                shutil.copyfile(source,target/source.name)
                result[name]='personal'
            elif key in {'local.aphenaris.Monitor','local.aphenaris.AppManager','logout','restart','shutdown','aphenaris-hibernate',
                       'aphenaris-lock','aphenaris-suspend','weckpilot-qt6'}:
                own(name,key)
            else:
                (target/(name+'.svg')).write_text(creative(app,appid))
                result[name]='creative'
            continue
        if mode != 'adaptive': continue  # Keep the installed icon by default.
        try:
            info=theme.lookup_by_gicon(icon,138,Gtk.IconLookupFlags.FORCE_SIZE)
            if not info:
                own(name,'vel-unknown')
                continue
            pix=info.load_icon()
            canvas=glass.copy()
            w,h=pix.get_width(),pix.get_height()
            scale=138/max(w,h)
            width,height=max(1,round(w*scale)),max(1,round(h*scale))
            x,y=(192-width)//2,(192-height)//2
            pix.composite(canvas,x,y,width,height,x,y,scale,scale,GdkPixbuf.InterpType.BILINEAR,255)
            canvas.savev(str(target/(name+'.png')),'png',[],[])
            result[name]='adaptive'
        except GLib.Error:
            own(name,'vel-unknown')
    if desktop:
        for key,names in places.items():
            for name in names.split():
                (target/(name+'.png')).unlink(missing_ok=True)
                personal=overrides/(name+'.svg')
                if mode=='native' and personal.is_file():
                    shutil.copyfile(personal,target/personal.name)
                    result[name]='personal'
                else:
                    own(name,key)
    return result

from datetime import datetime
import argparse

NAMES = ('Aphenaris-Local-A', 'Aphenaris-Local-B')
HISTORY = Path(GLib.get_user_state_dir())/'aphenaris'/'icon-backups'


def valid_parent(name):
    if not name or name in NAMES or any(c in name for c in '\n\r,;/'):
        raise ValueError('Invalid parent theme')
    return name


def snapshot(folder, parent, mode, desktop):
    if folder is None:
        return dict(parent=valid_parent(parent), mode='original', desktop=desktop)
    if folder.is_symlink() or not (folder/'.aphenaris').is_file():
        raise ValueError('Unmanaged theme')
    metadata=folder/'settings.json'
    if metadata.is_file():
        return json.loads(metadata.read_text())
    # Themes predating the backup feature did not record their generation mode.
    files=folder/'scalable'
    return dict(parent=valid_parent((folder/'.aphenaris').read_text().strip()),
                mode=mode if mode in ('adaptive','native') else ('native' if any(b'<text ' in f.read_bytes() for f in files.glob('*.svg')) else 'adaptive'),
                desktop=(files/'folder.svg').exists())


def backup(folder, state):
    HISTORY.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=HISTORY) as temp:
        staging=Path(temp)/'snapshot'
        staging.mkdir()
        if folder:
            shutil.copytree(folder/'scalable',staging/'scalable')
        (staging/'settings.json').write_text(json.dumps(state))
        stamp=datetime.now().astimezone().strftime('%Y-%m-%d_%H-%M-%S.%f%z')
        dest=HISTORY/stamp
        while dest.exists():
            dest=HISTORY/(stamp+'-'+os.urandom(3).hex())
        staging.rename(dest)


def history_entry(name):
    if not re.fullmatch(r'[0-9]{4}-[0-9]{2}-[0-9]{2}_[0-9-]{8}\.[0-9]{6}[+-][0-9]{4}(-[a-f0-9]+)?',name):
        raise ValueError('Invalid backup ID')
    path=HISTORY/name
    if path.is_symlink() or not (path/'settings.json').is_file():
        raise ValueError('Missing backup')
    return path


def main():
    import select
    parser=argparse.ArgumentParser()
    parser.add_argument('--watch-parent',action='store_true')
    parser.add_argument('--apply',action='store_true')
    parser.add_argument('--force',action='store_true')
    group=parser.add_mutually_exclusive_group()
    group.add_argument('--restore')
    group.add_argument('--original',action='store_true')
    args=parser.parse_args()
    def cancelled():
        return args.watch_parent and bool(select.select([0],[],[],0)[0])
    os.umask(0o077)
    root=Path(GLib.get_user_data_dir())/'icons'
    if cancelled(): return
    root.mkdir(exist_ok=True,parents=True)
    # Share a stable directory inode with Installer/remove.py. No lock file
    # can be recreated by a queued worker after uninstall.
    with ExitStack() as stack:
        lock = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
        stack.callback(os.close, lock)
        fcntl.flock(lock, fcntl.LOCK_EX)
        if cancelled() or not (base/'iconTheme.py').is_file(): return
        source=Gio.SettingsSchemaSource.new_from_directory(str(base/'schemas'),Gio.SettingsSchemaSource.get_default(),False)
        settings=Gio.Settings.new_full(source.lookup('org.gnome.shell.extensions.aphenaris-dock',False),None,None)
        ui=Gio.Settings.new('org.gnome.desktop.interface')
        current=ui.get_string('icon-theme')
        active=root/current if current in NAMES else None
        mode=settings.get_string('icon-mode')
        if not settings.get_user_value('icon-mode') and not settings.get_boolean('native-icons'): mode='original'
        desktop=settings.get_boolean('desktop-icons')
        before=snapshot(active,current,mode,desktop)
        parent=valid_parent(before['parent'])
        entry=history_entry(args.restore) if args.restore else None
        if entry:
            saved=json.loads((entry/'settings.json').read_text())
            mode,desktop,parent=saved['mode'],saved['desktop'],valid_parent(saved['parent'])
            if mode not in ('original','adaptive','native') or type(desktop) is not bool:
                raise ValueError('Invalid settings')
        elif args.original:
            mode='original'
        if mode=='original':
            if active:
                backup(active,before)
            if args.original or entry:
                settings.set_string('icon-mode','original')
                settings.set_string('previous-theme',parent)
                settings.set_boolean('desktop-icons',desktop)
            if cancelled(): return
            ui.set_string('icon-theme',parent)
            Gio.Settings.sync()
            return
        if not active and not (args.apply or entry or args.force) and settings.get_user_value('previous-theme') is not None:
            return
        dest=NAMES[1] if current==NAMES[0] else NAMES[0]
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            stage=Path(tmp)/'theme'
            target=stage/'scalable'
            target.mkdir(parents=True)
            state=dict(parent=parent,mode=mode,desktop=desktop)
            if entry:
                shutil.copytree(entry/'scalable',target,dirs_exist_ok=True)
                state['restored']=args.restore
            else:
                render(target,parent,mode,desktop)
                # Keep restored artwork during app discovery, until explicit regeneration.
                if active and not args.force and before.get('restored') and mode==before['mode'] and desktop==before['desktop']:
                    state['restored']=before['restored']
                    for file in list(target.iterdir()):
                        for suffix in ('.png','.svg'):
                            original=active/'scalable'/(file.stem+suffix)
                            if original.is_file():
                                file.unlink()
                                shutil.copyfile(original,target/original.name)
                                break
            (stage/'index.theme').write_text(f'[Icon Theme]\nName={dest}\nInherits={parent},hicolor\nDirectories=scalable\n\n[scalable]\nSize=64\nType=Scalable\nMinSize=8\nMaxSize=512\n')
            (stage/'.aphenaris').write_text(parent)
            (stage/'settings.json').write_text(json.dumps(state))
            if active and not (args.force or entry) and state==before:
                old=active/'scalable'
                if old.is_dir() and {p.name for p in target.iterdir()}=={p.name for p in old.iterdir()} and all(p.read_bytes()==(old/p.name).read_bytes() for p in target.iterdir()):
                    return
            if cancelled(): return
            path=root/dest
            if path.exists() and (path.is_symlink() or not (path/'.aphenaris').is_file()):
                raise ValueError('Unmanaged theme')
            if ui.get_string('icon-theme')!=current:
                raise RuntimeError('Theme changed during generation')
            backup(active,before)
            if cancelled(): return
            if path.exists():
                path.rename(Path(tmp)/'old')
            stage.rename(path)
            settings.set_string('previous-theme',parent)
            if entry:
                settings.set_string('icon-mode',mode)
                settings.set_boolean('desktop-icons',desktop)
            ui.set_string('icon-theme',dest)
            Gio.Settings.sync()


if __name__=='__main__': main()
