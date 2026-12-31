// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import St from 'gi://St';
import GLib from 'gi://GLib';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {modes} from './desktopModes.js';
import {tr} from './velText.js';

const WIDTH=16, HEIGHT=120;
const icons=['computer','folder-documents','user-home','x-office-presentation','applications-games'];

export class ProfileDock {
    constructor(manager) {
        this.manager=manager;
        this.hooks=[];
        const watch=(obj,signal,fn)=>this.hooks.push([obj,obj.connect(signal,fn)]);
        watch(manager.control,'changed::profile-names',()=>this.rebuild());
        watch(manager.control,'changed::profile-edge',()=>this.rebuild());
        watch(manager.control,'changed::active-profile',()=>this.mark());
        watch(Main.layoutManager,'monitors-changed',()=>this.rebuild());
        watch(Main.overview,'showing',()=>this.clear());
        watch(Main.overview,'hidden',()=>this.rebuild());
        watch(Main.sessionMode,'updated',()=>this.rebuild());
        this.rebuild();
    }

    rebuild() {
        this.clear();
        const edge=this.manager.control.get_string('profile-edge');
        const monitor=Main.layoutManager.primaryMonitor;
        if (edge==='off'|| !monitor || Main.overview.visible || Main.sessionMode.currentMode!=='user') return;
        this.monitor=monitor;
        this.right=edge==='right';
        this.grip=new St.Button({width:WIDTH,height:HEIGHT,track_hover:true,
            accessible_name:tr('Desktop-Profile'),
            style:'background-color:rgba(15,27,54,0.82);border-radius:5px;',
            child:new St.Widget({width:5,height:82,x_align:Clutter.ActorAlign.CENTER,
                y_align:Clutter.ActorAlign.CENTER,style:'background-color:#61deef;border-radius:2px;'})});
        this.box=new St.BoxLayout({vertical:true,visible:false,reactive:true,track_hover:true,
            style:'spacing:3px;padding:7px;background-color:rgba(14,22,44,0.97);border:1px solid #435981;border-radius:14px;'});
        this.buttons=modes.map(([id],i)=>{
            const title=this.manager.title(id);
            const line=new St.BoxLayout({style:'spacing:10px;'});
            line.add_child(new St.Icon({icon_name:icons[i]+'-symbolic',icon_size:19}));
            line.add_child(new St.Label({text:title,y_align:Clutter.ActorAlign.CENTER}));
            const b=new St.Button({child:line,accessible_name:title,track_hover:true,
                x_align:Clutter.ActorAlign.FILL});
            b.connect('notify::hover',()=>this.mark());
            b.connect('clicked',()=>{
                this.box.hide();
                try {this.manager.switchTo(id);}
                catch(e) {console.error(e);Main.notifyError('Aphenaris',tr('Profilwechsel fehlgeschlagen.'));}
            });
            if (i) this.box.add_child(new St.Widget({
                reactive:false, style:'height:1px;margin:0 10px;background-color:rgba(173,199,230,0.24);',
            }));
            this.box.add_child(b);
            return b;
        });
        this.mark();
        this.grip.set_position(this.right?monitor.x+monitor.width-WIDTH:monitor.x,
            monitor.y+Math.round((monitor.height-HEIGHT)/2));
        // GNOME forces tracked chrome visible outside fullscreen, even on first add.
        // Only the grip follows that policy. The flyout must start and stay closed.
        for(const actor of [this.grip,this.box]) {
            Main.layoutManager.addChrome(actor,{affectsStruts:false,trackFullscreen:actor===this.grip});
            actor.connect('notify::hover',()=>this.hover());
        }
        this.grip.connect('notify::visible',()=>{
            if(!this.grip.visible) this.box.hide();
        });
        this.grip.connect('clicked',()=>this.open());
    }

    mark() {
        this.buttons?.forEach((b,i)=>{
            const active=this.manager.current===modes[i][0];
            b.style='padding:8px 12px;border-radius:8px;text-align:left;color:'+
                (active?'#73f4ff':'#eaf3ff')+';background-color:'+
                (b.hover?'#284e72':active?'#113d50':'transparent')+';';
        });
    }

    open() {
        if(!this.grip.mapped) return;
        const m=this.monitor;
        this.box.show();
        const [,w]=this.box.get_preferred_width(-1);
        const [,h]=this.box.get_preferred_height(w);
        this.box.set_position(this.right?m.x+m.width-WIDTH-w:m.x+WIDTH,m.y+Math.round((m.height-h)/2));
    }

    hover() {
        if(this.timer) GLib.Source.remove(this.timer);
        this.timer=0;
        if (this.box.hover) return;
        this.timer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,this.grip.hover?220:350,()=>{
            this.timer=0;
            if (this.grip.hover) this.open();
            else if (!this.box.hover) this.box.hide();
            return GLib.SOURCE_REMOVE;
        });
    }

    clear() {
        this.buttons=null;
        for(const actor of [this.grip,this.box]) {
            if(!actor) continue;
            Main.layoutManager.removeChrome(actor);
            actor.destroy();
        }
        if(this.timer) GLib.Source.remove(this.timer);
        this.timer=0;
        this.box=this.grip=null;
    }

    destroy() {
        for(const [obj,id] of this.hooks) obj.disconnect(id);
        this.clear();
    }
}
