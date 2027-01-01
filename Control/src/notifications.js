// SPDX-License-Identifier: GPL-2.0-or-later
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {tr} from './velText.js';

const clean = value => String(value ?? '').replace(/\s+/gu,' ').trim().slice(0,512);
const PAGE = 4;

export class NotificationHistory {
    constructor(settings) {
        this.settings = settings;
        this.sources = new Map();
        this.items = [];
        this.page = 0;
        this.button = new PanelMenu.Button(0,tr('Benachrichtigungszentrale'));
        this.icon = new St.Icon({style_class:'system-status-icon',icon_name:'preferences-system-notifications-symbolic'});
        this.button.add_child(this.icon);
        const menu = this.button.menu;
        const header = new PopupMenu.PopupBaseMenuItem({reactive:false,can_focus:false});
        this.search = new St.Entry({hint_text:tr('Verlauf durchsuchen …'),can_focus:true,x_expand:true,style:'width: 350px;'});
        header.add_child(this.search);
        menu.addMenuItem(header);
        this.rows = new PopupMenu.PopupMenuSection();
        menu.addMenuItem(this.rows);
        this.prev = menu.addAction(tr('Neuere Meldungen'),()=>this.render(this.page-1));
        this.next = menu.addAction(tr('Ältere Meldungen'),()=>this.render(this.page+1));
        menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this.pause = new PopupMenu.PopupSwitchMenuItem(tr('Aufzeichnung pausieren'),false);
        menu.addMenuItem(this.pause);
        menu.addAction(tr('Verlauf leeren'),()=>this.clear());
        this.search.clutter_text.connect('text-changed',()=>this.render(0));
        menu.connect('open-state-changed',(_,open)=>{
            this.search.set_text('');
            if (open) {
                this.icon.style=null;
                this.render(0);
                this.search.grab_key_focus();
            } else this.rows.removeAll();
        });
        Main.panel.addToStatusArea('aphenaris-notifications',this.button,0,'right');
        this.enabled=settings.connect('changed::panel-notifications',()=>this.update());
        this.mode=Main.sessionMode.connect('updated',()=>this.update());
        this.added=Main.messageTray.connect('source-added',(_,source)=>this.watch(source));
        this.removed=Main.messageTray.connect('source-removed',(_,source)=>this.unwatch(source));
        for (const source of Main.messageTray.getSources()) this.watch(source);
        this.update();
    }

    watch(source) {
        if (this.sources.has(source)) return;
        this.sources.set(source,source.connect('notification-added',(_,n)=>this.record(source,n)));
    }

    unwatch(source) {
        const id=this.sources.get(source);
        if (id) source.disconnect(id);
        this.sources.delete(source);
    }

    update() {
        this.active=this.settings.get_boolean('panel-notifications') && !Main.sessionMode.isLocked && !Main.sessionMode.isGreeter;
        this.button.visible=this.active;
        if (!this.active) {
            this.button.menu.close();
            this.clear();
        }
    }

    record(source,n) {
        if (!this.active || this.pause.state || n.isTransient || Main.sessionMode.isLocked) return;
        const title=clean(n.title);
        const body=clean(n.body);
        if (!title && !body) return;
        const time=GLib.DateTime.new_now_local().format('%H:%M');
        this.items.unshift({app:clean(source.title),title,body,time});
        if (this.items.length>30) this.items.pop();
        if (this.button.menu.isOpen) this.render(this.page);
        else this.icon.style='color: #70ebff;';
    }

    render(page) {
        this.rows.removeAll();
        const q=this.search.get_text().trim().toLowerCase();
        const entries=this.items.filter(e=>[e.app,e.title,e.body].some(s=>s.toLowerCase().includes(q)));
        this.page=Math.max(0,Math.min(page,Math.ceil(entries.length/PAGE)-1));
        const start=this.page*PAGE;
        this.prev.visible=start>0;
        this.next.visible=start+PAGE<entries.length;
        if (!entries.length)
            this.rows.addMenuItem(new PopupMenu.PopupMenuItem(tr('Keine Meldungen'),{reactive:false}));
        for (const e of entries.slice(start,start+PAGE)) {
            const row=new PopupMenu.PopupBaseMenuItem({reactive:false,can_focus:false});
            const box=new St.BoxLayout({vertical:true,style:'width: 350px; spacing: 2px;'});
            for (const [text,style] of [[e.time+'  ·  '+e.app,'color: #80d5ee;'],[e.title,'font-weight: bold;'],[e.body,'']]) {
                if (text) box.add_child(new St.Label({text,style,x_expand:true}));
            }
            row.add_child(box);
            this.rows.addMenuItem(row);
        }
    }

    clear() {
        this.items=[];
        this.icon.style=null;
        this.search.set_text('');
        this.render(0);
    }

    destroy() {
        this.settings.disconnect(this.enabled);
        Main.sessionMode.disconnect(this.mode);
        Main.messageTray.disconnect(this.added);
        Main.messageTray.disconnect(this.removed);
        for (const source of this.sources.keys()) this.unwatch(source);
        this.items=[];
        this.button.destroy();
    }
}
