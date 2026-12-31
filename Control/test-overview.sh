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
ding=$orig/.local/share/gnome-shell/extensions/ding@rastersoft.com/schemas
if [[ -d "$ding" ]]; then mkdir -p "$dir/../ding@rastersoft.com"; cp -r "$ding" "$ding/../metadata.json" "$dir/../ding@rastersoft.com"; fi
cp overview-probe.js "$tmp/probe.js"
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
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 --virtual-monitor 1280x1024 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 16
gnome-extensions disable control@aphenaris.local
sleep 1
grep -E "SYNC|JS ERROR|CRITICAL" "$HOME/log"
' 2>"$HOME/errors"
grep -Eq 'SYNC FIRST Polarnacht [1-9][0-9]* 2 true' "$tmp/log"
grep -Eq 'SYNC NEXT Aurora [1-9][0-9]* 2 true' "$tmp/log"
grep -q 'SYNC FADE true' "$tmp/log"
grep -q 'SYNC CLEAN 0' "$tmp/log"
if grep -E 'JS ERROR|CRITICAL' "$tmp/log"; then exit 1; fi
grep -q 'SYNC REOPEN true true' "$tmp/log"
grep -q 'SYNC OFF 0 true true' "$tmp/log"
