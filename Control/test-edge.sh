#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
orig=$HOME
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
id=control@aphenaris.local
gnome-extensions install ./$id.shell-extension.zip
dir="$XDG_DATA_HOME/gnome-shell/extensions/$id"
cp edge-probe.js "$tmp/probe.js"
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
cat >>"$dir/extension.js" <<'JS'
import Clutter from "gi://Clutter";
import St from "gi://St";
JS
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings set org.gnome.mutter dynamic-workspaces "${1:-false}"
gsettings set org.gnome.desktop.wm.preferences num-workspaces 3
gsettings set org.gnome.mutter workspaces-only-on-primary false
export extra=""
if [ "${2:-}" = dual ];then
    export extra="--virtual-monitor 1280x720"
    gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-control monitor-independent true
    gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-control monitor-selected "{'Meta-0': 1}"
fi
cat >"$tmp/windows.py" <<'PYTEST'
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk,GLib
windows=[Gtk.Window(title=t) for t in ('First','Second')]
for w in windows:w.present()
GLib.MainLoop().run()
PYTEST
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 $extra >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
WAYLAND_DISPLAY=wayland-0 python3 "$HOME/windows.py" >"$HOME/editor" 2>&1 &
sleep 8
grep -E "EDGE|DROP|JS ERROR|Error:|CRITICAL" "$HOME/log" |tail -18
'
test "$(grep -c 'EDGE .* true$' "$tmp/log")" = 2
test "$(grep -c 'DROP true' "$tmp/log")" = 2
! grep -Eq 'JS ERROR|Gjs-CRITICAL' "$tmp/log"
