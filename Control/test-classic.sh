#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
orig=$HOME
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
mkdir -p "$HOME/Desktop" "$XDG_CONFIG_HOME"
echo 'XDG_DESKTOP_DIR="$HOME/Desktop"' > "$XDG_CONFIG_HOME/user-dirs.dirs"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
id=control@aphenaris.local
gnome-extensions install ./$id.shell-extension.zip
dir="$XDG_DATA_HOME/gnome-shell/extensions/$id"
mkdir -p "$XDG_DATA_HOME/applications"
printf '[Desktop Entry]\nType=Application\nName=AphenarisTestApp\nExec=/usr/bin/touch %s/launched\nCategories=Utility;\nActions=Demo;\n[Desktop Action Demo]\nName=Demo\nExec=/usr/bin/touch %s/action\n' "$tmp" "$tmp" >"$XDG_DATA_HOME/applications/aphenaris-test.desktop"
cp classic-probe.js "$tmp/probe.js"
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
sleep 14
grep -E "GRID|CLASSIC|JS ERROR|Error:|CRITICAL" "$HOME/log" |tail -18
'
test -f "$tmp/launched"
test -f "$tmp/action"
grep -q "CLASSIC CONTEXT true true 1 true" "$tmp/log"
grep -q "CLASSIC ACTION CLOSED true" "$tmp/log"
grep -q 'CLASSIC ALL All' "$tmp/log"
grep -q 'CLASSIC OPEN true'  "$tmp/log" && grep -q 'CLASSIC RESET true true' "$tmp/log" && grep -q 'GRID OPEN true' "$tmp/log"
test "$(grep -c "CLASSIC ALIGNED true" "$tmp/log")" -eq 2
grep -q 'CLASSIC HOVER All true' "$tmp/log"
grep -q 'CLASSIC KEEP AphenarisTestApp' "$tmp/log"
grep -q 'CLASSIC EDGE .* true' "$tmp/log"
if grep -E "JS ERROR|Gjs-CRITICAL" "$tmp/log"; then exit 1; fi

grep -q 'CLASSIC PIN true true' "$tmp/log"
grep -q 'CLASSIC NEW Add to Dock Add to Desktop Uninstall app' "$tmp/log"
grep -q 'CLASSIC REMOVE Remove from Dock' "$tmp/log"
test -x "$tmp/Desktop/aphenaris-test.desktop"
cmp "$tmp/Desktop/aphenaris-test.desktop" "$tmp/data/applications/aphenaris-test.desktop"
