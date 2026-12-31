#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
dpkg-deb -R aphenaris-gdm_1.0.5_all.deb "$tmp/pkg"
test "$(find "$tmp/pkg/usr/share/pixmaps/faces" -name '*.png'|wc -l)" = 10
python3 - "$tmp/pkg/usr/share/pixmaps/faces" <<'CHECK'
from pathlib import Path
import sys,gi
gi.require_version('Gdk','4.0')
from gi.repository import Gdk
for file in sorted(Path(sys.argv[1]).glob('*.png')):
    texture=Gdk.Texture.new_from_filename(str(file))
    size=texture.save_to_png_bytes().get_size()
    assert 0<texture.get_width()==texture.get_height()<=320 and size<524288
    print(file.name,texture.get_width(),size)
CHECK
sed "s|=/usr/share/aphenaris-gdm|=$tmp/pkg/usr/share/aphenaris-gdm|;s|=/var/cache/aphenaris-gdm|=$tmp/pkg/var/cache/aphenaris-gdm|" "$tmp/pkg/DEBIAN/postinst" |sh -e
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
unset G_RESOURCE_OVERLAYS DCONF_PROFILE
export XDG_DATA_DIRS="$tmp/pkg/usr/share/gdm/greeter:/usr/local/share:/usr/share"
launcher="$tmp/pkg/usr/share/gdm/greeter/applications/org.gnome.Shell.desktop"
sed -i "s|/var/cache/aphenaris-gdm|$tmp/pkg/var/cache/aphenaris-gdm|;s|/usr/share/aphenaris-gdm|$tmp/pkg/usr/share/aphenaris-gdm|;s|/usr/bin/gnome-shell$|/usr/bin/gnome-shell --wayland --headless --virtual-monitor 1280x800|" "$launcher"
cat > "$tmp/launch.py" <<'PYTHON'
from gi.repository import Gio
import os,shlex
entry=Gio.DesktopAppInfo.new('org.gnome.Shell.desktop')
assert entry.get_filename().startswith(os.environ['HOME']+'/pkg/usr/share/gdm/greeter/')
argv=shlex.split(entry.get_commandline())
os.execv(argv[0],argv)
PYTHON
dir=$XDG_DATA_HOME/gnome-shell/extensions/test@aphenaris.local
mkdir -p "$dir"
echo '{"uuid":"test@aphenaris.local","name":"Probe","description":"Test","shell-version":["48"]}' >"$dir/metadata.json"
cat >"$dir/extension.js" <<'JS'
import St from 'gi://St';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
export default class Probe extends Extension {
 enable(){
 GLib.timeout_add(GLib.PRIORITY_DEFAULT,1400,()=>{
 const group=new St.Widget({name:'lockDialogGroup',style_class:'login-dialog',width:900,height:650});
 Main.uiGroup.add_child(group);
 const card=new St.Widget({style_class:'login-dialog-prompt-layout'});
 group.add_child(card);
 print('THEME',group.get_theme_node().get_background_image()?.get_uri(),card.get_theme_node().get_background_color().alpha);
 return false;});
 }
 disable(){}
}
JS
gsettings set org.gnome.shell enabled-extensions "['test@aphenaris.local']"
dbus-run-session -- bash -ec 'python3 "$HOME/launch.py" >"$HOME/log" 2>&1 & pid=$!; trap "kill $pid || true" EXIT; sleep 5; grep -E "THEME|JS ERROR|CRITICAL|Theme parsing" "$HOME/log"' 2>"$HOME/errors"
grep -q 'THEME .*aphenaris-space.png 22[45]' "$tmp/log"
