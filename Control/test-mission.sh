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
cp mission-probe.js "$tmp/probe.js"
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
cat >>"$dir/extension.js" <<'JS'
import Clutter from "gi://Clutter";
import St from "gi://St";
JS
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings set org.gnome.mutter workspaces-only-on-primary false
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 --virtual-monitor 1280x720 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
WAYLAND_DISPLAY=wayland-0 gnome-text-editor --new-window >"$HOME/editor" 2>&1 &
sleep 11
grep -E "MISSION|JS ERROR|Error:|CRITICAL" "$HOME/log" |tail -18
'
grep -q 'MISSION monitors 2' "$tmp/log"
grep -q 'MISSION moved true' "$tmp/log"
grep -q 'MISSION activated true' "$tmp/log"
! grep -Eq 'JS ERROR|Gjs-CRITICAL|GLib-GObject-CRITICAL' "$tmp/log"
grep -q 'MISSION monitor true' "$tmp/log"
grep -q 'MISSION escape true' "$tmp/log"
