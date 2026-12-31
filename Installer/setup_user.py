"""Per-user installation and versioned backups for Aphenaris."""
from vel_text import tr
import ding_transfers
import sys, argparse, datetime, fcntl, json, os, shutil, subprocess, tempfile
from pathlib import Path
from gi.repository import Gio, GLib

ROOT=Path(__file__).resolve().parents[1]
HOME=Path.home()
DATA=Path(os.environ.get('XDG_DATA_HOME') or HOME/'.local/share')
STATE=Path(os.environ.get('XDG_STATE_HOME') or HOME/'.local/state')
CONFIG=Path(os.environ.get('XDG_CONFIG_HOME') or HOME/'.config')
BACKUPS=STATE/'aphenaris/installer'
UUID='control@aphenaris.local'
EXT=DATA/'gnome-shell/extensions'/UUID
CURSOR=DATA/'icons/Aphenaris-Cyan'
LINK=HOME/'.icons/Aphenaris-Cyan'
UI='org.gnome.desktop.interface'
SHELL='org.gnome.shell'
FILES={'extension':EXT,'control':DATA/'aphenaris-control'}
for name in ['local.aphenaris.Control','local.aphenaris.AppManager','aphenaris-lock','aphenaris-suspend','local.aphenaris.KernelLog']:
    FILES[name+'.desktop']=DATA/'applications'/(name+'.desktop')
    if not name.endswith('KernelLog'):
        FILES[name+'.svg']=DATA/'icons/hicolor/scalable/apps'/(name+'.svg')
FILES['local.aphenaris.Help.desktop']=DATA/'applications/local.aphenaris.Help.desktop'
LAUNCHER='local.aphenaris.Installer.desktop'
override=DATA/'applications'/LAUNCHER
if not os.path.lexists(override) or (not override.is_symlink() and override.is_file() and
        'X-Aphenaris-Control=true' in override.read_text(errors='replace').splitlines()):
    FILES[LAUNCHER]=override
WINDOWS={'gtk3':CONFIG/'gtk-3.0/gtk.css','gtk4':CONFIG/'gtk-4.0/gtk.css',
         'dark':CONFIG/'gtk-4.0/gtk-dark.css','windows':STATE/'aphenaris/windows'}
POINTER={'cursor':CURSOR,'link':LINK}
MODULES=('dock','panel','orbit','background')
SCHEMA='org.gnome.shell.extensions.aphenaris-control'

def settings(schema):
    if schema!=SCHEMA:
        return Gio.Settings.new(schema)
    source=Gio.SettingsSchemaSource.new_from_directory(str(EXT/'schemas'),Gio.SettingsSchemaSource.get_default(),False)
    return Gio.Settings.new_full(source.lookup(schema,False),None,None)

DING='ding@rastersoft.com'
DING_PACKAGE='gnome-shell-extension-desktop-icons-ng'

DING_LOCAL=EXT.parent/DING
DING_SYSTEM=Path('/usr/share/gnome-shell/extensions')/DING

def ding_present():
    return any((Path(base)/'gnome-shell/extensions'/DING/'metadata.json').is_file()
               for base in (DATA,*GLib.get_system_data_dirs()))

def ding_default():
    shell=settings(SHELL)
    if DING in shell.get_strv('disabled-extensions'):
        return False
    return DING in shell.get_strv('enabled-extensions') or not (EXT.exists() or ding_present())

def ensure_ding():
    if not ding_present():
        result=subprocess.run(['/usr/bin/pkexec','/usr/bin/apt-get','-y','--no-remove','-o','DPkg::Lock::Timeout=90','install',DING_PACKAGE])
        if result.returncode or not ding_present():
            raise SystemExit(tr('DING konnte nicht installiert werden. Prüfe Paketquellen und Freigabe oder wähle Desktop-Symbole ab.'))

        from remove import DING_MARK
        DING_MARK.write_text(DING_PACKAGE)

def set_ding(enabled):
    shell=settings(SHELL)
    for key,add in [('disabled-extensions',not enabled),('enabled-extensions',enabled)]:
        current=list(shell.get_strv(key))
        if (DING in current)==add:
            continue
        if not shell.set_strv(key,current+[DING] if add else [x for x in current if x!=DING]):
            raise RuntimeError(tr('Die GNOME-Einstellungen für Erweiterungen sind gesperrt.'))
    Gio.Settings.sync()

def paths(options):
    return {**FILES,**(WINDOWS if options['windows'] else {}),**(POINTER if options['cursor'] else {})}

