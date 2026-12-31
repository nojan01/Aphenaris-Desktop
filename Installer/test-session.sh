#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
dpkg-deb -x ./aphenaris-installer_1.0.0~rc2_all.deb "$tmp/pkg"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/run XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_STATE_HOME=$tmp/state XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=dconf
mkdir -pm700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
cd "$tmp/pkg/usr/share/aphenaris-installer/Installer"
export LC_ALL=C.UTF-8
dbus-run-session -- python3 setup_user.py --windows --cursor --modules dock panel orbit background
cat >"$HOME/check.js" <<CHECK
import {tr} from "file://$XDG_DATA_HOME/gnome-shell/extensions/control@aphenaris.local/velText.js";
import GLib from "gi://GLib";
const expected=GLib.getenv("LANGUAGE")==="de"?"Obere Leiste":"Top bar";
if(tr("Obere Leiste")!==expected)throw Error(expected);
print(expected);
CHECK
for round in 1 2 3;do
 if [ "$round" = 1 ]; then export LANGUAGE=de; elif [ "$round" = 2 ]; then export LANGUAGE=en; else export LANGUAGE=pl_PL; fi
 dbus-run-session -- bash -eu <<'SESSION'
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap 'kill "$pid" || true; wait "$pid" || true' EXIT
sleep 7
gnome-extensions info control@aphenaris.local > "$HOME/result" || true
cat "$HOME/result"
 gjs -m "$HOME/check.js"
grep -Eq 'State: (ACTIVE|ENABLED)' "$HOME/result" || { tail -25 "$HOME/log"; exit 1; }
SESSION
done
