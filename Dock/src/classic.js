// SPDX-License-Identifier: GPL-2.0-or-later
import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {AppMenu} from 'resource:///org/gnome/shell/ui/appMenu.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {candidates} from './icons.js';

const categories=[
    ['Office','Büro','x-office-document-symbolic'],
    ['Network','Internet','web-browser-symbolic'],
    ['Graphics','Grafik','image-x-generic-symbolic'],
    ['AudioVideo','Multimedia','audio-x-generic-symbolic'],
    ['Development','Entwicklung','utilities-terminal-symbolic'],
    ['Game','Spiele','applications-games-symbolic'],
    ['Education','Bildung','accessories-dictionary-symbolic'],
    ['Settings','Einstellungen','preferences-system-symbolic'],
    ['System','System','computer-symbolic'],
    ['Utility','Zubehör','applications-utilities-symbolic'],
    ['Other','Sonstige','application-x-executable-symbolic'],
];
const normalize=s=>s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'');

function list(parent) {
    const scroll=new St.ScrollView({x_expand:true,y_expand:true});
    scroll.set_policy(St.PolicyType.NEVER,St.PolicyType.AUTOMATIC);
    const column=new St.BoxLayout({vertical:true,style_class:'vel-classic-col'});
    scroll.set_child(column);
    parent.add_child(scroll);
    return column;
}

function button(parent,name,icon,action) {
    const b=new St.Button({style_class:'vel-classic-row',can_focus:true,
        x_expand:true,track_hover:true,accessible_name:name});
    const line=new St.BoxLayout({style:'spacing: 10px;',x_expand:true,x_align:Clutter.ActorAlign.START});
    line.add_child(icon);
    line.add_child(new St.Label({text:name,x_align:Clutter.ActorAlign.START,y_align:Clutter.ActorAlign.CENTER,x_expand:true}));
    b.set_child(line);
    b.connect('clicked',action);
    parent.add_child(b);
    return b;
}

export class Classic {
    constructor(tile,dock) {
        this.tile=tile;
        this.dock=dock;
        const [x,y]=tile.get_transformed_position();
        const mon=Main.layoutManager.findMonitorForActor(tile)??Main.layoutManager.primaryMonitor;
        const distances=[y-mon.y,mon.x+mon.width-x-tile.width,mon.y+mon.height-y-tile.height,x-mon.x];
        const anchor=[St.Side.TOP,St.Side.RIGHT,St.Side.BOTTOM,St.Side.LEFT][distances.indexOf(Math.min(...distances))];
        // Dash temporarily unmaps the launcher during redisplay. Anchor to the stable bar.
        const group=dock._arrange.groups.find(g=>g.dock.contains(tile));
        const findBar=actor=>actor.has_style_class_name?.('dash-background')
            ? actor : actor.get_children().map(findBar).find(Boolean);
        const bar=group && findBar(group.dock);
        this.popup=new PopupMenu.PopupMenu(bar||tile,bar?0:0.5,anchor);
        Main.uiGroup.add_child(this.popup.actor);
        this.popup.actor.hide();
        this.manager=new PopupMenu.PopupMenuManager(tile);
        this.manager.addMenu(this.popup);
        const item=new PopupMenu.PopupBaseMenuItem({reactive:false,can_focus:false,activate:false});
        item.style='padding: 0;';
        this.popup.addMenuItem(item);
        const scale=St.ThemeContext.get_for_stage(global.stage).scale_factor;
        const root=new St.BoxLayout({vertical:true,style_class:'vel-classic',
            width:Math.min(530*scale,mon.width-90*scale),height:Math.min(495*scale,mon.height-200*scale)});
        item.add_child(root);
        this.entry=new St.Entry({hint_text:'Programme suchen …',can_focus:true,reactive:true,
            style_class:'vel-classic-search',accessible_name:'Programme suchen'});
        this.entry.set_primary_icon(new St.Icon({icon_name:'edit-find-symbolic',icon_size:17}));
        root.add_child(this.entry);
        const body=new St.BoxLayout({y_expand:true,style:'spacing: 10px;'});
        root.add_child(body);
        this.left=list(body);
        this.left.get_parent().set_width(184*scale);
        this.left.get_parent().x_expand=false;
        this.right=list(body);
        this.entry.clutter_text.connect('text-changed',()=>this.render());
        this.entry.clutter_text.connect('activate',()=>this.first?.emit('clicked',1));
        this.entry.clutter_text.connect('key-press-event',(_,event)=>{
            if(event.get_key_symbol()!==Clutter.KEY_Down || !this.first)return Clutter.EVENT_PROPAGATE;
            this.first.grab_key_focus();
            return Clutter.EVENT_STOP;
        });
        this.popup.connect('open-state-changed',(_,open)=>{
            if(open)this.entry.clutter_text.grab_key_focus();
            else {this.cancelHover();this.clearContext();}
        });
    }

