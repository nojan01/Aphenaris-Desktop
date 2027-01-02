// SPDX-License-Identifier: GPL-2.0-or-later
import {Night,scheduledScheme} from './src/night.js';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
if(GLib.getenv('GSETTINGS_BACKEND')!=='memory')throw Error('Use GSETTINGS_BACKEND=memory');
function check(ok){if(!ok)throw Error('schedule');}
for(const [start,end] of [[1200,420],[300,900],[0,1439]]){
    for(let i=0;i<1440;i++){
        const expected=(i-start+1440)%1440<(end-start+1440)%1440;
        check(scheduledScheme(start,end,i)===(expected?'prefer-dark':'default'));
    }
}
check(scheduledScheme(0,0,123)===null);
const ui=new Gio.Settings({schema_id:'org.gnome.desktop.interface'});
const settings=new Gio.Settings({schema_id:'org.gnome.shell.extensions.aphenaris-control'});
ui.set_string('color-scheme','prefer-light');
const night=new Night(settings,ui);
settings.set_boolean('night-enabled',true);
check(night.timer>0 && settings.get_string('night-previous')==='prefer-light');
settings.set_boolean('night-enabled',false);
check(ui.get_string('color-scheme')==='prefer-light' && !night.timer);
night.destroy();
print('4320 minutes and manual mode OK');
