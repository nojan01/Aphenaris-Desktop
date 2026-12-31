#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
python3 install.py
mkdir -p "$XDG_CONFIG_HOME/autostart"
printf '[Desktop Entry]\nType=Application\nExec=weckpilot-qt6\n' >"$XDG_CONFIG_HOME/autostart/weckpilot-qt6.desktop"
sed -i 's/this.pulsarStartup(window,desktop);/print("FIRST PAGE",window.visible_page.title); window.testPulsar=this.pulsarStartup(window,desktop); window.visible_page=desktop;/' "$XDG_DATA_HOME/aphenaris-control/prefs.js"
for v in 3 4; do mkdir -p "$XDG_CONFIG_HOME/gtk-$v.0"; cp "../../Windows/gtk$v.css" "$XDG_CONFIG_HOME/gtk-$v.0/gtk.css"; done
for action in abmelden neustart ausschalten aphenaris-hibernate; do cp "$XDG_DATA_HOME/applications/aphenaris-lock.desktop" "$XDG_DATA_HOME/applications/$action.desktop"; done
sed -i "/const change = shell.connect/r actions/probe.js" "$XDG_DATA_HOME/aphenaris-control/auroraPrefs.js"
sed -i '/app.connect.*activate.*=>{/a\    print("CONTROL WINDOWS",app.get_windows().length);' "$XDG_DATA_HOME/aphenaris-control/main.js"
desktop-file-validate "$XDG_DATA_HOME/applications/local.aphenaris.Control.desktop"
sed -i "/^    window.present();/r window-probe.js" "$XDG_DATA_HOME/aphenaris-control/main.js"
gsettings set org.gnome.desktop.wm.preferences button-layout "close,minimize,maximize:"
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
export WAYLAND_DISPLAY=wayland-0
gio launch "$XDG_DATA_HOME/applications/local.aphenaris.Control.desktop" >> "$HOME/start.log"
sleep 3
gdbus introspect --session --dest local.aphenaris.Control --object-path /local/aphenaris/Control | grep org.gtk.Application
gio launch "$XDG_DATA_HOME/applications/local.aphenaris.Control.desktop" >> "$HOME/start.log"
sleep 1
cat "$HOME/start.log"
grep -q "FIRST PAGE Installation" "$HOME/start.log"
grep -q "PULSAR FULL true" "$HOME/start.log"
grep -q "CONTROL ACTIONS 7 true" "$HOME/start.log"
grep -q "CONTROL WINDOWS 0" "$HOME/start.log"
grep -q "CONTROL WINDOWS 1" "$HOME/start.log"
for action in close minimize maximize; do grep -q "TITLE button $action undefined true true" "$HOME/start.log"; done
' 2>"$HOME/errors"
