import {NotificationHistory} from './notifications.js';
import {ClipboardHistory} from './clipboard.js';
import {modes} from './desktopModes.js';
import {fillSpaces} from './spaces.js';
import {UpdateIndicator} from './updateIndicator.js';
import {Meters} from './meters.js';
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import Shell from 'gi://Shell';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import * as SystemActions from 'resource:///org/gnome/shell/misc/systemActions.js';

export class TopBar {
    constructor(owner) {
        this.owner=owner;
        this.settings=owner.control;
        this.panel=Main.panel;
        this.tracker=Shell.WindowTracker.get_default();
        this.action=SystemActions.getDefault();
        this.signals=[];
    }

    watch(obj,event,fn) {
        this.signals.push([obj,obj.connect(event,fn)]);
    }

    enable() {
        const panel=this.panel;
        this.originalStyle=panel.style;
        this.activities=panel.statusArea.activities?.container;
        this.wasVisible=this.activities?.visible;
        this.clock=panel.statusArea.dateMenu.container;
        this.home=this.clock.get_parent();
        this.index=this.home.get_children().indexOf(this.clock);
        this.button=new PanelMenu.Button(0,'Aphenaris');
        const box=new St.BoxLayout({style_class:'vel-brand'});
        const logo=new Gio.FileIcon({file:this.owner.dir.get_child('panel-logo.svg')});
        box.add_child(new St.Icon({gicon:logo,icon_size:24}));
        this.label=new St.Label({y_align:Clutter.ActorAlign.CENTER,style_class:'vel-app-name'});
        box.add_child(this.label);
        this.button.add_child(box);
        panel.addToStatusArea('aphenaris-main',this.button,0,'left');
        const menu=this.button.menu;
        const launch=id=>{
            const app=Shell.AppSystem.get_default().lookup_app(id);
            if(app) app.activate();
            else Main.notifyError('Aphenaris','Anwendung nicht gefunden: '+id);
        };
        menu.addAction('Aphenaris Control',()=>launch('local.aphenaris.Control.desktop'),'preferences-other-symbolic');
        menu.addAction('Atlas',()=>this.owner.openAtlas(),'computer-symbolic');
        menu.addAction('Geräteverwaltung',()=>Gio.Subprocess.new(['/usr/bin/python3',
            this.owner.dir.get_child('devices.py').get_path()],Gio.SubprocessFlags.NONE),'drive-harddisk-symbolic');
        menu.addAction('Nova',()=>this.owner.openNova(),'view-calendar-symbolic');
        menu.addAction('App-Manager',()=>launch('local.aphenaris.AppManager.desktop'),'view-list-symbolic');
        menu.addAction('Kernelstartprotokoll',()=>launch('local.aphenaris.KernelLog.desktop'),'text-x-generic-symbolic');
        menu.addAction('Aphenaris-Hilfe',()=>launch('local.aphenaris.Help.desktop'),'help-browser-symbolic');
        const manager=this.owner.desktopModes;
        const picker=new PopupMenu.PopupSubMenuMenuItem('Desktop-Profile',true);
        picker.icon.icon_name='preferences-desktop-symbolic';
        menu.addMenuItem(picker);
        const choices=modes.map(([id,title],i)=>{
            if (i) picker.menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            return picker.menu.addAction(title,()=>{
                try {manager.switchTo(id);}
                catch(e) {console.error(e);Main.notifyError('Aphenaris','Profilwechsel fehlgeschlagen.');}
            });
        });
        const mark=()=>choices.forEach((item,i)=>{
            item.setOrnament(modes[i][0]===manager.current?PopupMenu.Ornament.DOT:PopupMenu.Ornament.NONE);
            item.label.text=manager.title(modes[i][0])+(this.settings.get_boolean('profile-shortcuts')?'    Super + Alt + '+(i+1):'');
        });
        this.watch(this.settings,'changed::profile-shortcuts',mark);
        this.watch(this.settings,'changed::profile-names',mark);
        this.watch(manager.control,'changed::active-profile',mark);
        mark();
        this.spaces=new PopupMenu.PopupSubMenuMenuItem('Arbeitsflächen',true);
        this.spaces.icon.icon_name='view-paged-symbolic';
        menu.addMenuItem(this.spaces);
        this.attachSideMenus(menu,[picker,this.spaces]);
        this.watch(menu,'open-state-changed',(_,open)=>{
            if(open && this.spaces.visible) fillSpaces(this.spaces,()=>this.owner.openMission(),this.owner.monitorSpaces);
        });
        menu.addAction('Systemeinstellungen',()=>launch('org.gnome.Settings.desktop'),'preferences-system-symbolic');
        menu.addAction('Aktivitäten',()=>Main.overview.toggle(),'view-grid-symbolic');
        menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const actions=[
            ['Bildschirm sperren','LockScreen','system-lock-screen-symbolic'],
            ['Bereitschaft','Suspend','weather-clear-night-symbolic'],
            ['Abmelden …','Logout','system-log-out-symbolic'],
            ['Neu starten …','Restart','system-reboot-symbolic'],
            ['Ausschalten …','PowerOff','system-shutdown-symbolic'],
        ].map(([label,key,icon])=>[menu.addAction(label,()=>this.action['activate'+key](),icon),key]);
        for(const [item,key] of actions) {
            const prop='can'+key.replace(/[A-Z]/g,c=>'-'+c.toLowerCase());
            this.watch(this.action,'notify::'+prop,()=>{item.visible=this.action['can'+key];});
        }
        this.watch(menu,'open-state-changed',(_,open)=>{
            if(!open) return;
            this.action.forceUpdate();
            for(const [item,key] of actions) item.visible=this.action['can'+key];
        });
        this.watch(this.tracker,'notify::focus-app',()=>this.updateLabel());
        this.watch(Main.overview,'showing',()=>this.updateLabel(true));
        this.watch(Main.overview,'hidden',()=>this.updateLabel(false));
        this.updates=new UpdateIndicator(this.settings);
        this.notifications=new NotificationHistory(this.settings);
        this.history=new ClipboardHistory(this.settings);
        this.meters=new Meters(this.settings,()=>this.owner.openAtlas());
        this.meters.configure();
        this.watch(this.settings,'changed',(_,key)=>{
            if(['panel-cpu','panel-ram','panel-up','panel-down','panel-interval'].includes(key)) {
                this.meters.configure();
                return;
            }
            if(key.startsWith('panel-')) this.update();
        });
        this.update();
    }

