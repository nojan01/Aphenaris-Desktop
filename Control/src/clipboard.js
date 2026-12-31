// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {tr} from './velText.js';

const CLIP = Meta.SelectionType.SELECTION_CLIPBOARD;
const FILES = 'x-special/gnome-copied-files';
const URI = 'text/uri-list';
const MiB = 1024 * 1024;
const PAGE = 6;

function describe(mime, bytes) {
    if (mime.startsWith('image/'))
        return {icon:'image-x-generic-symbolic', label:tr('Bild')+' · '+mime.slice(6).toUpperCase()+
            ' · '+Math.ceil(bytes.get_size()/1024)+' KiB'};
    const text = new TextDecoder('utf-8',{fatal:true}).decode(bytes.get_data());
    if (!text.trim() || text.includes('\0')) return null;
    if (mime === FILES || mime === URI) {
        const lines = text.split(/\r?\n/).filter(s=>s && !s.startsWith('#'));
        if (mime === FILES && lines.shift() !== 'copy') return null;
        if (!lines.length || lines.some(s=>!s.startsWith('file:///'))) return null;
        const names = lines.map(s=>Gio.File.new_for_uri(s).get_basename());
        return {icon:'folder-symbolic',label:tr('Dateien')+' ('+names.length+') · '+names.join(', ')};
    }
    return {icon:'text-x-generic-symbolic',label:text.replace(/\s+/g,' ').trim()};
}

export class ClipboardHistory {
    constructor(settings) {
        this.settings = settings;
        this.selection = global.display.get_selection();
        this.items = [];
        this.button = new PanelMenu.Button(0,tr('Zwischenablageverlauf'));
        this.icon = new St.Icon({style_class:'system-status-icon'});
        this.button.add_child(this.icon);
        Main.panel.addToStatusArea('aphenaris-clipboard',this.button,0,'right');
        this.button.connect('notify::hover',()=>this.updateHint());
        this.button.connect('notify::mapped',()=>this.hideHint());
        const menu = this.button.menu;
        const header = new PopupMenu.PopupBaseMenuItem({reactive:false,can_focus:false});
        this.search = new St.Entry({hint_text:tr('Verlauf durchsuchen …'),can_focus:true,
            x_expand:true,style:'width: 320px;'});
        header.add_child(this.search);
        menu.addMenuItem(header);
        this.rows = new PopupMenu.PopupMenuSection();
        menu.addMenuItem(this.rows);
        menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
        this.pause = new PopupMenu.PopupSwitchMenuItem(tr('Aufzeichnung pausieren'),false);
        this.pause.connect('toggled',(_,state)=>{
            if (state !== settings.get_boolean('clipboard-paused'))
                settings.set_boolean('clipboard-paused',state);
        });
        menu.addMenuItem(this.pause);
        menu.addAction(tr('Verlauf leeren'),()=>this.clear());
        this.search.clutter_text.connect('text-changed',()=>this.render());
        menu.connect('open-state-changed',(_,open)=>{
            this.hideHint();
            this.search.set_text('');
            if (open) {
                this.render();
                this.search.grab_key_focus();
            } else this.rows.removeAll();
        });
        this.mode = Main.sessionMode.connect('updated',()=>this.sync());
        this.enabled = settings.connect('changed::clipboard-history',()=>this.sync());
        this.paused = settings.connect('changed::clipboard-paused',()=>this.sync());
        this.sync();
    }

    hideHint() {
        if (this.hintTimer) GLib.Source.remove(this.hintTimer);
        this.hintTimer = 0;
        this.hint?.destroy();
        this.hint = null;
    }

    updateHint() {
        this.hideHint();
        const button = this.button;
        if (!button.hover || button.menu.isOpen) return;
        this.hintTimer = GLib.timeout_add(GLib.PRIORITY_DEFAULT,400,()=>{
            this.hintTimer = 0;
            const monitor = Main.layoutManager.findMonitorForActor(button);
            if (!monitor || !button.mapped || !button.hover || button.menu.isOpen)
                return GLib.SOURCE_REMOVE;
            const label = this.hint = new St.Label({
                text:tr('Zwischenablageverlauf'), style_class:'dash-label', reactive:false,
            });
            Main.uiGroup.add_child(label);
            const [x,y] = button.get_transformed_position();
            const [w,h] = button.get_transformed_size();
            const width = Math.min(label.get_preferred_width(-1)[1],monitor.width-16);
            const left = Math.max(monitor.x+8,Math.min(x+(w-width)/2,
                monitor.x+monitor.width-width-8));
            label.set_width(width);
            label.set_position(Math.round(left),Math.ceil(y+h+8));
            return GLib.SOURCE_REMOVE;
        });
    }

    recording() {
        return this.settings.get_boolean('clipboard-history') &&
            !this.settings.get_boolean('clipboard-paused') &&
            Main.sessionMode.currentMode === 'user' && !Main.sessionMode.isLocked;
    }

