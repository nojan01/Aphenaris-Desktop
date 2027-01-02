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
cat >"$tmp/probe.js" <<'JS'
        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        const check=(ok,message)=>{if(!ok)throw Error(message);};
        let a,b,c;
        later(3600,()=>Main.overview.hide());
        later(4700,()=>{
            const l=this.monitorSpaces;
            console.log('OUTPUTS '+JSON.stringify(l.ids));
            check(l.enabled && l.ids.length===2,'outputs');
            [a,b,c]=['A','B','C'].map(t=>global.display.get_tab_list(Meta.TabList.NORMAL_ALL,null).find(w=>w.title===t));
            for(const w of [a,b,c])w.change_workspace(global.workspace_manager.get_active_workspace());
            a.move_to_monitor(0);b.move_to_monitor(1);c.move_to_monitor(0);
            c.change_workspace(l.physical(0,1));
        });
        later(5300,()=>{
            this.openMission();
            this.mission.list.get_child_at_index(3).get_child_at_index(1).get_child_at_index(1).emit('clicked',1);
        });
        later(5800,()=>{
            check(!this.monitorSpaces.pages(1).includes(3),'assignment');
            this.mission.list.get_child_at_index(1).get_child_at_index(0).get_first_child().emit('clicked',1);
        });
        later(6400,()=>{
            check(!a.get_compositor_private().visible && c.get_compositor_private().visible && b.get_compositor_private().visible && b.get_monitor()===1,'first switch');
            this.monitorSpaces.activate(1,2);
        });
        later(7000,()=>{
            check(!b.get_compositor_private().visible && c.get_compositor_private().visible,'second switch');
            this.control.set_boolean('monitor-independent',false);
            check(a.get_workspace().index()===0 && b.get_workspace().index()===0 && c.get_workspace().index()===1,'restore');
            this.control.set_boolean('monitor-independent',true);
            check(!this.monitorSpaces.pages(1).includes(3) && c.get_workspace().index()===0,'reload');
            console.log('INDEPENDENT PASS');
        });
JS
sed -i "/^    enable() {/r $tmp/probe.js" "$dir/extension.js"
cat >"$tmp/windows.py" <<'PY'
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk,GLib
windows=[Gtk.Window(title=t) for t in 'ABC']
for w in windows:w.present()
GLib.MainLoop().run()
PY
gsettings set org.gnome.shell enabled-extensions "['$id']"
gsettings set org.gnome.mutter workspaces-only-on-primary false
gsettings set org.gnome.mutter dynamic-workspaces false
gsettings set org.gnome.desktop.wm.preferences num-workspaces 4
gsettings --schemadir "$dir/schemas" set org.gnome.shell.extensions.aphenaris-control monitor-independent true
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 --virtual-monitor 1280x720 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 3
WAYLAND_DISPLAY=wayland-0 python3 "$HOME/windows.py" >"$HOME/editor" 2>&1 &
sleep 6
grep -E "INDEPENDENT|OUTPUTS|JS ERROR|Error:|CRITICAL" "$HOME/log" |tail -18
'
grep -q 'INDEPENDENT PASS' "$tmp/log"
! grep -Eq 'JS ERROR|Gjs-CRITICAL|GLib-GObject-CRITICAL' "$tmp/log"
