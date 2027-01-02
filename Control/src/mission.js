// SPDX-License-Identifier: GPL-2.0-or-later
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as DND from 'resource:///org/gnome/shell/ui/dnd.js';
import {tr} from './velText.js';

function box(vertical=false,style='spacing: 10px;') {
    return new St.BoxLayout({vertical,style});
}

export class Mission {
    constructor(owner) {
        this.owner=owner;
        this.signals=[];
        this.root=new St.Widget({reactive:true,layout_manager:new Clutter.FixedLayout(),
            style:'background-color: rgba(3,8,22,0.87);'});
        this.root.set_size(global.stage.width,global.stage.height);
        Main.uiGroup.add_child(this.root);
        this.grab=Main.pushModal(this.root);
        if(this.grab.get_seat_state()!==Clutter.GrabState.ALL) {
            this.close();
            return;
        }
        owner.mission=this;
        const m=Main.layoutManager.primaryMonitor;
        const scale=St.ThemeContext.get_for_stage(global.stage).scale_factor;
        this.width=Math.floor(m.width/scale);
        const area=box(true,'spacing: 16px; padding: 24px;');
        // Use stage coordinates even when the primary monitor isn't leftmost.
        area.set_position(m.x,m.y);
        area.set_size(m.width,m.height);
        this.root.add_child(area);
        const head=box();
        head.add_child(new St.Label({text:'Mission Control',style:'font-size: 19pt; font-weight: bold; color: white;',x_expand:true}));
        const exit=new St.Button({label:tr('Schließen')+'   Esc',can_focus:true,style_class:'button'});
        exit.connect('clicked',()=>this.close());
        head.add_child(exit);
        area.add_child(head);
        area.add_child(new St.Label({text:tr('Fenster anklicken oder auf eine andere Arbeitsfläche oder einen Monitor ziehen.'),style:'color: #bdd2ed;'}));
        const scroll=new St.ScrollView({y_expand:true,hscrollbar_policy:St.PolicyType.NEVER});
        this.list=box(true,'spacing: 14px;');
        scroll.set_child(this.list);
        area.add_child(scroll);
        this.root.connect('key-press-event',(_,event)=>{
            if(event.get_key_symbol()!==Clutter.KEY_Escape)return Clutter.EVENT_PROPAGATE;
            this.close();
            return Clutter.EVENT_STOP;
        });
        this.watch(Main.layoutManager,'monitors-changed',()=>this.close());
        this.watch(Main.sessionMode,'updated',()=>this.close());
        for(const signal of ['notify::n-workspaces','active-workspace-changed'])
            this.watch(global.workspace_manager,signal,()=>this.queue());
        for(const signal of ['window-created','window-entered-monitor','window-left-monitor'])
            this.watch(global.display,signal,()=>this.queue());
        this.render();
        exit.grab_key_focus();
    }

    watch(obj,name,fn) {
        this.signals.push([obj,obj.connect(name,fn)]);
    }