def keys(options):
    result={SHELL:['enabled-extensions','disabled-extensions'],UI:['icon-theme'],
            'org.gnome.desktop.background':['picture-uri','picture-uri-dark','picture-options']}
    if options['windows']:
        result[UI]+= ['gtk-theme','color-scheme']
        result['org.gnome.desktop.wm.preferences']=['button-layout']
    if options['cursor']:
        result[UI].append('cursor-theme')
    if options['modules'] is not None:
        result[SCHEMA]=list(MODULES)
    return result

def copy(src,dst):
    if src.is_symlink():
        dst.symlink_to(os.readlink(src))
    elif src.is_dir():
        shutil.copytree(src,dst,symlinks=True)
    else:
        shutil.copy2(src,dst)

def replace(dst,src=None):
    if src is None and not os.path.lexists(dst):
        return
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        new=Path(tmp)/'new'
        if src is not None:
            copy(src,new)
        old=Path(tmp)/'old'
        if os.path.lexists(dst):
            dst.rename(old)
        if src is not None:
            try:
                new.rename(dst)
            except OSError:
                if os.path.lexists(old):
                    old.rename(dst)
                raise

def save(options):
    name=datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S_')
    folder=Path(tempfile.mkdtemp(prefix=name,dir=BACKUPS))
    present=[]
    for key,path in paths(options).items():
        if os.path.lexists(path):
            copy(path,folder/key)
            present.append(key)
    values={}
    for schema,names in keys(options).items():
        if schema==SCHEMA and not (EXT/'schemas/gschemas.compiled').exists():
            values[schema]={key:None for key in names}
            continue
        obj=settings(schema)
        values[schema]={}
        for key in names:
            v=obj.get_user_value(key)
            values[schema][key]=v.unpack() if v is not None else None
    (folder/'snapshot.json').write_text(json.dumps(dict(options=options,present=present,values=values,help_launcher=True,ding_patch=bool(ding_transfers.transform(DING_LOCAL,reverse=True)))))
    print(tr('Sicherung:'),folder,flush=True)
    return folder

def restore(folder):
    meta=json.loads((folder/'snapshot.json').read_text())
    opts=meta['options']
    if 'ding_patch' in meta:
        ding_transfers.configure(DING_LOCAL,meta['ding_patch'],DING_SYSTEM)
    files=paths(opts)
    for name in meta['present']:
        if name not in files or not os.path.lexists(folder/name):
            raise ValueError(tr('Unvollständige Sicherung ')+name)
    # Keep a schema reference while replacing the extension.
    objects={s:settings(s) for s in keys(opts) if s!=SCHEMA or (EXT/'schemas/gschemas.compiled').exists()}
    for name,dest in files.items():
        if name=='local.aphenaris.Help.desktop' and not meta.get('help_launcher'): continue
        replace(dest,folder/name if name in meta['present'] else None)
    for schema,names in reversed(list(keys(opts).items())):
        obj=objects.get(schema)
        if obj is None and not (EXT/'schemas/gschemas.compiled').exists():
            continue
        obj=obj or settings(schema)
        for key in names:
            val=meta['values'][schema][key]
            if schema==SHELL:
                current=list(obj.get_strv(key))
                old=val if val is not None else list(obj.get_default_value(key).unpack())
                managed={UUID}
                if opts.get('ding') is not None:
                    managed.add(DING)
                other=[x for x in current if x not in managed]
                if other!=[x for x in old if x not in managed]:
                    val=other+[x for x in old if x in managed]
                if current==(old if val is None else val):
                    continue
            if val is None:
                obj.reset(key)
            else:
                obj[key]=val
    Gio.Settings.sync()

def compatibility():
    import zipfile
    import re
    try:
        version=subprocess.check_output(['/usr/bin/gnome-shell','--version'],text=True,timeout=8)
        major=re.search(r'\b(\d+)\.',version).group(1)
        with zipfile.ZipFile(ROOT/'Control'/(UUID+'.shell-extension.zip')) as archive:
            supported=json.loads(archive.read('metadata.json'))['shell-version']
        if major in supported:
            return ''
        return tr('Nicht unterstützte GNOME-Version')+' '+major+' · '+tr('Unterstützt')+' '+', '.join(supported)
    except (OSError,ValueError,KeyError,AttributeError,zipfile.BadZipFile,subprocess.SubprocessError):
        return tr('GNOME-Kompatibilität konnte nicht geprüft werden.')


