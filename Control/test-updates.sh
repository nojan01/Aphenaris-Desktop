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
mkdir -p "$XDG_DATA_HOME/applications"
printf '[Desktop Entry]\nType=Application\nName=AphenarisTestApp\nExec=/usr/bin/touch %s/launched\nCategories=Utility;\n' "$tmp" >"$XDG_DATA_HOME/applications/local.aphenaris.Updates.desktop"
cp update-probe.js "$tmp/probe.js"
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
cat >>"$dir/extension.js" <<'JS'
import Clutter from "gi://Clutter";
import St from "gi://St";
JS
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings set org.gnome.shell favorite-apps "['org.gnome.Nautilus.desktop','firefox-esr.desktop','org.gnome.Terminal.desktop','org.gnome.TextEditor.desktop','org.gnome.Settings.desktop']"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-position BOTTOM
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-fixed true
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock running-indicator-style SEGMENTED
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-wallpapers animated true
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-control panel true
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 11
grep -E "MARKER|JS ERROR|Error:|CRITICAL" "$HOME/log" |tail -18
'
test -f "$tmp/launched"
for expected in 'EMPTY true' 'COUNT 3 true' 'PARTIAL 1' 'OFF true' 'ON true' 'DONE true' 'INTERVAL 30 75 true'; do
    grep -q "MARKER $expected" "$tmp/log"
done
