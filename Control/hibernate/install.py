"""Install the optional per-user launcher only on machines offering hibernation."""
from pathlib import Path
from gi.repository import Gio, GLib
import shutil, subprocess, tempfile
base=Path(__file__).resolve().parent
data=Path(GLib.get_user_data_dir())
schema=data/'gnome-shell/extensions/control@aphenaris.local/schemas'
source=Gio.SettingsSchemaSource.new_from_directory(str(schema),Gio.SettingsSchemaSource.get_default(),False)
dock=Gio.Settings.new_full(source.lookup('org.gnome.shell.extensions.aphenaris-dock',False),None,None)
shell=Gio.Settings.new('org.gnome.shell')
app='aphenaris-hibernate.desktop'
status=subprocess.check_output(['busctl','--system','call','org.freedesktop.login1','/org/freedesktop/login1','org.freedesktop.login1.Manager','CanHibernate'],text=True).strip()
if status not in ('s "yes"','s "challenge"'): raise SystemExit('Ruhezustand nicht verfügbar')
for tool in ['zenity','systemctl','busctl']:
    if not shutil.which(tool): raise SystemExit(tool+' fehlt')
state=Path(GLib.get_user_state_dir())/'aphenaris'
state.mkdir(parents=True,exist_ok=True)
backup=Path(tempfile.mkdtemp(prefix='before-hibernate-',dir=state))
script=data/'aphenaris-control/hibernate.sh'
icon=data/'icons/hicolor/scalable/apps/aphenaris-hibernate.svg'
launcher=data/'applications'/app
for dest in (script,icon,launcher):
    dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists(): shutil.copy2(dest,backup/dest.name)
shutil.copy2(base/'hibernate.sh',script)
shutil.copy2(base.parent.parent/'assets/icons'/icon.name,icon)
shutil.copy2(icon,schema.parent/"icons"/icon.name)
subprocess.run(["/usr/bin/python3",schema.parent/"iconTheme.py"],check=True)
launcher.write_text((base/(app+'.in')).read_text().replace('@SCRIPT@',str(script)))
subprocess.run(['desktop-file-validate',launcher],check=True)
for settings,key in [(dock,'dock-order'),(shell,'favorite-apps')]:
    ids=settings.get_strv(key)
    (backup/key).write_text(settings.get_value(key).print_(True))
    if app not in ids and (key!='dock-order' or ids):
        pos=ids.index('neustart.desktop') if 'neustart.desktop' in ids else len(ids)
        ids.insert(pos,app)
        if not settings.set_strv(key,ids): raise RuntimeError(key)
Gio.Settings.sync()
print(backup)
