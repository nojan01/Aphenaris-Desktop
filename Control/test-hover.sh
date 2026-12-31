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
cp hover-probe.js "$tmp/probe.js"
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
cat >>"$dir/extension.js" <<'JS'
import Clutter from "gi://Clutter";
import St from "gi://St";
JS
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings set org.gnome.shell favorite-apps "${TEST_FAVORITES:-['org.gnome.Nautilus.desktop','firefox-esr.desktop','org.gnome.Terminal.desktop','org.gnome.TextEditor.desktop','org.gnome.Settings.desktop']}"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-position BOTTOM
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-fixed true
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock running-indicator-style SEGMENTED
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-wallpapers animated true
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
WAYLAND_DISPLAY=wayland-0 gnome-text-editor --new-window >"$HOME/editor" 2>&1 &
sleep 10
grep -E "HOVER|JS ERROR|Error:|CRITICAL" "$HOME/log" |tail -18
'
for check in 'open true' 'keep true' 'closed true' 'activated true'; do
    grep -q "HOVER $check" "$tmp/log"
done
! grep -Eq 'JS ERROR|Gjs-CRITICAL' "$tmp/log"
