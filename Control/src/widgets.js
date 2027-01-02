// SPDX-License-Identifier: GPL-2.0-or-later
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import Meta from 'gi://Meta';
import Pango from 'gi://Pango';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {tr} from './velText.js';
import {read} from './meters.js';
import {cpuCounters,memory,usage} from './metrics.js';

export class DesktopWidgets {
    constructor(owner) {
        this.settings=owner.control;
        this.ui=owner.ui;
        this.signals=[];
        const watch=(obj,key,cb)=>this.signals.push([obj,obj.connect(key,cb)]);
        watch(this.settings,'changed',(_,key)=>{
            if(key==='widget-text')this.refresh();
            else if(key.startsWith('widget-'))this.build();
        });
        watch(Main.layoutManager,'monitors-changed',()=>this.build());
        watch(global.display,'workareas-changed',()=>this.position());
        watch(global.display,'restacked',()=>this.stack());
        watch(Main.sessionMode,'updated',()=>this.build());
        watch(Main.overview,'showing',()=>this.clear());
        watch(Main.overview,'hidden',()=>this.build());
        this.build();
    }
    stack() {
        if(!this.actor)return;
        const group=global.window_group;
        const desktop=group.get_children().reverse().find(a=>a.meta_window?.get_window_type()===Meta.WindowType.DESKTOP);
        const base=desktop??Main.layoutManager._backgroundGroup;
        if(base?.get_parent()===group)group.set_child_above_sibling(this.actor,base);
        else group.set_child_below_sibling(this.actor,null);
    }
    position() {
        const monitor=Main.layoutManager.primaryMonitor;
        if(!this.actor || !monitor)return;
        const rect=Main.layoutManager.getWorkAreaForMonitor(monitor.index);
        const scale=St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const right=this.settings.get_string('widget-side')==='right';
        const height=this.actor.get_preferred_height(-1)[1];
        const fit=Math.min(1,(rect.height-100*scale)/Math.max(height,1),rect.width/(360*scale));
        this.actor.set_scale(Math.max(.1,fit),Math.max(.1,fit));
        this.actor.set_position(Math.round(rect.x+(right?rect.width-24*scale-this.actor.get_preferred_width(-1)[1]*fit:24*scale)),rect.y+20*scale);
    }
    build() {
        this.clear();
        if(Main.sessionMode.currentMode!=='user'||Main.overview.visible)return;
        const enabled=['calendar','weather','system','notes'].filter(k=>this.settings.get_boolean('widget-'+k));
        if(!enabled.length)return;
        this.actor=new St.BoxLayout({vertical:true,style:'spacing: 12px;'});
        global.window_group.add_child(this.actor);
        this.stack();
        this.labels={};
        const titles={calendar:tr('Kalender'),weather:tr('Wetter'),system:tr('Systemzustand'),notes:tr('Notizen')};
        const icons={calendar:'x-office-calendar-symbolic',weather:'weather-clear-symbolic',system:'utilities-system-monitor-symbolic',notes:'document-edit-symbolic'};
        for(const key of enabled) {
            const tile=new St.BoxLayout({vertical:true,style:'width: 276px; spacing: 9px; padding: 15px; border-radius: 17px; border: 1px solid rgba(146,205,255,0.28); background-color: rgba(11,21,45,0.88);'});
            const row=new St.BoxLayout({style:'spacing: 8px; color: #74e6ff; font-weight: bold;'});
            row.add_child(new St.Icon({icon_name:icons[key],icon_size:18}));
            row.add_child(new St.Label({text:titles[key]}));
            tile.add_child(row);
            this.labels[key]=new St.Label({style:'color: #f0f5ff; font-size: 11pt;'});
            const label=this.labels[key];
            label.set_width(276*St.ThemeContext.get_for_stage(global.stage).scale_factor);
            label.clutter_text.line_wrap=true;
            label.clutter_text.line_wrap_mode=Pango.WrapMode.WORD_CHAR;
            label.clutter_text.ellipsize=Pango.EllipsizeMode.NONE;
            tile.add_child(label);
            this.actor.add_child(tile);
        }
        this.refresh();
        if(enabled.some(k=>k!=='notes'))this.clock=GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,30,()=>{
            this.refresh();
            return GLib.SOURCE_CONTINUE;
        });
        if(this.labels.system) {
            this.cancel=new Gio.Cancellable();
            this.sample(this.cancel);
            this.timer=GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,3,()=>{
                this.sample(this.cancel);
                return GLib.SOURCE_CONTINUE;
            });
        }
    }
    refresh() {
        if(!this.actor)return;
        const {calendar,weather,notes}=this.labels;
        const menu=Main.panel.statusArea.dateMenu;
        if(calendar) {
            const now=new Date(),end=new Date();
            end.setHours(24,0,0,0);
            const fmt=this.ui.get_string('clock-format')==='12h'?'%I:%M %p':'%H:%M';
            const events=(menu?._eventSource?.getEvents(now,end)??[]).slice(0,3);
            calendar.text=GLib.DateTime.new_now_local().format('%A, %d. %B')+'\n'+
                (events.map(e=>(e.date<now?tr('Heute'):GLib.DateTime.new_from_unix_local(Math.floor(e.date/1000)).format(fmt))+
                '   '+String(e.summary).replace(/\s+/g,' ')).join('\n')||tr('Keine weiteren Termine angezeigt'));
        }
        if(weather) {
            const client=menu?._weatherItem?._weatherClient;
            if(client?.hasLocation && !client.loading && (!this.lastWeather || Date.now()-this.lastWeather>900000)){
                this.lastWeather=Date.now();
                client.update();
            }
            const info=client?.info;
            weather.text=info?.is_valid() ? info.get_location_name()+'   '+info.get_temp_summary()+'\n'+info.get_sky() :
                tr('Keine Wetterdaten · GNOME Wetter einrichten');
        }
        if(notes) {
            notes.text=this.settings.get_string('widget-text').slice(0,320)||tr('Notizen in Control → Desktop bearbeiten');
        }
        this.position();
    }
    async sample(cancel) {
        if(this.busy)return;
        this.busy=true;
        try {
            const [stat,mem]=await Promise.all([read('/proc/stat',cancel),read('/proc/meminfo',cancel)]);
            if(cancel.is_cancelled())return;
            const cpu=cpuCounters(stat??'');
            this.labels.system.text='CPU   '+(usage(this.last,cpu)??'–')+' %       RAM   '+(memory(mem??'')?.percent??'–')+' %';
            this.last=cpu;
            this.position();
        } finally {this.busy=false;}
    }
    clear() {
        this.cancel?.cancel();
        this.cancel=null;
        this.last=null;
        for(const id of [this.timer,this.clock])if(id)GLib.Source.remove(id);
        this.timer=this.clock=0;
        this.actor?.destroy();
        this.actor=null;
    }
    destroy() {
        for(const [obj,id] of this.signals)obj.disconnect(id);
        this.clear();
    }
}