    queue() {
        if(this.timer || !this.root)return;
        this.timer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,120,()=>{
            if(this.dragging)return GLib.SOURCE_CONTINUE;
            this.timer=0;
            this.render();
            return GLib.SOURCE_REMOVE;
        });
    }

    render() {
        this.list.destroy_all_children();
        const wm=global.workspace_manager;
        const windows=global.display.get_tab_list(Meta.TabList.NORMAL_ALL,null)
            .filter(w=>!w.is_skip_taskbar());
        const monitors=Main.layoutManager.monitors;
        const across=Math.min(monitors.length,Math.max(1,Math.floor((this.width-48)/350)));
        const columns=Math.max(1,Math.floor(((this.width-64)/across-26)/222));
        for(let i=0;i<wm.n_workspaces;i++) {
            const ws=wm.get_workspace_by_index(i);
            const layout=this.owner.monitorSpaces;
            let row;
            for(const [index,m] of monitors.entries()) {
                if(index%across===0) {
                    row=box();
                    this.list.add_child(row);
                }
                const independent=layout.enabled;
                const active=independent?layout.selected[m.index]===i:ws===wm.get_active_workspace();
                const target=independent?layout.physical(m.index,i):ws;
                const items=windows.filter(w=>w.get_monitor()===m.index && w.located_on_workspace(target));
                const cell=box(true);
                cell.reactive=true;
                cell.x_expand=true;
                cell.width=Math.floor((this.width-80)/across-10)*St.ThemeContext.get_for_stage(global.stage).scale_factor;
                row.add_child(cell);
                const paint=over=>cell.style='padding: 12px; spacing: 10px; border-radius: 16px; border: 1px solid '+
                    (over?'#79f8ff':active?'#317d9c':'#30435f')+'; background-color: '+(over?'#164159':'#101d33')+';';
                paint(false);
                const label=tr('Arbeitsfläche')+' '+(i+1)+'   ·   Monitor '+(m.index+1)+'   ·   '+(independent?layout.ids[m.index]:m.width+' × '+m.height);
                const title=new St.Button({label,can_focus:true,x_align:Clutter.ActorAlign.START,
                    style:'font-weight: bold; color: '+(active?'#6aeaff':'#ccdaf0')+'; padding: 5px;'});
                title.connect('clicked',()=>{this.close();if(independent)layout.activate(m.index,i);else ws.activate(global.get_current_time());});
                cell.add_child(title);
                if(independent) {
                    const pages=layout.pages(m.index);
                    const assigned=pages.includes(i);
                    const busy=items.some(w=>!w.is_on_all_workspaces());
                    const locked=assigned && (pages.length===1 || busy);
                    const assign=new St.Button({can_focus:!locked,reactive:!locked,
                        label:assigned?(busy?tr('Zugeordnet · belegt'):pages.length===1?tr('Letzte Zuordnung'):tr('✓ Zugeordnet')):tr('+ Zuordnen'),
                        style:'border-radius: 8px; padding: 6px; background-color: '+(assigned?'#14536a':'#253249')+'; color: white;'});
                    if(!locked)assign.connect('clicked',()=>layout.toggle(m.index,i));
                    cell.add_child(assign);
                    if(!assigned && !busy){title.reactive=false;title.can_focus=false;cell.opacity=165;continue;}
                }
                cell._delegate={
                    handleDragOver:source=>{
                        if(!source.missionWindow)return DND.DragMotionResult.CONTINUE;
                        this.highlight(paint);
                        return DND.DragMotionResult.MOVE_DROP;
                    },
                    acceptDrop:source=>{
                        const win=source.missionWindow;
                        if(!win || !win.get_compositor_private())return false;
                        if(win.get_monitor()!==m.index)win.move_to_monitor(m.index);
                        if(!win.is_on_all_workspaces() && win.get_workspace()!==target)win.change_workspace(target);
                        this.queue();
                        return true;
                    },
                };

                if(!items.length) {
                    const empty=new St.Button({label:tr('Fenster hier ablegen'),style:'padding: 20px; color: #94aacb;'});
                    empty.connect('clicked',()=>{this.close();if(independent)layout.activate(m.index,i);else ws.activate(global.get_current_time());});
                    cell.add_child(empty);
                }
                let line;
                items.forEach((w,n)=>{
                    if(n%columns===0){line=box();cell.add_child(line);}
                    line.add_child(this.card(w));
                });
            }
        }
    }

    highlight(paint) {
        if(this.paint===paint)return;
        this.paint?.(false);
        this.paint=paint;
        paint?.(true);
    }

    card(win) {
        const app=Shell.WindowTracker.get_default().get_window_app(win);
        const title=win.get_title()||app?.get_name()||'';
        const content=box(true,'spacing: 6px;');
        const preview=new St.Widget({layout_manager:new Clutter.BinLayout(),style:'width: 194px; height: 110px; background-color: #080f1f; border-radius: 8px;'});
        const actor=win.get_compositor_private();
        if(actor && actor.width && actor.height) {
            const scale=Math.min(194/actor.width,110/actor.height)*St.ThemeContext.get_for_stage(global.stage).scale_factor;
            preview.add_child(new Clutter.Clone({source:actor,width:actor.width*scale,height:actor.height*scale,
                x_align:Clutter.ActorAlign.CENTER,y_align:Clutter.ActorAlign.CENTER}));
        } else if(app)preview.add_child(app.create_icon_texture(44));
        content.add_child(preview);
        const caption=box();
        if(app)caption.add_child(app.create_icon_texture(18));
        caption.add_child(new St.Label({text:title,style:'width: 164px; color: white;'}));
        content.add_child(caption);
        const button=new St.Button({child:content,can_focus:true,accessible_name:title,track_hover:true});
        const paint=()=>button.style='padding: 7px; border-radius: 10px; background-color: '+
            (button.hover||button.has_key_focus()?'#245675':'#1b2c47')+';';
        paint();
        button.connect('notify::hover',paint);
        button.connect('key-focus-in',paint);
        button.connect('key-focus-out',paint);
        button.connect('clicked',()=>{this.close();if(win.get_compositor_private())this.owner.monitorSpaces.focus(win);});
        const id=win.connect('unmanaged',()=>this.queue());
        button.connect('destroy',()=>win.disconnect(id));
        button._delegate={missionWindow:win,getDragActorSource:()=>button,getDragActor:()=>new Clutter.Clone({source:button,width:button.width,height:button.height})};
        const drag=DND.makeDraggable(button,{dragActorOpacity:205});
        drag.connect('drag-begin',()=>{this.dragging=true;});
        drag.connect('drag-end',()=>{this.dragging=false;this.highlight(null);});
        return button;
    }

    close() {
        if(!this.root)return;
        for(const [obj,id] of this.signals)obj.disconnect(id);
        if(this.timer)GLib.Source.remove(this.timer);
        Main.popModal(this.grab);
        this.root.destroy();
        this.root=null;
        this.owner.mission=null;
    }
}
