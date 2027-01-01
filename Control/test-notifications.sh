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
cp notification-probe.js "$tmp/probe.js"
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
echo "import Clutter from 'gi://Clutter';" >>"$dir/extension.js"
echo "import * as MessageTray from 'resource:///org/gnome/shell/ui/messageTray.js';" >>"$dir/extension.js"
echo 'from pathlib import Path; (Path.home() / "monitor-open").touch()' > "$dir/atlas.py"
gsettings set org.gnome.shell enabled-extensions "['$id']"
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 8
grep -E "NOTICE |JS ERROR|CRITICAL" "$HOME/log"
'
test "$(grep -c '^NOTICE .* true$' "$tmp/log")" -eq 9
! grep -Eq 'JS ERROR|Gjs-CRITICAL|^NOTICE .* false' "$tmp/log"
