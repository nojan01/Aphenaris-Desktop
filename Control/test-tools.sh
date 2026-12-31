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
cp tools-probe.js "$tmp/probe.js"
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
echo "import Clutter from 'gi://Clutter';" >>"$dir/extension.js"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-control profile-edge right
gsettings set org.gnome.shell enabled-extensions "['$id']"
mkdir -p "$XDG_CONFIG_HOME/aphenaris-voyager"
echo '{"favorites":["/tmp/Demo"]}' >"$XDG_CONFIG_HOME/aphenaris-voyager/folders.json"
echo 3 >"$XDG_RUNTIME_DIR/aphenaris-updates"
cat > "$XDG_DATA_HOME/recently-used.xbel" <<XML
<xbel version="1.0" xmlns:bookmark="http://www.freedesktop.org/standards/desktop-bookmarks">
<bookmark href="file:///tmp/Sample.txt" added="2026-01-01T10:00:00Z" modified="2026-01-01T10:00:00Z" visited="2026-01-01T10:00:00Z"><info><metadata owner="http://freedesktop.org"><bookmark:applications><bookmark:application name="Test" exec="test" modified="2026-01-01T10:00:00Z" count="1"/></bookmark:applications></metadata></info></bookmark></xbel>
XML
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 14
kill "$pid"
trap - EXIT
wait "$pid" || true
grep -E "TOOLS |JS ERROR|CRITICAL" "$HOME/log"
'
test "$(grep -c 'TOOLS .* true$' "$tmp/log")" -eq 12
! grep -Eq 'JS ERROR|Gjs-CRITICAL|Clutter-CRITICAL|TOOLS .* false' "$tmp/log"
