// SPDX-License-Identifier: GPL-2.0-or-later
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

// Mutter has a single active index. Translate each output's logical pages
// to native indices by a reversible rotation. Never hide or minimize actors.
export class MonitorSpaces {
    constructor(owner) {
        this.owner=owner;
        this.settings=owner.control;
        this.mutter=new Gio.Settings({schema_id:'org.gnome.mutter'});
        this.ids=[];
        this.offset=[];
        this.signals=[];
        const watch=(obj,key,cb)=>this.signals.push([obj,obj.connect(key,cb)]);
        for(const key of ['monitor-independent','monitor-pages','monitor-selected'])
            watch(this.settings,'changed::'+key,()=>this.sync());
        for(const key of ['dynamic-workspaces','workspaces-only-on-primary'])
            watch(this.mutter,'changed::'+key,()=>this.sync());
        watch(global.workspace_manager,'notify::n-workspaces',()=>this.sync());
        watch(global.workspace_manager,'active-workspace-changed',()=>this.sync(true));
        watch(Main.layoutManager,'monitors-changed',()=>this.refresh());
        this.refresh();
    }

    refresh() {
        this.request?.cancel();
        const token=this.request=new Gio.Cancellable();
        const service='org.gnome.Mutter.DisplayConfig';
        Gio.DBus.session.call(service,'/org/gnome/Mutter/DisplayConfig',service,
            'GetCurrentState',null,null,Gio.DBusCallFlags.NONE,3000,token,(bus,result)=>{
                if(token.is_cancelled())return;
                let outputs=[];
                try {outputs=bus.call_finish(result).deepUnpack()[2];}
                catch(e){console.warn(e.message);}
                const ids=Main.layoutManager.monitors.map(m=>
                    outputs.find(([x,y])=>x===m.x && y===m.y)?.[5][0][0]);
                this.sync(false,ids);
            });
    }

    pages(m) {
        const all=Array.from({length:this.count},(_,i)=>i);
        const saved=this.assigned[this.ids[m]];
        const valid=all.filter(i=>saved?.includes(i));
        return valid.length?valid:all;
    }

    toggle(m,i) {
        const pages=this.pages(m);
        const next=pages.includes(i)?pages.filter(j=>j!==i):[...pages,i];
        if(!next.length)return;
        const map={...this.assigned,[this.ids[m]]:next};
        if(next.length===this.count)delete map[this.ids[m]];
        this.settings.set_value('monitor-pages',new GLib.Variant('a{sai}',map));
    }

    physical(m,i) {
        return global.workspace_manager.get_workspace_by_index((i+(this.offset[m]||0))%this.count);
    }

    sync(native=false,ids=this.ids,stop=false) {
        const wm=global.workspace_manager;
        const current=wm.get_active_workspace_index();
        const count=wm.n_workspaces;
        const enabled=!stop && this.settings.get_boolean('monitor-independent') &&
            count>1 && ids.length>1 && ids.every(Boolean) &&
            !this.mutter.get_boolean('dynamic-workspaces') &&
            !this.mutter.get_boolean('workspaces-only-on-primary');
        if(!enabled && !this.enabled)return;
        const old=this.offset;
        const previous=this.count;
        this.ids=ids;
        this.count=count;
        this.assigned=this.settings.get_value('monitor-pages').deepUnpack();
        const saved=this.settings.get_value('monitor-selected').deepUnpack();
        const pointer=global.display.get_current_monitor();
        this.selected=ids.map((id,m)=>{
            const pages=this.pages(m);
            if(native && saved[id]===undefined)saved[id]=this.selected?.[m]??current;
            if(native && this.enabled && m===pointer && previous===count && old[m]!==undefined)
                saved[id]=(current-old[m]+count)%count;
            const wanted=saved[id]??(native?this.selected?.[m]:current);
            return pages.includes(wanted)?wanted:pages[0];
        });
        this.offset=enabled?this.selected.map(i=>(current-i+count)%count):[];
        this.enabled=enabled;
        for(const win of global.display.get_tab_list(Meta.TabList.NORMAL_ALL,null)) {
            if(win===this.carried || win.is_on_all_workspaces() || win.get_transient_for() || !win.get_workspace())continue;
            const m=win.get_monitor();
            const before=old[m]||0;
            if(before===(this.offset[m]||0) && (!before || count===previous))continue;
            const page=(win.get_workspace().index()-before+(previous||count))%(previous||count);
            const target=this.physical(m,Math.min(page,count-1));
            if(target && target!==win.get_workspace())win.change_workspace(target);
        }
        if(native && enabled)
            this.settings.set_value('monitor-selected',new GLib.Variant('a{si}',saved));
        this.owner.mission?.queue();
    }

    carry(win,m,step) {
        if(this.enabled) {
            const pages=this.pages(m);
            const next=pages[pages.indexOf(this.selected[m])+step];
            if(next===undefined)return false;
            // Keep the grabbed window on the visible native workspace.
            this.carried=win;
            try {this.activate(m,next);}
            finally {this.carried=null;}
            return this.selected[m]===next;
        }
        const wm=global.workspace_manager;
        const index=wm.get_active_workspace_index()+step;
        if(index<0 || index>=wm.n_workspaces)return false;
        const target=wm.get_workspace_by_index(index);
        Main.wm.actionMoveWindow(win,target);
        return true;
    }

    activate(m,i) {
        if(!this.enabled || !this.ids[m])return;
        if(!this.pages(m).includes(i))this.toggle(m,i);
        const saved=this.settings.get_value('monitor-selected').deepUnpack();
        this.settings.set_value('monitor-selected',new GLib.Variant('a{si}',{...saved,[this.ids[m]]:i}));
    }

    focus(win) {
        if(this.enabled && !win.is_on_all_workspaces()){
            const m=win.get_monitor();
            this.activate(m,(win.get_workspace().index()-this.offset[m]+this.count)%this.count);
        }
        Main.activateWindow(win);
    }

    destroy() {
        this.request?.cancel();
        for(const [obj,id] of this.signals)obj.disconnect(id);
        this.sync(false,this.ids,true);
    }
}
