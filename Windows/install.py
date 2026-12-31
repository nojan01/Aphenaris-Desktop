"""Install/restore only per-user GTK styles on Debian 13."""
import os,sys,shutil,tempfile,json
from pathlib import Path
from gi.repository import Gio
home=Path.home()
here=Path(__file__).resolve().parent
config=Path(os.environ.get('XDG_CONFIG_HOME',home/'.config'))
base=Path(os.environ.get('XDG_STATE_HOME',home/'.local/state'))/'aphenaris/windows'
wm=Gio.Settings.new('org.gnome.desktop.wm.preferences')
ui=Gio.Settings.new('org.gnome.desktop.interface')
defaults={'color-scheme':'prefer-dark','gtk-theme':'Adwaita-dark'}
key='button-layout'
layout='close,minimize,maximize:'
files={'gtk-3.0/gtk.css':'gtk3.css','gtk-4.0/gtk.css':'gtk4.css','gtk-4.0/gtk-dark.css':'gtk4.css'}
meta=base/'original.json'
def atomic(dst,src):
    dst.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as tmp:
        f=Path(tmp)/'new'
        shutil.copy2(src,f,follow_symlinks=False)
        f.replace(dst)
if sys.argv[1:]==['restore']:
    state=json.loads(meta.read_text())
    for name,style in files.items():
        dest=config/name
        if dest.is_symlink() or not dest.is_file() or dest.read_bytes()!=(here/style).read_bytes():
            raise SystemExit('Geänderte Datei beibehalten: '+str(dest))
    for name in files:
        if name in state['saved']: atomic(config/name,base/name)
        else: (config/name).unlink()
    if wm.get_string(key)==layout: wm.set_string(key,state['layout'])
    for setting,original in state.get('appearance',{}).items():
        if ui.get_string(setting)!=defaults[setting]: continue
        if original is None: ui.reset(setting)
        else: ui.set_string(setting,original)
    meta.rename(base/'restored.json')
elif not sys.argv[1:]:
    if meta.exists():
        print('Fensterdesign bereits eingerichtet. Farbauswahl bleibt erhalten.')
        sys.exit(0)
    base.mkdir(parents=True,exist_ok=True)
    saved=[]
    for name in files:
        dest=config/name
        if dest.is_symlink() or dest.exists():
            if not dest.is_symlink() or 'WhiteSur-' not in os.readlink(dest):
                raise SystemExit('Vorhandene Anpassung beibehalten: '+str(dest))
            atomic(base/name,dest)
            saved.append(name)
    appearance={}
    access=Gio.Settings.new('org.gnome.desktop.a11y.interface')
    if not access.get_boolean('high-contrast'):
        for setting in defaults:
            if ui.is_writable(setting):
                old=ui.get_user_value(setting)
                appearance[setting]=old.unpack() if old is not None else None
    meta.write_text(json.dumps(dict(saved=saved,layout=wm.get_string(key),appearance=appearance)))
    for name,style in files.items(): atomic(config/name,here/style)
    if wm.is_writable(key): wm.set_string(key,layout)
    for setting in appearance:
        if not ui.set_string(setting,defaults[setting]):
            raise SystemExit('Einstellung konnte nicht gespeichert werden: '+setting)
else: raise SystemExit('install.py [restore]')
Gio.Settings.sync()
print(wm.get_string(key),base)
