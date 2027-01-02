// SPDX-License-Identifier: GPL-2.0-or-later
import GLib from 'gi://GLib';

export function scheduledScheme(start,end,minute) {
    if(start===end)return null;
    const dark=start<end ? minute>=start && minute<end : minute>=start || minute<end;
    return dark?'prefer-dark':'default';
}

export class Night {
    constructor(settings,ui) {
        this.settings=settings;
        this.ui=ui;
        this.signal=settings.connect('changed',(_,key)=>{
            if(['night-enabled','night-start','night-end'].includes(key))this.sync();
        });
        this.sync();
    }
    sync() {
        this.stop();
        const s=this.settings;
        const now=GLib.DateTime.new_now_local();
        const value=s.get_boolean('night-enabled') && scheduledScheme(
            s.get_int('night-start'),s.get_int('night-end'),now.get_hour()*60+now.get_minute());
        if(!value) {
            const previous=s.get_string('night-previous');
            if(previous && this.ui.set_string('color-scheme',previous))s.reset('night-previous');
            return;
        }
        if(!s.get_string('night-previous'))s.set_string('night-previous',this.ui.get_string('color-scheme'));
        if(this.ui.get_string('color-scheme')!==value)this.ui.set_string('color-scheme',value);
        this.timer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,(60-now.get_second())*1000,()=>{
            this.timer=0;
            this.sync();
            return GLib.SOURCE_REMOVE;
        });
    }
    stop() {
        if(this.timer)GLib.Source.remove(this.timer);
        this.timer=0;
    }
    destroy() {
        this.stop();
        this.settings.disconnect(this.signal);
    }
}