    sync() {
        this.stop();
        const active = this.settings.get_boolean('clipboard-history') &&
            Main.sessionMode.currentMode === 'user' && !Main.sessionMode.isLocked;
        this.button.visible = active;
        const paused = this.settings.get_boolean('clipboard-paused');
        this.pause.setToggleState(paused);
        this.icon.icon_name = paused ? 'media-playback-pause-symbolic' : 'edit-paste-symbolic';
        if (!active) {
            this.button.menu.close();
            this.clear();
        } else if (!paused && !this.signal) {
            this.signal = this.selection.connect('owner-changed',(_,type,owner)=>{
                if (type !== CLIP) return;
                this.cancel();
                if (owner && this.recording()) this.capture();
            });
        }
    }

    cancel() {
        const token = this.pending;
        this.pending = null;
        token?.cancel();
    }

    stop() {
        if (this.signal) this.selection.disconnect(this.signal);
        this.signal = 0;
        this.cancel();
    }

    capture() {
        const types = this.selection.get_mimetypes(CLIP);
        if (types.some(t=>/password|secret|sensitive|x-kde-passwordmanagerhint|keepass|bitwarden/i.test(t))) return;
        const mime = [FILES,URI,'image/png','image/jpeg','text/plain;charset=utf-8','UTF8_STRING','text/plain']
            .find(t=>types.includes(t));
        if (!mime) return;
        const limit = mime.startsWith('image/') ? 8*MiB : 256*1024;
        const output = Gio.MemoryOutputStream.new_resizable();
        const token = this.pending = new Gio.Cancellable();
        this.selection.transfer_async(CLIP,mime,limit+1,output,token,(selection,result)=>{
            try {
                selection.transfer_finish(result);
                output.close(null);
                if (token !== this.pending || !this.recording() || !output.get_data_size() || output.get_data_size()>limit) return;
                const bytes = output.steal_as_bytes();
                const info = describe(mime,bytes);
                if (!info) return;
                this.items = this.items.filter(i=>!i.bytes.equal(bytes));
                this.items.unshift({...info,mime,bytes,time:GLib.DateTime.new_now_local().format('%H:%M:%S')});
                let size = 0;
                this.items = this.items.slice(0,20).filter(i=>(size+=i.bytes.get_size())<=32*MiB);
                this.render();
            } catch {
                // A source can disappear or send invalid data. Never log clipboard contents.
            } finally {
                if (token === this.pending) this.pending = null;
            }
        });
    }

    restore(item) {
        if (item.icon === 'text-x-generic-symbolic')
            St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD,
                new TextDecoder().decode(item.bytes.get_data()));
        else
            this.selection.set_owner(CLIP,Meta.SelectionSourceMemory.new(item.mime,item.bytes));
    }

    render(page=0) {
        if (!this.button.menu.isOpen) return;
        this.rows.removeAll();
        const query = this.search.get_text().trim().toLowerCase();
        const matches = this.items.filter(i=>i.label.toLowerCase().includes(query) || i.time.includes(query));
        if (!matches.length) this.rows.addMenuItem(new PopupMenu.PopupMenuItem(tr('Keine Einträge'),{reactive:false}));
        const nav = (label,n)=>{
            const row = new PopupMenu.PopupBaseMenuItem({reactive:false,can_focus:false});
            const button = new St.Button({label:tr(label),can_focus:true,x_expand:true,style_class:'button'});
            button.connect('clicked',()=>this.render(n));
            row.add_child(button);
            this.rows.addMenuItem(row);
        };
        if (page) nav('Neuere Einträge',page-1);
        for (const item of matches.slice(page*PAGE,(page+1)*PAGE)) {
            const row = new PopupMenu.PopupBaseMenuItem();
            row.add_child(new St.Icon({icon_name:item.icon,icon_size:17}));
            row.add_child(new St.Label({text:item.label.slice(0,180),style:'width: 240px;',x_expand:true}));
            row.add_child(new St.Label({text:item.time,style:'color: #93afca;'}));
            const remove = new St.Button({child:new St.Icon({icon_name:'edit-delete-symbolic',icon_size:16}),
                accessible_name:tr('Eintrag entfernen'),can_focus:true});
            remove.connect('clicked',()=>{
                this.items = this.items.filter(i=>i!==item);
                this.render();
            });
            row.add_child(remove);
            row.connect('activate',()=>this.restore(item));
            this.rows.addMenuItem(row);
        }
        if (matches.length>(page+1)*PAGE) nav('Ältere Einträge',page+1);
    }

    clear() {
        this.cancel();
        this.items = [];
        this.render();
    }

    destroy() {
        this.hideHint();
        this.stop();
        this.settings.disconnect(this.enabled);
        this.settings.disconnect(this.paused);
        Main.sessionMode.disconnect(this.mode);
        this.items = [];
        this.button.destroy();
    }
}
