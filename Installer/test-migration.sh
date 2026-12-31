#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
dpkg-deb -x ./aphenaris-installer_1.0.0~rc1_all.deb "$tmp/pkg"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/run XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_STATE_HOME=$tmp/state XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=dconf
mkdir -pm700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
cd "$tmp/pkg/usr/share/aphenaris-installer/Installer"
dbus-run-session -- bash -eu <<'SESSION'
mkdir -p "$HOME/data/gnome-shell/extensions/control@velunaris.local" "$HOME/config/velunaris/icons"
echo '{}' >"$HOME/data/gnome-shell/extensions/control@velunaris.local/metadata.json"
echo '<svg/>' >"$HOME/config/velunaris/icons/local.velunaris.Control.svg"
echo '{"language":"auto"}' >"$HOME/config/velunaris/language.json"
gsettings set org.gnome.shell enabled-extensions "['control@velunaris.local','other@test']"
gsettings set org.gnome.shell favorite-apps "['local.velunaris.Control.desktop']"
dconf write /org/gnome/shell/extensions/velunaris-dock/zoom 61
mkdir -p "$HOME/data/icons/Velunaris-Local-A"
printf Adwaita > "$HOME/data/icons/Velunaris-Local-A/.velunaris"
gsettings set org.gnome.desktop.interface icon-theme Velunaris-Local-A
dconf write /org/gnome/shell/extensions/velunaris-dock/previous-theme "'Adwaita'"
python3 setup_user.py --refresh-profile
theme=$(gsettings get org.gnome.desktop.interface icon-theme | tr -d "'")
test "$theme" = Aphenaris-Local-A
cmp "$HOME/config/velunaris/icons/local.velunaris.Control.svg" "$HOME/data/icons/$theme/scalable/local.aphenaris.Control.svg"
mv "$HOME/data/icons/$theme" "$HOME/saved-theme"
gsettings set org.gnome.desktop.interface icon-theme Adwaita
python3 setup_user.py --refresh-profile
gsettings get org.gnome.desktop.interface icon-theme |grep Aphenaris-Local
gsettings set org.gnome.desktop.interface icon-theme Adwaita
python3 setup_user.py --refresh-profile
gsettings get org.gnome.desktop.interface icon-theme |grep Adwaita
test "$(dconf read /org/gnome/shell/extensions/aphenaris-dock/zoom)" = 61
test -e "$HOME/config/aphenaris/icons/local.aphenaris.Control.svg"
gsettings get org.gnome.shell favorite-apps |grep local.aphenaris.Control
gsettings get org.gnome.shell enabled-extensions |grep other@test |grep control@aphenaris.local |grep -v velunaris
LANGUAGE=pl_PL python3 -c 'import vel_text;assert vel_text.language=="en"'
SESSION
