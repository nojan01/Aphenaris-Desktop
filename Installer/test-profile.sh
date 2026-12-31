#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
export tmp
trap 'rm -rf "$tmp"' EXIT
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/run XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_STATE_HOME=$tmp/state XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=dconf
mkdir -pm700 "$XDG_RUNTIME_DIR" "$tmp/data/applications"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
dbus-run-session -- bash -eu <<'SESSION'
echo original >"$tmp/data/applications/local.aphenaris.Control.desktop"
gsettings set org.gnome.shell enabled-extensions "['other@test']"
mkdir -p "$XDG_DATA_HOME/gnome-shell/extensions/ding@rastersoft.com"
echo '{}' > "$XDG_DATA_HOME/gnome-shell/extensions/ding@rastersoft.com/metadata.json"
gsettings set org.gnome.shell disabled-extensions "['ding@rastersoft.com']"
python3 setup_user.py --ding --windows --cursor --modules dock orbit
b=$(basename "$tmp/state/aphenaris/installer/"2*)
python3 setup_user.py --refresh-profile
python3 - <<'PY'
import setup_user as s
assert s.settings(s.SCHEMA)['panel']==False
assert s.settings(s.SCHEMA)['dock']
assert s.LINK.is_symlink() and s.LINK.resolve()==s.CURSOR
assert s.settings(s.UI)['cursor-theme']=='Aphenaris-Cyan'
assert s.UUID in s.settings(s.SHELL)['enabled-extensions']
assert s.WINDOWS['gtk4'].exists()
assert s.ding_default() and s.DING in s.settings(s.SHELL)['enabled-extensions']
assert s.DING not in s.settings(s.SHELL)['disabled-extensions']
PY
python3 setup_user.py --no-ding
python3 -c 'import setup_user as s; assert not s.ding_default() and s.DING not in s.settings(s.SHELL)["enabled-extensions"]'
gsettings set org.gnome.shell enabled-extensions "['other@test','control@aphenaris.local','ding@rastersoft.com','later@test']"
python3 setup_user.py --restore "$b"
python3 - <<'PY'
import setup_user as s
assert s.settings(s.SHELL)['enabled-extensions']==['other@test','later@test']
assert s.DING in s.settings(s.SHELL)['disabled-extensions']
assert not s.EXT.exists() and not s.LINK.is_symlink() and not s.WINDOWS['gtk4'].exists()
assert s.FILES['local.aphenaris.Control.desktop'].read_text().strip()=='original'
PY
python3 - <<'PY'
from unittest.mock import patch
import setup_user as s
dest=s.FILES['local.aphenaris.Control.desktop']
src=s.HOME/'replacement'
src.write_text('replacement')
rename=s.Path.rename
def fail_publish(path,target):
    if path.name=='new' and target==dest:
        raise OSError('simulated publish failure')
    return rename(path,target)
with patch.object(s.Path,'rename',fail_publish):
    try:
        s.replace(dest,src)
    except OSError as err:
        assert str(err)=='simulated publish failure'
    else:
        raise AssertionError
assert dest.read_text().strip()=='original'
def fail(*args,**kwargs):
    s.FILES['local.aphenaris.Control.desktop'].write_text('broken')
    raise RuntimeError('simulated')
with patch.object(s,'compatibility',return_value=None), patch.object(s.subprocess,'run',fail):
    try:
        s.install(dict(windows=False,cursor=False,modules=['dock']))
    except RuntimeError as err:
        assert str(err)=='simulated'
    else:
        raise AssertionError
assert s.FILES['local.aphenaris.Control.desktop'].read_text().strip()=='original'
PY
python3 setup_user.py --ding --cursor --windows --modules dock
python3 - <<'PY'
from unittest.mock import patch
import setup_user as s, remove
assert s.DING_PACKAGE not in remove.packages()
mime=s.CONFIG/'mimeapps.list'
mime.parent.mkdir(parents=True,exist_ok=True)
other='org.example.Other.desktop'
content=('[Default Applications]\ninode/directory='+other+';\ntext/plain='+other+'\n[Added Associations]\n')
mime.write_text(content+'inode/directory='+remove.VOYAGER_ID+';\n')
remove.DEFAULT_MARK.write_text('old.desktop')
with patch.object(remove,'desktop_app') as lookup:
    remove.restore_folder_handler(False,True)
    lookup.assert_not_called()
assert mime.read_text()==content
mime.write_text('[Default Applications]\ninode/directory='+remove.VOYAGER_ID+'\n[Added Associations]\ninode/directory='+other+';'+remove.VOYAGER_ID+';\n')
remove.DEFAULT_MARK.write_text('old.desktop')
with patch.object(remove,'desktop_app') as lookup:
    remove.restore_folder_handler(True,True)
    lookup.return_value.set_as_default_for_type.assert_called_once_with('inode/directory')
assert mime.read_text()=='[Default Applications]\n[Added Associations]\ninode/directory='+other+';\n'

# Simulate a queued helper that was loaded before its extension disappeared.
import runpy, sys
icons = s.DATA/'icons'
icons.mkdir(parents=True, exist_ok=True)
legacy = icons/'.aphenaris.lock'
legacy.touch()
foreign = icons/'unrelated.svg'
foreign.write_text('keep')
worker = runpy.run_path(str(s.EXT/'iconTheme.py'))['main']
with patch.object(remove,'packages',return_value=[]):
    remove.remove([])
assert not legacy.exists()
with patch.object(sys, 'argv', ['iconTheme.py', '--apply']):
    worker()
assert not legacy.exists() and foreign.read_text()=='keep'
assert not any((icons/name).exists() for name in remove.THEMES)
assert s.ding_present()
assert s.DING in s.settings(s.SHELL)['disabled-extensions']
assert 'later@test' in s.settings(s.SHELL)['enabled-extensions']
assert not s.EXT.exists() and not s.CURSOR.exists() and not s.BACKUPS.exists()
assert s.FILES['local.aphenaris.Control.desktop'].read_text().strip()=='original'
PY
echo 'OK'
SESSION