def install(opts):
    problem=compatibility()
    if problem:
        raise RuntimeError(problem)
    if opts['cursor'] and os.path.lexists(LINK) and (not LINK.is_symlink() or LINK.resolve()!=CURSOR.resolve()):
        raise RuntimeError(tr('Vorhandenen Mauszeiger-Ordner beibehalten. Bitte Mauszeiger abwählen.'))
    if opts['windows'] and not (WINDOWS['windows']/'original.json').exists():
        for path in list(WINDOWS.values())[:3]:
            if os.path.lexists(path) and not (path.is_symlink() and 'WhiteSur-' in os.readlink(path)):
                raise RuntimeError(tr('Eigene GTK-Anpassung gefunden. Bitte Fensterdesign abwählen. ')+str(path))
    if opts.get('ding'):
        ensure_ding()
    first=not (EXT/'metadata.json').is_file()
    snapshot=save(opts)
    try:
        cmd=[str(ROOT/'install-desktop.sh')]
        if not opts['windows']:
            cmd.append('--without-windows')
        subprocess.run(cmd,check=True)
        # Explicitly activate the generator once. A migrated previous-theme
        # otherwise looks like a manual theme switch to the background monitor.
        marker=BACKUPS/'icons-migrated'
        repair=(BACKUPS/'migration-complete').exists() and not marker.exists()
        if first or repair:
            ui=settings(UI)
            current=ui['icon-theme']
            source=Gio.SettingsSchemaSource.new_from_directory(str(EXT/'schemas'),Gio.SettingsSchemaSource.get_default(),False)
            dock=Gio.Settings.new_full(source.lookup('org.gnome.shell.extensions.aphenaris-dock',False),None,None)
            missing=not any((DATA/'icons'/('Aphenaris-Local-'+suffix)/'.aphenaris').is_file() for suffix in 'AB')
            if first or (missing and current==dock['previous-theme']):
                Gio.Settings.sync()
                subprocess.run(['/usr/bin/python3',str(EXT/'iconTheme.py'),'--apply'],check=True)
            if repair: marker.touch()
        if opts.get('ding') is not None:
            set_ding(opts['ding'])
        if opts['modules'] is not None:
            control=settings(SCHEMA)
            for name in MODULES:
                control[name]=name in opts['modules']
        if opts['cursor']:
            replace(CURSOR,ROOT/'Cursor/Aphenaris-Cyan')
            LINK.parent.mkdir(exist_ok=True,parents=True)
            if not LINK.is_symlink():
                LINK.symlink_to(CURSOR)
            settings(UI)['cursor-theme']=CURSOR.name
        Gio.Settings.sync()
        ding_transfers.configure(DING_LOCAL, ding_default(), DING_SYSTEM)
    except Exception:
        restore(snapshot)
        print(tr('Vorheriger Stand wiederhergestellt.'))
        raise

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh-profile',action='store_true')
    parser.add_argument('--windows',action='store_true')
    parser.add_argument('--cursor',action='store_true')
    parser.add_argument('--modules',nargs='*',choices=MODULES)
    parser.add_argument('--ding',action=argparse.BooleanOptionalAction,default=None)
    parser.add_argument('--restore')
    parser.add_argument('--remove',nargs='*')
    args=parser.parse_args()
    if os.getuid()==0:
        raise SystemExit(tr('Nur als Desktop-Benutzer ausführen.'))
    if BACKUPS.is_symlink() or BACKUPS.parent.is_symlink():
        raise SystemExit(str(BACKUPS))
    BACKUPS.mkdir(mode=0o700,parents=True,exist_ok=True)
    with (BACKUPS/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        if args.refresh_profile:
            from migrate import migrate
            if migrate(sys.modules[__name__]): return
            if (EXT/'metadata.json').is_file():
                install(dict(modules=None,ding=None,
                    windows=(WINDOWS['windows']/'original.json').is_file(),
                    cursor=LINK.is_symlink() and LINK.resolve()==CURSOR.resolve() and
                        settings(UI)['cursor-theme']==CURSOR.name))
        elif args.remove is not None:
            from remove import remove
            remove(args.remove)
        elif args.restore:
            folder=BACKUPS/args.restore
            if folder.resolve().parent!=BACKUPS.resolve() or folder.is_symlink():
                raise ValueError(tr('Ungültige Sicherung'))
            opts=json.loads((folder/'snapshot.json').read_text())['options']
            current=save(opts)
            try:
                restore(folder)
            except Exception:
                restore(current)
                raise
        else:
            install(vars(args))

if __name__=='__main__':
    main()
