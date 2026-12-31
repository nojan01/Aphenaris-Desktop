#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
echo "$tmp"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR" "$XDG_DATA_HOME/applications"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
id=control@aphenaris.local
gnome-extensions install ./$id.shell-extension.zip
dir="$XDG_DATA_HOME/gnome-shell/extensions/$id"
export dir
echo "import Clutter from 'gi://Clutter'; import {spaces,moveWindow} from './spaces.js';" >> "$dir/extension.js"
cat > "$tmp/probe" <<'JS'
        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const tiles=()=>this.modules.get('dock')._arrange.groups[0].items.filter(i=>i.id==='local.aphenaris.Probe.desktop');
        later(1500,()=>Main.overview.hide());
        later(6700,()=>{
            const tile=tiles()[0]?.tile;
            if(tile) {
                tile._windowPreviews();
                print('SPACES PREVIEW',tile._previewMenu.isOpen,tile.getInterestingWindows().length);
                tile._previewMenu.close();
            }
        });
        later(7600,()=>{
            const bar=this.topBar;
            bar.button.menu.open();
        });
        const seat=global.stage.context.get_backend().get_default_seat();
        const pointer=seat.create_virtual_device(Clutter.InputDeviceType.POINTER_DEVICE);
        const keyboard=seat.create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        const key=k=>{
            for(const state of [Clutter.KeyState.PRESSED,Clutter.KeyState.RELEASED])
                keyboard.notify_keyval(GLib.get_monotonic_time(),k,state);
        };
        later(7840,()=>{
            const bar=this.topBar;
            const [x,y]=bar.spaces.get_transformed_position();
            pointer.notify_absolute_motion(GLib.get_monotonic_time(),x+40,y+15);
            for(const state of [Clutter.ButtonState.PRESSED,Clutter.ButtonState.RELEASED])
                pointer.notify_button(GLib.get_monotonic_time(),1,state);
        });
        later(8120,()=>{
            const bar=this.topBar;
            print('SPACES MENU',bar.spaces.menu.numMenuItems,bar.spaces.menu.isOpen);
            print('SPACES DOCK',tiles().length,tiles()[0]?.tile.getInterestingWindows().length);
        });
        later(8170,()=>{
            const bar=this.topBar;
            const left=bar.button.menu.box;
            const right=bar.spaces.menu.actor;
            print('SPACES SIDE',right.get_transformed_position()[0]>=left.get_transformed_position()[0]+left.width-1,left.width,left.height,right.width,right.height);
            const f=Gio.File.new_for_path(GLib.get_home_dir()+'/spaces.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            new Shell.Screenshot().screenshot_area(0,0,850,640,f).then(()=>f.close(null));
        });
        later(8300,()=>{this.topBar.spaces.grab_key_focus();key(Clutter.KEY_Left);});
        later(8480,()=>{
            print('SPACES LEFT',!this.topBar.spaces.menu.isOpen);
            key(Clutter.KEY_Right);
        });
        later(8700,()=>{
            print('SPACES RIGHT',this.topBar.spaces.menu.isOpen);
            const bar=this.topBar;
            bar.button.menu.close();
            this.control.set_boolean('panel-spaces',false);
            print('SPACES HIDE',!bar.spaces.visible);
            this.control.set_boolean('panel-spaces',true);
            const pages=spaces();
            const w=pages[0].windows.find(w=>w.get_title()==='Probe 2');
            if(w) {
                const ws=pages[1].ws;
                print('SPACES MOVE',moveWindow(w,ws),spaces()[1].windows.includes(w));
                ws.activate(global.get_current_time());
            }
        });
        later(9300,()=>{
            print('SPACES SEARCH',this.modules.get('orbit')._apps.some(a=>a.id==='local.aphenaris.Probe.desktop'));
            print('SPACES SWITCH',spaces()[1]?.current);
            spaces()[0].ws.activate(global.get_current_time());
        });
        later(11800,()=>print('SPACES ONE',tiles().length,tiles()[0]?.tile.getInterestingWindows().length));
        later(14800,()=>print('SPACES END',tiles().length));
        later(15000,()=>Main.overview.showApps());
        later(16200,()=>{
            const contains=view=>view.getAllItems().some(i=>i.app?.get_id()==="local.aphenaris.Probe.desktop" || (i.view && contains(i.view)));
            print("SPACES GRID",contains(dockManager.overviewControls.appDisplay));
            Main.overview.hide();
        });
JS
sed -i "/^    enable() {/r $tmp/probe" "$dir/extension.js"
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-dock dock-order "['vel-grid','org.gnome.Nautilus.desktop']"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.dash-to-dock dock-fixed true
cat > "$tmp/demo.py" <<'PY'
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk,GLib
a=Gtk.Application(application_id='local.aphenaris.Probe')
def start(app):
    for i in [1,2]:
        w=Gtk.ApplicationWindow(application=app,title='Probe '+str(i),default_width=320,default_height=220)
        w.present()
        GLib.timeout_add(8500 if i==1 else 6000,w.close)
a.connect('activate',start)
a.run([])
PY
cat > "$tmp/run" <<'RUN'
set -eu
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 4
export WAYLAND_DISPLAY=wayland-0
apps=$XDG_DATA_HOME/applications
icons=$XDG_DATA_HOME/icons
mkdir -p "$icons/hicolor/scalable/apps"
cp "$dir/panel-logo.svg" "$icons/hicolor/scalable/apps/vel-test.svg"
printf "[Desktop Entry]\nType=Application\nName=Probe\nExec=/usr/bin/python3 %s/demo.py\nIcon=vel-test\n" "$HOME" > "$apps/local.aphenaris.Probe.desktop"
sed 's/vel-test/vel-missing/' "$apps/local.aphenaris.Probe.desktop" > "$apps/local.aphenaris.Missing.desktop"
sleep 1
gio launch "$apps/local.aphenaris.Probe.desktop"
sleep 4
theme(){ gsettings get org.gnome.desktop.interface icon-theme | tr -d "\047"; }
d=$icons/$(theme)/scalable
ls "$d"/vel-{test,missing}.* || true
cmp "$dir/panel-logo.svg" "$icons/hicolor/scalable/apps/vel-test.svg"
sleep 10
grep 'SPACES' "$HOME/log"
test -s "$d/vel-test.svg"
test -s "$d/vel-missing.svg"
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-dock icon-mode original
sleep 2
[[ $(theme) != Aphenaris-Local-* ]]
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-dock icon-mode adaptive
sleep 3
test -f "$icons/$(theme)/scalable/vel-test.png"
cmp "$icons/$(theme)/scalable/vel-missing.svg" "$dir/icons/vel-unknown.svg"
mv "$apps/local.aphenaris.Probe.desktop"  "$HOME/"
sleep 3
test ! -e "$icons/$(theme)/scalable/vel-test.png"
RUN
dbus-run-session -- bash "$tmp/run" 2>"$tmp/errors"
for result in 'LEFT true' 'RIGHT true' 'SIDE true' 'GRID true' 'PREVIEW true 2' 'SEARCH true' 'DOCK 1 2' 'MOVE true true' 'HIDE true' 'SWITCH true' 'ONE 1 1' 'END 0'; do grep -q "SPACES $result" "$tmp/log"; done
grep -Eq 'SPACES MENU [1-9][0-9]* true' "$tmp/log"
if grep -E 'JS ERROR|CRITICAL' "$tmp/log" "$tmp/errors"; then exit 1; fi
