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
cat >"$tmp/probe" <<'JS'
        const later=(n,f)=>GLib.timeout_add(GLib.PRIORITY_DEFAULT,n,()=>{f();return false;});
        later(1500,()=>Main.overview.hide());
        later(2300,()=>{
            for(const name of ['calendar','weather','notes','system'])this.control.set_boolean('widget-'+name,true);
            this.control.set_string('widget-text','Demo');
            this.control.set_boolean('night-enabled',true);
        });
        later(5900,()=>{
            const w=this.widgets;
            print('WIDGETS view',w.actor?.mapped,w.actor?.width,w.actor?.height,w.actor?.x,w.actor?.y);
            print('WIDGETS content',w.labels.notes.text==='Demo' && w.labels.calendar.text.length>0 && w.labels.weather.text.length>0 && /CPU +[0-9]/.test(w.labels.system.text));
            this.control.set_string('widget-side','left');
            this.control.set_boolean('night-enabled',false);
        });
        later(6500,()=>{
            print('WIDGETS position',this.widgets.actor.x===24);
            for(const name of ['calendar','weather','notes','system'])this.control.set_boolean('widget-'+name,false);
            print('WIDGETS off',!this.widgets.actor && !this.widgets.timer && !this.night.timer);
        });
JS
sed -i "/^    enable() {/r $tmp/probe" "$dir/extension.js"
gsettings set org.gnome.shell enabled-extensions "['$id']"
dbus-run-session -- bash -ec '
gnome-shell --wayland --headless --virtual-monitor 1600x900 >"$HOME/log" 2>&1 & pid=$!
trap "kill $pid || true" EXIT
sleep 9
grep -E "WIDGETS|JS ERROR|CRITICAL" "$HOME/log"
'
for name in view content position off; do grep -q "^WIDGETS $name true" "$tmp/log"; done
! grep -Eq 'JS ERROR|CRITICAL' "$tmp/log"
