#!/bin/bash
set -eu
cd "$(dirname "$0")"
root=$PWD
if [[ ${1:-} == window ]]; then
    export outer_display=${DISPLAY:?XWayland erforderlich} XAUTHORITY=${XAUTHORITY:-$HOME/.Xauthority}
fi
base=dash-to-dock@micxgx.gmail.com
tmp=$(mktemp -d)
echo "$tmp"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR" "$XDG_DATA_HOME/gnome-shell/extensions"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
cd "$tmp"
apt-get download gnome-shell-extension-dashtodock=100-2
echo '6783985ebf8491583c230a9741e273a11131327233378a0711f736a6603faec5  gnome-shell-extension-dashtodock_100-2_all.deb' | sha256sum -c
dpkg-deb -x *.deb pkg
export GSETTINGS_SCHEMA_DIR=$tmp/pkg/usr/share/glib-2.0/schemas
glib-compile-schemas "$GSETTINGS_SCHEMA_DIR"
export XDG_DATA_DIRS="$tmp/pkg/usr/share:/usr/local/share:/usr/share"
ids="['$base']"
if [[ ${1:-} != base ]]; then
    dir="$XDG_DATA_HOME/gnome-shell/extensions/aurora-dock@aphenaris.local"
    "$root/prepare.sh" "$dir"
    if [[ ${1:-} == window ]]; then
        echo '        GLib.timeout_add(GLib.PRIORITY_DEFAULT,1500,()=>{this._settings.set_value("dividers",new GLib.Variant("ai",[2,4]));Main.overview.hide();return false;});' >probe.js
    else
        cp "$root/probe.js" .
    fi
    sed -i "/^    enable() {/r probe.js" "$dir/extension.js"
    ids="['$base','aurora-dock@aphenaris.local']"
    gsettings set org.gnome.shell favorite-apps "['org.gnome.Nautilus.desktop','firefox-esr.desktop','org.gnome.Terminal.desktop','org.gnome.TextEditor.desktop','org.gnome.Settings.desktop']"
    for key in picture-uri picture-uri-dark; do
        gsettings set org.gnome.desktop.background "$key" "file://$root/../assets/wallpapers/Kollektion/1920x1080/Polarnacht-1920x1080.png"
    done
    schema=org.gnome.shell.extensions.dash-to-dock
    gsettings set "$schema" dock-position BOTTOM
    gsettings set "$schema" dock-fixed true
    gsettings set "$schema" dash-max-icon-size 52
fi
gsettings set org.gnome.shell enabled-extensions "$ids"
if [[ ${1:-} == window ]]; then
    export DISPLAY=$outer_display


    exec dbus-run-session -- bash -ec '
        gnome-shell --wayland --nested --no-x11 >"$HOME/log" 2>&1 & pid=$!
        trap "kill $pid || true" EXIT
        sleep 4
        gnome-extensions list --active | grep -F aurora-dock@aphenaris.local
        gnome-extensions prefs aurora-dock@aphenaris.local
        wait "$pid"
        trap - EXIT' 2>"$HOME/errors"
fi
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 11
gnome-extensions list --active | grep -F dash-to-dock@micxgx.gmail.com
gnome-extensions info dash-to-dock@micxgx.gmail.com | grep "Version: 100"
if [[ -d "$XDG_DATA_HOME/gnome-shell/extensions/aurora-dock@aphenaris.local" ]]; then
    gnome-extensions prefs aurora-dock@aphenaris.local
    sleep 4
    gnome-extensions disable aurora-dock@aphenaris.local
    sleep 1
fi' 2>"$HOME/errors"
if grep -E "JS ERROR|CRITICAL" log; then exit 1; fi
if [[ ${1:-} != base ]]; then
    grep -F "AURORA hover 1.18" log
    grep -F "AURORA effects 1.53 120" log
    grep -F "AURORA max 1.6 true" log
    grep -F "AURORA lines 2 true" log
    grep -F "AURORA leave null" log
    grep -E "ORDER vel-grid=[0-9]+,location:trash:///=[0-9]+,firefox-esr.desktop=.* 5,4" log
    grep -F "GRID true" log
    grep -F "ESC true" log
    grep -E "TRASH .*vel-trash-full.svg" log
    test -s preview.png
fi
