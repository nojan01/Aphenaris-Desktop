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
export XDG_DATA_DIRS="$tmp/data/flatpak/exports/share:/usr/local/share:/usr/share"
export FLATPAK_USER_DIR="$tmp/data/flatpak"
export dir
mkdir -p "$FLATPAK_USER_DIR/exports/share/applications" "$XDG_DATA_HOME/applications"
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings set org.gnome.shell favorite-apps "['org.gnome.Nautilus.desktop','org.gnome.Settings.desktop']"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-position BOTTOM
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-fixed true
cat > "$tmp/probe" <<'JS'
        GLib.timeout_add(GLib.PRIORITY_DEFAULT,2800,()=>{
            const s=this.modules.get('dock')._settings;
            if(GLib.getenv('ROUND')==='1'){
                s.set_strv('dock-order',['org.gnome.Settings.desktop','vel-grid','org.gnome.Nautilus.desktop']);
                s.set_int('zoom',60);
                s.set_value('dividers',new GLib.Variant('ai',[1]));
                Gio.Settings.sync();
            }
            return false;
        });
        GLib.timeout_add(GLib.PRIORITY_DEFAULT,4700,()=>{
            const d=this.modules.get('dock');
            const items=d._arrange.groups[0].items;
            print('RESTORE',items.slice(0,3).map(i=>i.id).join(','),d._settings.get_int('zoom'),!!items[0].handle);
            return false;
        });
JS
sed -i "/^    enable() {/r $tmp/probe" "$dir/extension.js"
cat > "$tmp/run" <<'RUN'
set -eu
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log$ROUND" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 6
grep RESTORE "$HOME/log$ROUND"
if [ "$ROUND" = 2 ];then
 export WAYLAND_DISPLAY=wayland-0
 cd "$HOME"
 flatpak --user remote-add --no-gpg-verify local-test "file://$HOME/repo"
 flatpak --user install --no-deps --noninteractive local-test local.aphenaris.IconTest
 sleep 4
 theme(){ gsettings get org.gnome.desktop.interface icon-theme | tr -d "\047"; }
 file(){ echo "$XDG_DATA_HOME/icons/$(theme)/scalable/local.aphenaris.IconTest.svg"; }
 ls -l "$(file)"
 flatpak --user uninstall --noninteractive local.aphenaris.IconTest
 for i in {1..15};do sleep 1; test -f "$(file)" || break; done; echo "REMOVAL $i"
 test ! -f "$(file)"
 echo 'FLATPAK OK'
fi
RUN
cd "$tmp"
mkdir -p app/files/share/{applications,icons/hicolor/scalable/apps}
printf '[Application]\nname=local.aphenaris.IconTest\nruntime=org.gnome.Platform/x86_64/51\nsdk=org.gnome.Sdk/x86_64/51\ncommand=true\n' >app/metadata
printf '[Desktop Entry]\nType=Application\nName=Local Probe\nIcon=local.aphenaris.IconTest\nExec=true\n' >app/files/share/applications/local.aphenaris.IconTest.desktop
cp "$dir/panel-logo.svg" app/files/share/icons/hicolor/scalable/apps/local.aphenaris.IconTest.svg
mkdir -p app/files/bin; cp /usr/bin/true app/files/bin/true
flatpak build-finish app
flatpak build-export repo app
for ROUND in 1 2;do
 export ROUND
 dbus-run-session -- bash "$tmp/run" 2>"$tmp/errors$ROUND"
 grep -q 'RESTORE org.gnome.Settings.desktop,vel-grid,org.gnome.Nautilus.desktop 60 true' "$tmp/log$ROUND"
done
