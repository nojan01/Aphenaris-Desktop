#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
id=control@aphenaris.local
gnome-extensions install ./$id.shell-extension.zip
dir="$XDG_DATA_HOME/gnome-shell/extensions/$id"
sed -i '/const start = GLib.get_monotonic_time/a\        console.log("SAVER fleet",this.fleet.length);' "$dir/saver.js"
sed -i '/this.layer?.destroy/i\        if(this.layer) console.log("SAVER hidden");' "$dir/saver.js"
sed -i '/const fly = now => {/a\            this.flyCount = (this.flyCount || 0) + 1;
 /nextSky += /a\            this.skyCount = (this.skyCount || 0) + 1;
 /this.flight?.stop/i\        if (this.flight) console.log("CADENCE",this.flyCount,this.skyCount);
' "$dir/saver.js"
# Exercise the real Mutter cursor in the isolated shell, including a visibility reset.
sed -i '/this.cursorWasVisible = cursor.get_pointer_visible()/i\        cursor.set_pointer_visible(true);
 /^        cursor.set_pointer_visible(false);$/a\        cursor.set_pointer_visible(true); console.log("SAVER cursor during",cursor.get_pointer_visible());
 /this.layer?.destroy/i\        if (this.layer) console.log("SAVER cursor after",global.backend.get_cursor_tracker().get_pointer_visible());
' "$dir/saver.js"
export GSETTINGS_SCHEMA_DIR="$dir/schemas"
gsettings set org.gnome.shell enabled-extensions "['$id']"
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 --virtual-monitor 1024x768 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 4
gsettings set org.gnome.desktop.interface clock-format 12h
gsettings set org.gnome.shell.extensions.aphenaris-control saver-preview test
sleep 2
gsettings set org.gnome.desktop.interface clock-format 24h
gnome-extensions prefs control@aphenaris.local
sleep 13
gnome-extensions disable control@aphenaris.local
sleep 1
grep -E "SAVER|CADENCE|JS ERROR|CRITICAL" "$HOME/log"
grep -q "SAVER fleet 2" "$HOME/log"
grep -q "SAVER cursor during false" "$HOME/log"
grep -q "SAVER cursor after true" "$HOME/log"
grep -q "SAVER hidden" "$HOME/log"
grep -Eq "CADENCE [0-9]+ (9[0-9]|1[0-6][0-9])$" "$HOME/log"
! grep -Eq "JS ERROR|CRITICAL" "$HOME/log"
'
