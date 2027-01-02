# SPDX-License-Identifier: GPL-2.0-or-later
# © 2026 N. Jander
"""Private per-user snapshots. Never execute commands supplied by a snapshot."""
import base64, datetime, fcntl, hashlib, json, os, re, sys, tempfile, uuid
from pathlib import Path
from gi.repository import Gio, GLib

root = Path(GLib.get_user_state_dir())/'aphenaris/profiles'
config = Path(GLib.get_user_config_dir())
data = Path(GLib.get_user_data_dir())
required_files = ('aphenaris/language.json', 'aphenaris-voyager/columns.json',
         'aphenaris-voyager/thumbnail-percent', 'WeckPilotQt/WeckPilot.conf')
optional_files = tuple('aphenaris-voyager/'+name for name in
                       ('sync-profiles.json','folders.json','view.json','pane-ratio'))
files = required_files + optional_files
startup = config/'autostart/weckpilot-qt6.desktop'
commands = ('', 'weckpilot-qt6 --hidden', 'weckpilot-qt6')
icon = re.compile(r'[^/.\x00][^/\x00]*\.(svg|png)')
name = re.compile(r'\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d-\d{6}-[a-f0-9]{8}\.json')
settings = {}


def schemas():
    src = Gio.SettingsSchemaSource.get_default()
    for folder in (Path(__file__).resolve().parent/'schemas',
                   data/'gnome-shell/extensions/ding@rastersoft.com/schemas'):
        if (folder/'gschemas.compiled').exists():
            src = Gio.SettingsSchemaSource.new_from_directory(str(folder), src, False)
    groups = {
        'desktop.interface': 'icon-theme gtk-theme color-scheme accent-color font-name cursor-size cursor-theme clock-format clock-show-date clock-show-seconds clock-show-weekday show-battery-percentage text-scaling-factor',
        'desktop.wm.preferences': 'button-layout num-workspaces',
        'mutter': 'dynamic-workspaces workspaces-only-on-primary',
        'desktop.background': 'picture-uri picture-uri-dark picture-options primary-color secondary-color',
        'desktop.session': 'idle-delay',
        'shell': 'favorite-apps app-picker-layout',
    }
    for ext in ('aphenaris-control','aphenaris-dock','aphenaris-wallpapers','dash-to-dock','ding'):
        groups['shell.extensions.'+ext] = ''
    for suffix, keys in groups.items():
        sid = 'org.gnome.'+suffix
        schema = src.lookup(sid, True)
        if not schema:
            if suffix.endswith('.ding'):
                continue
            raise ValueError(sid)
        obj = Gio.Settings.new_full(schema, None, None)
        selected = set(schema.list_keys()) - {'advance','refresh','saver-preview'}
        if keys:
            selected.intersection_update(keys.split())
        settings[sid] = (obj, schema, selected)


def mode():
    if startup.is_symlink():
        return None
    if not startup.exists():
        return 0
    for i in (1,2):
        if startup.read_bytes() == entry(i):
            return i
    return None


def entry(i):
    return ('[Desktop Entry]\nType=Application\nName=Aphenaris Pulsar\nExec='+commands[i]+'\n').encode()


def paths():
    result = {k:config/k for k in files}
    folder = config/'aphenaris/icons'
    if folder.exists():
        for p in folder.iterdir():
            if icon.fullmatch(p.name):
                result['aphenaris/icons/'+p.name] = p
    for p in [folder, *result.values()]:
        if p.is_symlink() or p.parent.resolve() != p.parent:
            raise ValueError(str(p))
    return result


themes = ('Aphenaris-Local-A','Aphenaris-Local-B')
metadata = ('.aphenaris','index.theme','settings.json')


def theme_paths(theme):
    folder = data/'icons'/theme
    if folder.is_symlink() or folder.resolve()!=folder or (folder/'scalable').is_symlink():
        raise ValueError(theme)
    if folder.exists() and not (folder/'.aphenaris').is_file():
        raise ValueError('unmanaged theme')
    result = {k:folder/k for k in metadata}
    for path in (folder/'scalable').glob('*'):
        if icon.fullmatch(path.name):
            result['scalable/'+path.name] = path
    if any(p.is_symlink() for p in result.values()):
        raise ValueError(theme)
    return result


def theme_plan(saved):
    result = {}
    for theme,items in saved.items():
        if theme not in themes or not items.get('.aphenaris') or not items.get('index.theme'):
            raise ValueError(theme)
        result.update(dict.fromkeys(theme_paths(theme).values()))
        for key,value in items.items():
            if key not in metadata and not (key.startswith('scalable/') and icon.fullmatch(key[9:])):
                raise ValueError(key)
            result[data/'icons'/theme/key] = base64.b64decode(value,validate=True)
    return result


def snapshot():
    values = {}
    for sid,(obj,_,keys) in settings.items():
        values[sid] = {}
        for key in sorted(keys):
            v = obj.get_user_value(key)
            values[sid][key] = v.print_(True) if v is not None else None
    handler = Gio.AppInfo.get_default_for_type('inode/directory', False)
    artwork = {t:{k:base64.b64encode(p.read_bytes()).decode() for k,p in theme_paths(t).items() if p.exists()}
               for t in themes if (data/'icons'/t/'.aphenaris').is_file()}
    return dict(version=1, artwork=artwork, values=values, startup=mode(), folders=handler.get_id() if handler else None,
                files={k:base64.b64encode(p.read_bytes()).decode() if p.exists() else None
                       for k,p in paths().items()})