    cancelHover() {
        if(this.hoverTimer)GLib.Source.remove(this.hoverTimer);
        this.hoverTimer=0;
        this.hoverButton=null;
    }

    toggle() {
        if(this.popup.isOpen){this.popup.close();return;}
        const pinned=global.settings.get_strv('favorite-apps');
        this.apps=Shell.AppSystem.get_default().get_installed().filter(a=>a.should_show()).map(info=>{
            const name=info.get_display_name(),id=info.get_id();
            const groups=(info.get_categories()??'').split(';');
            if(groups.includes('Video')||groups.includes('Audio'))groups.push('AudioVideo');
            return {id,name,info,rank:pinned.indexOf(id),
                category:categories.find(([key])=>groups.includes(key))?.[0]??'Other',
                terms:normalize([name,id,info.get_generic_name(),...(info.get_keywords()??[])].join(' '))};
        }).sort((a,b)=>a.name.localeCompare(b.name));
        this.left.destroy_all_children();
        const groups=[['All','Alle Programme','view-grid-symbolic'],...categories.filter(([k])=>this.apps.some(a=>a.category===k))];
        if(this.apps.some(a=>a.rank>=0))groups.unshift(['Pinned','Favoriten','starred-symbolic']);
        this.buttons=new Map();
        for(const [key,title,icon_name] of groups){
            const b=button(this.left,title,new St.Icon({icon_name,icon_size:17}),()=>{
                this.category=key;
                this.entry.set_text('');
                this.render();
            });
            b.connect('notify::hover',()=>{
                if(!b.hover){
                    if(this.hoverButton===b)this.cancelHover();
                    return;
                }
                this.cancelHover();
                if(this.context?.menu.isOpen || !this.popup.isOpen || this.category===key || this.entry.get_text())return;
                this.hoverButton=b;
                this.hoverTimer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,140,()=>{
                    this.hoverTimer=0;
                    this.hoverButton=null;
                    if(this.popup.isOpen && b.hover && !this.entry.get_text()){
                        this.category=key;
                        this.render();
                    }
                    return GLib.SOURCE_REMOVE;
                });
            });
            this.buttons.set(key,b);
        }
        this.category=groups[0][0];
        this.entry.set_text('');
        this.render();
        this.popup.open();
        this.alignToDock();
    }

    alignToDock() {
        const bar=this.popup.sourceActor;
        if(bar===this.tile || !bar.width)return;
        const pointer=this.popup.actor;
        const theme=pointer.get_theme_node();
        // GNOME 48 leaves space for the arrow and rounded corners even at alignment 0.
        const inset=2*theme.get_length('-arrow-border-radius')+
            (theme.get_length('-arrow-border-width')+theme.get_length('-arrow-base'))/2;
        const content=bar.get_theme_node().get_content_box(bar.get_allocation_box());
        pointer.setSourceAlignment((inset-content.x1)/Math.max(1,content.get_width()));
    }

    clearContext() {
        if(!this.context)return;
        const {menu,manager}=this.context;
        this.context=null;
        menu.close(false);
        manager.removeMenu(menu);
        menu.destroy();
    }

    async addToDesktop(app) {
        const name=app.get_name();
        const filename=app.get_app_info()?.get_filename();
        const folder=GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP);
        if(!folder || folder===GLib.get_home_dir() || !filename){
            Main.notifyError(name,'Kein Schreibtischordner oder Programmstarter verfügbar.');
            return;
        }
        try {
            const source=Gio.File.new_for_path(filename);
            const target=Gio.File.new_for_path(folder).get_child(source.get_basename());
            if(!target.get_basename().endsWith('.desktop'))return;
            await new Promise((resolve,reject)=>{
                source.copy_async(target,Gio.FileCopyFlags.NONE,GLib.PRIORITY_DEFAULT,null,null,
                    (file,res)=>{
                        try {resolve(file.copy_finish(res));} catch(e){reject(e);}
                    });
            });
            target.set_attribute_uint32('unix::mode',0o700,Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS,null);
            try {
                target.set_attribute_string('metadata::trusted','true',Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS,null);
            } catch {
                Main.notify(name,'Starter erstellt. Bei Bedarf auf dem Desktop den Start erlauben.');
                return;
            }
            Main.notify(name,'Zum Desktop hinzugefügt.');
        } catch(e) {
            Main.notifyError(name,e.matches?.(Gio.IOErrorEnum,Gio.IOErrorEnum.EXISTS)
                ? 'Auf dem Desktop ist bereits eine gleichnamige Datei vorhanden.' : e.message);
        }
    }

    uninstall(app) {
        const name=app.get_name();
        const file=app.get_app_info()?.get_filename();
        const failed=()=>Main.notifyError(name,'Keine passende Installation in GNOME Software gefunden.');
        if(!file || !GLib.file_test('/usr/bin/gnome-software',GLib.FileTest.IS_EXECUTABLE)){
            failed();
            return;
        }
        try {
            const proc=Gio.Subprocess.new(['/usr/bin/python3','-I',
                this.dock.dir.get_child('uninstall.py').get_path(),file,app.get_id()],Gio.SubprocessFlags.NONE);
            proc.wait_check_async(null,(p,res)=>{
                try {p.wait_check_finish(res);} catch {failed();}
            });
        } catch {failed();}
    }

    showContext(row,id) {
        this.cancelHover();
        this.clearContext();
        const app=Shell.AppSystem.get_default().lookup_app(id);
        if(!app)return;
        const menu=new AppMenu(row,St.Side.LEFT,{favoritesSection:true,showSingleWindows:true});
        menu.setApp(app);
        // Keep GNOME's favorites action, permissions and undo notification.
        const pin=menu._toggleFavoriteItem;
        const updatePin=()=>{
            pin.label.text=global.settings.get_strv('favorite-apps').includes(id)
                ? 'Vom Dock entfernen' : 'Zum Dock hinzufügen';
        };
        updatePin();
        global.settings.connectObject('changed::favorite-apps',updatePin,menu.actor);
        menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        const desktop=menu.addAction('Zum Desktop hinzufügen',()=>this.addToDesktop(app));
        const uninstall=menu.addAction('App deinstallieren …',()=>this.uninstall(app));
        Main.uiGroup.add_child(menu.actor);
        const manager=new PopupMenu.PopupMenuManager(row);
        manager.addMenu(menu);
        this.context={menu,manager,desktop,uninstall};
        // Sections emit activation on themselves, not on their parent.
        for(const section of [menu,menu._actionSection,menu._windowSection])
            section?.connect('activate',()=>{
                GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE,()=>{
                    if(this.context?.menu===menu)this.popup.close();
                    return GLib.SOURCE_REMOVE;
                });
            });
        menu.open();
    }

    render() {
        this.clearContext();
        this.cancelHover();
        if(!this.apps)return;
        const q=normalize(this.entry.get_text().trim());
        for(const [key,b] of this.buttons)b.set_checked(!q && this.category===key);
        const matches=this.apps.filter(a=>q?q.split(/\s+/).every(t=>a.terms.includes(t)):
            this.category==='Pinned'?a.rank>=0:this.category==='All'||a.category===this.category);
        if(!q && this.category==='Pinned')matches.sort((a,b)=>a.rank-b.rank);
        this.right.destroy_all_children();
        this.right.get_parent().vadjustment.value=0;
        this.first=null;
        const native=this.dock._settings.get_string('icon-mode')==='native';
        for(const a of matches){
            let gicon=a.info.get_icon();
            if(native){
                for(const name of candidates(a.id)){
                    if(!name||name.includes('/'))continue;
                    const file=this.dock.dir.get_child('icons').get_child(name+'.svg');
                    if(file.query_exists(null)){gicon=new Gio.FileIcon({file});break;}
                }
            }
            const icon=gicon?new St.Icon({gicon,icon_size:26}):new St.Icon({icon_name:'application-x-executable',icon_size:26});
            const b=button(this.right,a.name,icon,()=>{
                this.popup.close();
                Main.overview.hide();
                try {Shell.AppSystem.get_default().lookup_app(a.id)?.activate();}
                catch(e){Main.notifyError(a.name,e.message);}
            });
            b.connect('button-release-event',(_,event)=>{
                if(event.get_button()!==3)return Clutter.EVENT_PROPAGATE;
                this.showContext(b,a.id);
                return Clutter.EVENT_STOP;
            });
            b.connect('key-press-event',(_,event)=>{
                const key=event.get_key_symbol();
                if(key!==Clutter.KEY_Menu && !(key===Clutter.KEY_F10 &&
                    (event.get_state() & Clutter.ModifierType.SHIFT_MASK)))return Clutter.EVENT_PROPAGATE;
                this.showContext(b,a.id);
                return Clutter.EVENT_STOP;
            });
            this.first??=b;
        }
        if(!this.first)this.right.add_child(new St.Label({text:'Kein passendes Programm gefunden'}));
    }

    destroy() {
        this.clearContext();
        this.cancelHover();
        this.manager.removeMenu(this.popup);
        this.popup.destroy();
    }
}
