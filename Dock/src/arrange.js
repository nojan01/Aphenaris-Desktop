import Clutter from 'gi://Clutter';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

function center({box}) {
    const [x,y] = box.get_transformed_position();
    return [x+box.width/2,y+box.height/2];
}

export function gap(items,n) {
    const [x,y] = center(items[n-1]);
    const next = items[n];
    if (!next) return [x+items[n-1].box.width/2,y];
    const [right,ry] = center(next);
    return [(x+right)/2,(y+ry)/2];
}

export class Arrange {
    constructor(settings, resetZoom) {
        this.resetZoom = resetZoom;
        this.settings = settings;
        this.groups = [];
        this.signal = global.stage.connect('captured-event', (stage,e)=>this.event(stage,e));
    }

    event(stage,e) {
        const type = e.type();
        if (!this.drag) {
            if (type !== Clutter.EventType.BUTTON_PRESS || e.get_button() !== 1)
                return Clutter.EVENT_PROPAGATE;
            const target = stage.get_event_actor(e);
            const group = this.groups.find(g=>target && g.dock.contains(target));
            if (!group) return Clutter.EVENT_PROPAGATE;
            const [x,y] = e.get_coords();
            const {items,lines} = group;
            const line = lines.find(n=>items[n-1]?.handle?.contains(target));
            const item = items.find(i=>i.box.contains(target));
            if (!line && !item) return Clutter.EVENT_PROPAGATE;
            this.resetZoom();
            this.drag = {x,y,group,line,item,grab:stage.grab(stage)};
            this.drag.timeout = GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,30,()=>{
                this.drag.timeout = 0;
                this.cancel();
                return GLib.SOURCE_REMOVE;
            });
            return Clutter.EVENT_STOP;
        }
        const d = this.drag;
        if (type === Clutter.EventType.KEY_PRESS && e.get_key_symbol() === Clutter.KEY_Escape) {
            this.cancel();
            return Clutter.EVENT_STOP;
        }
        const release = type === Clutter.EventType.BUTTON_RELEASE && e.get_button() === 1;
        if (!release && type !== Clutter.EventType.MOTION)
            return Clutter.EVENT_PROPAGATE;
        const [x,y] = e.get_coords();
        const {items,lines} = d.group;
        if (!d.marker && Math.hypot(x-d.x,y-d.y)>=7) {
            d.marker = new St.Widget({width:3,height:52,style:'background-color:#86faff;border-radius:2px;'});
            Main.uiGroup.add_child(d.marker);
            if (!d.line) {
                d.ghost = new Clutter.Clone({source:d.item.box,opacity:195});
                Main.uiGroup.add_child(d.ghost);
            }
        }
        if (!d.marker) {
            if (release) {
                this.cancel();
                if (!d.line) {
                    const {tile,id} = d.item;
                    if (id === 'vel-grid') {
                        if (tile.toggle_mode) tile.checked = !tile.checked;
                        tile.emit('clicked',1);
                    } else tile.activate(1);
                }
            }
            return Clutter.EVENT_STOP;
        }
        const [first,cy] = center(items[0]);
        const [last] = center(items.at(-1));
        const inside = x>=first-60 && x<=last+60 && Math.abs(y-cy)<68;
        const others = d.line ? items : items.filter(i=>i!==d.item);
        const index = others.filter(i=>center(i)[0]<x).length;
        const slot = d.line ? Math.max(1,index) : index;
        const pos = slot ? gap(others,slot)[0] : first-34;
        const allowed = inside && (!d.line || slot===d.line || !lines.includes(slot));
        d.marker.visible = allowed;
        d.marker.set_position(Math.round(pos-1),Math.round(cy-26));
        d.ghost?.set_position(Math.round(x-d.item.box.width/2),Math.round(y-48));
        if (release) {
            this.cancel();
            if (allowed && d.line) {
                const next = lines.map(n=>n===d.line ? slot : n);
                this.settings.set_value('dividers',new GLib.Variant('ai',next));
            } else if (allowed) {
                others.splice(slot,0,d.item);
                const order = others.map(i=>i.id);
                // Retain hidden action slots when rearranging visible tiles.
                const saved=this.settings.get_strv('dock-order');
                for(const [i,id] of saved.entries()) {
                    if(!order.includes(id) && ['local.aphenaris.AppManager.desktop','vel-grid','location:trash:///','aphenaris-lock.desktop',
                        'aphenaris-suspend.desktop','aphenaris-hibernate.desktop','abmelden.desktop',
                        'neustart.desktop','ausschalten.desktop'].includes(id)) order.splice(i,0,id);
                }
                this.settings.set_strv('dock-order',order);
            }
        }
        return Clutter.EVENT_STOP;
    }

    cancel() {
        const d = this.drag;
        if (!d) return;
        this.drag = null;
        if (d.timeout) GLib.Source.remove(d.timeout);
        d.grab.dismiss();
        d.marker?.destroy();
        d.ghost?.destroy();
    }

    destroy() {
        this.cancel();
        global.stage.disconnect(this.signal);
    }
}