def write(p, raw):
    if raw is None:
        p.unlink(missing_ok=True)
        return
    p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as tmp:
        try:
            tmp.write(raw)
            tmp.flush()
            os.fsync(tmp.fileno())
            os.replace(tmp.name,p)
        finally:
            Path(tmp.name).unlink(missing_ok=True)


def save(state):
    stamp = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S-%f')
    path = root/(stamp+'-'+uuid.uuid4().hex[:8]+'.json')
    payload = json.dumps(state,sort_keys=True)
    write(path,json.dumps([hashlib.sha256(payload.encode()).hexdigest(),payload]).encode())
    print(path.name,flush=True)


def prepare(state):
    if state['version'] != 1 or not set(required_files) <= state['files'].keys():
        raise ValueError('format')
    out = {k:None for k in paths() if k not in optional_files or k in state['files']}
    for k,v in state['files'].items():
        if k not in files and not (k.startswith('aphenaris/icons/') and icon.fullmatch(k.removeprefix("aphenaris/icons/"))):
            raise ValueError(k)
        out[k] = base64.b64decode(v,validate=True) if v is not None else None
    changes = []
    if not settings.keys()-{'org.gnome.shell.extensions.ding','org.gnome.mutter'} <= state['values'].keys():
        raise ValueError('schemas')
    for sid,items in state['values'].items():
        obj,schema,keys = settings[sid]
        # Older backups predate these optional controls. Keep the current
        # values of keys that were not yet present when the backup was made.
        if sid == 'org.gnome.mutter' and 'workspaces-only-on-primary' not in items:
            keys = keys - {'workspaces-only-on-primary'}
        if sid == 'org.gnome.desktop.wm.preferences' and 'num-workspaces' not in items:
            keys = keys - {'num-workspaces'}
        if sid == 'org.gnome.shell.extensions.aphenaris-control':
            optional = {'workspace-edge-drag','monitor-independent','monitor-pages','monitor-selected','night-enabled','night-start','night-end','night-previous',
                        'widget-side','widget-text','widget-calendar','widget-weather','widget-system','widget-notes',
                        'aphenaris-mission','panel-notifications','active-profile','desktop-profiles','window-tiling',
                        'clipboard-history','clipboard-paused','profile-shortcuts','profile-edge','profile-names'}
            optional.update(f'aphenaris-profile-{i}' for i in range(1,6))
            if keys - items.keys() <= optional:
                keys = keys & items.keys()
        if keys != items.keys():
            raise ValueError(sid)
        for k,text in items.items():
            spec = schema.get_key(k)
            val = None if text is None else GLib.Variant.parse(spec.get_value_type(), text, None, None)
            if val is not None and not spec.range_check(val):
                raise ValueError(k)
            old = obj.get_user_value(k)
            if old != val:
                if not obj.is_writable(k):
                    raise PermissionError(k)
                changes.append((obj,k,val))
    i = state['startup']
    if i not in (None,0,1,2):
        raise ValueError('startup')
    handler = state['folders']
    app = None
    if handler:
        if '/' in handler or not handler.endswith('.desktop'):
            raise ValueError('folders')
        app = Gio.DesktopAppInfo.new(handler)
        if not app:
            raise ValueError(handler)
    return out,changes,i,app,theme_plan(state["artwork"])


def apply(plan):
    out,changes,i,app,artwork = plan
    artwork.update({config/k:v for k,v in out.items()})
    for p,raw in artwork.items():
        if not p.exists() or p.read_bytes()!=raw:
            write(p,raw)
    if i is not None and mode() is not None and mode()!=i:
        write(startup,entry(i) if i else None)
    for obj,_,_ in settings.values():
        obj.delay()
    for obj,k,val in changes:
        if val is None:
            obj.reset(k)
        elif not obj.set_value(k,val):
            raise ValueError(k)
    for obj,_,_ in settings.values():
        obj.apply()
    Gio.Settings.sync()
    if any(obj.get_user_value(k)!=v for obj,k,v in changes):
        raise IOError('GSettings')
    current = Gio.AppInfo.get_default_for_type('inode/directory',False)
    if app and (not current or current.get_id()!=app.get_id()):
        app.set_as_default_for_type('inode/directory')


def main():
    os.umask(0o077)
    root.mkdir(parents=True,exist_ok=True)
    root.chmod(0o700)
    with (root/'.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        schemas()
        old = snapshot()
        if sys.argv[1:] == ['--backup']:
            return save(old)
        if len(sys.argv)!=3 or sys.argv[1]!='--restore' or not name.fullmatch(sys.argv[2]):
            raise ValueError('arguments')
        path = root/sys.argv[2]
        if path.is_symlink() or path.stat().st_uid!=os.getuid():
            raise PermissionError(path)
        digest,payload = json.loads(path.read_bytes())
        if hashlib.sha256(payload.encode()).hexdigest()!=digest:
            raise ValueError('checksum')
        plan = prepare(json.loads(payload))
        save(old)
        # Mark the cutoff in the same atomic write as the restored Qt settings.
        clock = 'WeckPilotQt/WeckPilot.conf'
        raw = plan[0].get(clock)
        if raw:
            raw = re.sub(rb'(?m)^\[AphenarisRecovery\]\r?\ncutoff=\d+\r?\n?', b'', raw)
            plan[0][clock] = raw + b'\n[AphenarisRecovery]\ncutoff=%d\n' % (GLib.get_real_time() // 1000)
        try:
            apply(plan)
        except Exception:
            for obj,_,_ in settings.values():
                obj.revert()
            apply(prepare(old))
            raise


if __name__ == '__main__':
    main()