    attachSideMenus(menu,items) {
        // Both flyouts share the menu grab and the same right-hand column.
        const columns=new St.BoxLayout();
        const bin=menu.actor.bin;
        bin.set_child(null);
        columns.add_child(menu.box);
        bin.set_child(columns);
        for (const item of items) {
            item.add_style_class_name('vel-spaces-toggle');
            menu.box.remove_child(item.menu.actor);
            columns.add_child(item.menu.actor);
            this.attachSide(menu,item,items);
        }
    }

    cancelSideHover() {
        if(this.sideHoverId) GLib.Source.remove(this.sideHoverId);
        this.sideHoverId=0;
        this.sideHoverItem=null;
    }

    attachSide(menu,item,items) {
        const side=item.menu;
        this.watch(item,'notify::hover',()=>{
            if(!item.hover) {
                if(this.sideHoverItem===item) this.cancelSideHover();
                return;
            }
            this.cancelSideHover();
            if(!menu.isOpen || side.isOpen) return;
            this.sideHoverItem=item;
            this.sideHoverId=GLib.timeout_add(GLib.PRIORITY_DEFAULT,140,()=>{
                this.sideHoverId=0;
                this.sideHoverItem=null;
                if(menu.isOpen && item.mapped && item.hover && !side.isOpen)
                    side.open();
                return GLib.SOURCE_REMOVE;
            });
        });
        side.actor.style_class='popup-menu-content vel-spaces';
        side.actor.hscrollbar_policy=St.PolicyType.NEVER;
        const open=side.open.bind(side);
        const close=side.close.bind(side);
        side.open=()=>{
            this.cancelSideHover();
            if(side.isOpen) return;
            for (const other of items)
                if (other!==item && other.menu.isOpen) other.menu.close();
            const scale=St.ThemeContext.get_for_stage(global.stage).scale_factor;
            const height=menu.box.height || menu.box.get_preferred_height(-1)[1];
            const monitor=Main.layoutManager.findMonitorForActor(this.button);
            const width=menu.box.width || menu.box.get_preferred_width(-1)[1];
            const available=(monitor.width-width)/scale-48;
            side.actor.set_style('max-height: '+Math.floor(height/scale)+'px; max-width: '+
                Math.max(100,Math.min(390,Math.floor(available)))+'px;');
            open(false);
            side.actor.vscrollbar_policy=St.PolicyType.AUTOMATIC;
            item._triangle.rotation_angle_z=0;
            side.actor.vadjustment.value=0;
            side.actor.remove_transition('translation-x');
            side.actor.remove_transition('opacity');
            side.actor.translation_x=0;
            side.actor.opacity=255;
            if(St.Settings.get().enable_animations) {
                side.actor.translation_x=-12;
                side.actor.opacity=0;
                side.actor.ease({translation_x:0,opacity:255,duration:140,
                    mode:Clutter.AnimationMode.EASE_OUT_QUAD});
            }
        };
        side.close=()=>close(false);
        this.watch(menu,'open-state-changed',(_,open)=>{
            if(!open) {this.cancelSideHover();side.close();}
        });
    }

