#!/bin/bash
set -eu
cd "$(dirname "$0")/../Control"
tmp=$(mktemp -d)
echo "$tmp"
export HOME=$tmp XDG_RUNTIME_DIR=$tmp/runtime XDG_CONFIG_HOME=$tmp/config XDG_DATA_HOME=$tmp/data XDG_CACHE_HOME=$tmp/cache GSETTINGS_BACKEND=keyfile
mkdir -p -m700 "$XDG_RUNTIME_DIR"
unset WAYLAND_DISPLAY DISPLAY DBUS_SESSION_BUS_ADDRESS
python3 app/install.py
desktop-file-validate "$XDG_DATA_HOME/applications/local.aphenaris.AppManager.desktop"
id=control@aphenaris.local
gnome-extensions install ./$id.shell-extension.zip
dir="$XDG_DATA_HOME/gnome-shell/extensions/$id"
cat >>"$dir/extension.js" <<'JS'
import Shell from 'gi://Shell';
import Clutter from 'gi://Clutter';
JS
cat >"$tmp/probe" <<'JS'
        GLib.timeout_add(GLib.PRIORITY_DEFAULT,1400,()=>{Main.overview.hide();return false;});
        const keyboard=global.stage.context.get_backend().get_default_seat().create_virtual_device(Clutter.InputDeviceType.KEYBOARD_DEVICE);
        const stroke=(k,down)=>keyboard.notify_keyval(GLib.get_monotonic_time(),k,down?Clutter.KeyState.PRESSED:Clutter.KeyState.RELEASED);
        GLib.timeout_add(GLib.PRIORITY_DEFAULT,7000,()=>{
            stroke(Clutter.KEY_Control_L,true);
            stroke(Clutter.KEY_f,true);
            stroke(Clutter.KEY_f,false);
            stroke(Clutter.KEY_Control_L,false);
            stroke(Clutter.KEY_F5,true);
            stroke(Clutter.KEY_F5,false);
            return false;
        });
        GLib.timeout_add(GLib.PRIORITY_DEFAULT,8500,()=>{
            const f=Gio.File.new_for_path(GLib.get_home_dir()+'/manager.png').replace(null,false,Gio.FileCreateFlags.NONE,null);
            new Shell.Screenshot().screenshot_area(370,110,860,690,f).then(()=>f.close(null));
            return false;
        });
JS
sed -i "/^    enable() {/r $tmp/probe" "$dir/extension.js"
gsettings set org.gnome.shell enabled-extensions "['$id']"
cd "$XDG_DATA_HOME/aphenaris-control"
sed -i '/self.groups={g.key:g for g in groups}/a\        print("GROUPS",list(self.groups),fallback,flush=True)' manager.py
sed -i '/    def close_window/i\    def test_confirm(self):\n        if self.groups:\n            self.ask(next(iter(self.groups)),"force")\n            print("CONFIRM",flush=True)\n        return False\n' manager.py
sed -i '/self.timer=GLib.timeout_add_seconds/a\        GLib.timeout_add(4800,self.test_confirm)' manager.py
sed -i '/def invoke(.*fn=action/a\                print("SHORTCUT",fn.__name__,flush=True)' manager.py
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
export WAYLAND_DISPLAY=wayland-0
gio launch "$XDG_DATA_HOME/applications/local.aphenaris.Control.desktop"
sleep 2
gio launch "$XDG_DATA_HOME/applications/local.aphenaris.AppManager.desktop" >"$HOME/results"
gdbus call --session --dest org.gnome.Shell --object-path /local/aphenaris/Windows --method local.aphenaris.Windows.List >"$HOME/windows"
sleep 6
cat "$HOME/results"
grep -q "local.aphenaris.Control.desktop.*False" "$HOME/results"
grep -q "SHORTCUT grab_focus" "$HOME/results"
grep -q "SHORTCUT refresh" "$HOME/results"
grep -q CONFIRM "$HOME/results"
! grep -q "local.aphenaris.AppManager.desktop" "$HOME/results"
' 2>"$HOME/errors"
if grep -E "Traceback|JS ERROR|CRITICAL" "$tmp/errors" "$tmp/log"; then exit 1; fi
