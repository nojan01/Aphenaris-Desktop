#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache XDG_STATE_HOME=$tmp/state GSETTINGS_BACKEND=keyfile
mkdir -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
ui=org.gnome.desktop.interface
gsettings set "$ui" color-scheme prefer-light
gsettings set "$ui" gtk-theme Adwaita
./install-desktop.sh
test -e "$XDG_DATA_HOME/gnome-shell/extensions/control@aphenaris.local/metadata.json"
test "$(gsettings get "$ui" color-scheme)" = "'prefer-dark'"
test "$(gsettings get "$ui" gtk-theme)" = "'Adwaita-dark'"
python3 Windows/install.py restore
test "$(gsettings get "$ui" color-scheme)" = "'prefer-light'"
test "$(gsettings get "$ui" gtk-theme)" = "'Adwaita'"
python3 Windows/install.py
gsettings set "$ui" color-scheme prefer-light
python3 Windows/install.py
test "$(gsettings get "$ui" color-scheme)" = "'prefer-light'"
python3 Windows/install.py restore
gsettings set org.gnome.desktop.a11y.interface high-contrast true
python3 Windows/install.py
test "$(gsettings get "$ui" color-scheme)" = "'prefer-light'"
echo 'OK – Erstinstallation, Rückstellung, eigene Auswahl und hoher Kontrast'
