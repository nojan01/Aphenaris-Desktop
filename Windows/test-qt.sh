#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
for v in 3 4; do mkdir -p "$XDG_CONFIG_HOME/gtk-$v.0"; cp "gtk$v.css" "$XDG_CONFIG_HOME/gtk-$v.0/gtk.css"; done
# The isolated X server has no GNOME XSettings daemon.
printf "[Settings]\ngtk-decoration-layout=close,minimize,maximize:\n" >"$XDG_CONFIG_HOME/gtk-4.0/settings.ini"
python3 ../Control/app/install.py
dir=$XDG_DATA_HOME/gnome-shell/extensions/title@aphenaris.local
mkdir -p "$dir"
echo '{"uuid":"title@aphenaris.local","name":"Test","description":"Test","shell-version":["48"]}' >"$dir/metadata.json"
cat >"$dir/extension.js" <<'JS'
import GLib from 'gi://GLib';
import Shell from 'gi://Shell';
import Gio from 'gi://Gio';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
export default class Probe extends Extension {
 enable(){
 GLib.timeout_add(GLib.PRIORITY_DEFAULT,1200,()=>{Main.overview.hide();return false;});
 GLib.timeout_add(GLib.PRIORITY_DEFAULT,12400,()=>{Gio.Subprocess.new(['/usr/bin/xmessage','-geometry','680x340','-title','Aphenaris XWayland','X11'],Gio.SubprocessFlags.NONE);return false;});
 for(const [t,n] of [[5100,'control'],[8100,'files'],[11100,'gtk3'],[14900,'x11'],[19000,'wayland'],[23700,'xcb']]) GLib.timeout_add(GLib.PRIORITY_DEFAULT,t,()=>{
 if(n==="wayland")GLib.timeout_add(GLib.PRIORITY_DEFAULT,450,()=>{Gio.Subprocess.new(["/usr/bin/env","QT_QPA_PLATFORM=xcb","/usr/bin/gputaskman-qt6"],Gio.SubprocessFlags.NONE);return false;});
 const w=global.display.focus_window;
 if(!w)return false;
 const r=w.get_frame_rect();
 print('TEST',n,w.get_wm_class(),r.width);
 const f=Gio.File.new_for_path(GLib.get_home_dir()+'/'+n+'.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
 new Shell.Screenshot().screenshot_area(r.x,r.y,Math.min(r.width,1250),82,f).then(()=>f.close(null));
 return false;});
 }
 disable(){}
}
JS
cat >"$tmp/demo.py" <<'PY'
import gi
gi.require_version('Gtk','3.0')
from gi.repository import Gtk
w=Gtk.Window()
w.set_titlebar(Gtk.HeaderBar(title='GTK 3',show_close_button=True))
w.set_default_size(580,380)
w.show_all()
Gtk.main()
PY
gsettings set org.gnome.shell enabled-extensions "['title@aphenaris.local']"
gsettings set org.gnome.desktop.wm.preferences button-layout "close,minimize,maximize:"
gsettings set org.gnome.desktop.interface color-scheme "${SCHEME:-prefer-dark}"
gsettings set org.gnome.desktop.interface gtk-theme "${THEME:-Adwaita-dark}"
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
export WAYLAND_DISPLAY=wayland-0
gio launch "$XDG_DATA_HOME/applications/local.aphenaris.Control.desktop"
sleep 3
nautilus --new-window "$HOME" &
sleep 3
python3 "$HOME/demo.py" &
sleep 7
QT_QPA_PLATFORM=wayland gputaskman-qt6 &
sleep 5
: 
sleep 5
grep "TEST" "$HOME/log"
' 2>"$HOME/errors"