    updateLabel(overview=Main.overview.visible) {
        const app=this.tracker.focus_app;
        const desktop=!app || app.get_id()?.includes('rastersoft.ding');
        this.label.text=overview?'Aktivitäten':desktop?'Schreibtisch':app.get_name();
        this.label.visible=this.settings.get_boolean('panel-app');
    }

    moveClock(parent,index) {
        const old=this.clock.get_parent();
        if(old===parent) return;
        old?.remove_child(this.clock);
        parent.insert_child_at_index(this.clock,index);
    }

    update() {
        this.updateLabel();
        this.spaces.visible=this.settings.get_boolean('panel-spaces');
        if(!this.spaces.visible) this.spaces.menu.close();
        if(this.activities) this.activities.visible=this.wasVisible && this.settings.get_boolean('panel-activities');
        const pos=this.settings.get_string('panel-clock');
        if(pos==='right') this.moveClock(this.panel._rightBox,0);
        else if(pos==='left') this.moveClock(this.panel._leftBox,-1);
        else this.moveClock(this.home,this.index);
        this.style();
    }

    style() {
        const styled=Main.uiGroup.has_style_class_name('vel-day') || Main.uiGroup.has_style_class_name('vel-night');
        if(!styled) {
            this.panel.remove_style_class_name('vel-panel');
            this.panel.style=this.originalStyle;
            return;
        }
        const light=Main.uiGroup.has_style_class_name('vel-day');
        const alpha=1-this.settings.get_int('panel-transparency')/100;
        const start=light?'218,245,255':'12,32,51';
        const end=light?'237,231,255':'34,23,60';
        this.panel.add_style_class_name('vel-panel');
        this.panel.style=(this.originalStyle ? this.originalStyle+';' : '')+'background-color: transparent;'+
            'background-gradient-direction: horizontal;'+
            'background-gradient-start: rgba('+start+','+alpha+');'+
            'background-gradient-end: rgba('+end+','+alpha+');';
    }

    disable() {
        this.cancelSideHover();
        for(const [obj,id] of this.signals) obj.disconnect(id);
        this.signals=[];
        this.notifications?.destroy();
        this.history?.destroy();
        this.updates?.destroy();
        this.meters?.stop();
        this.button?.destroy();
        this.moveClock(this.home,this.index);
        if(this.activities) this.activities.visible=this.wasVisible;
        this.panel.remove_style_class_name('vel-panel');
        this.panel.style=this.originalStyle;
    }
}
