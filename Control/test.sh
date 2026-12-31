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
sed -i "/^        const topBar=page/i\        window.visible_page=options;" "$dir/prefs.js"
sed -i "/^        const search=page/i\\        GLib.timeout_add(GLib.PRIORITY_DEFAULT,2800,()=>{ window.visible_page=topBar;return false; });" "$dir/prefs.js"
cp probe.js "$tmp/"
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
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 8
gnome-extensions info control@aphenaris.local
gnome-extensions prefs control@aphenaris.local
sleep 15
gnome-extensions disable control@aphenaris.local
sleep 1
grep -E "TOP |CONTROL|JS ERROR|CRITICAL" "$HOME/log"
' 2>"$HOME/errors"
grep -q 'CONTROL GRIP true true' "$tmp/log"
grep -q 'CONTROL MOVED 4' "$tmp/log"
grep -q 'CONTROL REMOVED 0' "$tmp/log"
grep -q 'CONTROL ON 3 480' "$tmp/log"
if grep -Eq 'JS ERROR|CRITICAL' "$tmp/log" "$tmp/errors"; then exit 1; fi
grep -Fq 'CONTROL SEARCH dock-spacer.desktop true true 10' "$tmp/log"
test "$(grep -c 'CONTROL SEARCH .* true true 10' "$tmp/log")" -eq 3
test "$(grep -c "CONTROL LAYOUT true true true" "$tmp/log")" -eq 2
test "$(grep -c "CONTROL SPACING true" "$tmp/log")" -eq 2
for style in DAY ORIGINAL NIGHT; do grep -q "CONTROL $style true" "$tmp/log"; done
grep -q "TOP RIGHT true" "$tmp/log"
grep -q "TOP LEFT true" "$tmp/log"
grep -q "TOP ORIGINAL true true" "$tmp/log"
grep -q "CONTROL HIDDEN true" "$tmp/log"
grep -q "CONTROL RESTORED true" "$tmp/log"
grep -q 'METERS OFF true true' "$tmp/log"
grep -q 'METERS ON 4 true' "$tmp/log"
grep -q 'METERS STOP true true true' "$tmp/log"
