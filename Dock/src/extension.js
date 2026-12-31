import {Classic} from './classic.js';
import Clutter from 'gi://Clutter';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {Arrange,gap} from './arrange.js';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {candidates} from './icons.js';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';

function iconIn(actor) {
    if (actor instanceof St.Icon)
        return actor;
    for (const child of actor.get_children()) {
        const icon = iconIn(child);
        if (icon)
            return icon;
    }
    return null;
}

export default class AuroraDock extends Extension {
    _schedule() {
        if (this._pending || this._stopping) return;
        this._pending = GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE,()=>{
            this._pending = 0;
            this._sync();
            return GLib.SOURCE_REMOVE;
        });
    }

    _settle() {
        if (this._stopping) return;
        this._schedule();
        if (this._settling) GLib.Source.remove(this._settling);
        this._settling=GLib.timeout_add(GLib.PRIORITY_DEFAULT,450,()=>{
            this._settling=0;
            this._reset();
            this._schedule();
            return GLib.SOURCE_REMOVE;
        });
    }

    _watch(actor) {
        if (this._actors.has(actor)) return;
        const state = {signals:[]};
        this._actors.set(actor,state);
        const on = (name,fn)=>state.signals.push(actor.connect(name,fn));
        on('destroy',()=>{
            state.classic?.destroy();
            if (state.trashSignal) state.info.disconnect(state.trashSignal);
            if (this._arrange.drag?.group.items.some(i=>i.tile===actor || i.box===actor))
                this._arrange.cancel();
            state.line?.destroy();
            this._actors.delete(actor);
        });
        if (actor.has_style_class_name?.('overview-tile') || actor.has_style_class_name?.('show-apps')) {
            on('motion-event',()=>{
                if (this._tile !== actor && !this._arrange.drag) this._highlight(actor);
                return Clutter.EVENT_PROPAGATE;
            });
            on('leave-event',()=>{
                if (this._tile===actor) this._leave();
                return Clutter.EVENT_PROPAGATE;
            });
            on('notify::hover',()=>{
                this.preview?.hover(actor);
                if (actor.hover) this._highlight(actor);
                else if (this._tile === actor) this._leave();
            });
        }
        if (actor.name==='dashtodockBoxContainer' || actor.get_parent()?.name==='dashtodockBoxContainer') {
            on('child-added',()=>this._settle());
            on('child-removed',()=>this._settle());
        } else if (!(actor instanceof St.Icon)) {
            on('child-added',()=>this._schedule());
            on('child-removed',()=>this._schedule());
        }
    }

    _style(actor, value) {
        const state = this._actors.get(actor);
        if (!('originalStyle' in state)) state.originalStyle = actor.style;
        const style = value ? (state.originalStyle ? state.originalStyle.replace(/;+$/,'')+';' : '')+value : state.originalStyle;
        if (actor.style !== style) actor.style = style;
    }

    _replace(icon,id,fallback) {
        const state = this._actors.get(icon);
        if (!this._cache.has(id)) {
            let replacement = null;
            for (const name of candidates(id)) {
                if (!name || name.includes('/')) continue;
                const file = this.dir.get_child('icons').get_child(name+'.svg');
                if (file.query_exists(null)) {
                    replacement = new Gio.FileIcon({file});
                    break;
                }
            }
            this._cache.set(id,replacement);
        }
        const mode=this._settings.get_user_value('icon-mode')?.unpack() ??
            (this._settings.get_boolean('native-icons')?'native':'original');
        const special=['vel-menu','vel-grid','vel-trash','vel-trash-full'].includes(id);
        const target = ((mode==='native' || (mode==='adaptive' && special)) && this._cache.get(id)) || fallback;
        if (target) {
            if (!('originalIcon' in state)) state.originalIcon = icon.gicon;
            if (!icon.gicon?.equal(target)) icon.gicon = target;
        } else if ('originalIcon' in state) {
            icon.gicon = state.originalIcon;
            delete state.originalIcon;
        }
    }

    _divider(box, dash, visible, items, slot) {
        const state = this._actors.get(box);
        if (!visible || !dash || !box.mapped || !box.width) {
            state.line?.destroy();
            state.line = null;
            return;
        }
        if (!state.line) {
            const bar = new St.Widget({width:3,x_align:Clutter.ActorAlign.CENTER,y_align:Clutter.ActorAlign.CENTER});
            const line = new St.Bin({
                name:'aphenaris-divider',reactive:true,track_hover:true,width:23,child:bar,
                x_expand:true,y_expand:true,x_align:Clutter.ActorAlign.START,y_align:Clutter.ActorAlign.START,
            });
            const paint=()=>{
                if (line.hover) this._reset();
                bar.style='border-radius:2px;background-color:'+(line.hover?'#86faff':'#b3e7ff')+';';
            };
            paint();
            line.connect('notify::hover',paint);
            line.connect('button-press-event',(_,event)=>{
                if (event.get_button()!==3) return Clutter.EVENT_PROPAGATE;
                this._reset();
                if (!line.menu) {
                    const menu=new PopupMenu.PopupMenu(line,0.5,St.Side.BOTTOM);
                    line.menu=menu;
                    Main.uiGroup.add_child(menu.actor);
                    menu.actor.hide();
                    line.manager=new PopupMenu.PopupMenuManager(line);
                    line.manager.addMenu(menu);
                    menu.addAction('Trennlinie entfernen',()=>{
                        const values=this._settings.get_value('dividers').deepUnpack();
                        this._settings.set_value('dividers',new GLib.Variant('ai',values.filter(n=>n!==line.slot)));
                    });
                }
                line.menu.open();
                return Clutter.EVENT_STOP;
            });
            line.connect('destroy',()=>{line.menu?.destroy();state.line=null;});
            state.line=line;
            line.connect('notify::allocation',()=>this._schedule());
            dash.add_child(line);
        }
        const [x,y]=gap(items,slot);
        const [dx,dy]=dash.get_transformed_position();
        const line=state.line;
        if (![x,y,dx,dy].every(Number.isFinite)) {
            line.hide();
            return;
        }
        line.show();
        line.slot=slot;
        line.height=box.height;
        line.child.height=Math.round(Math.min(box.height,box.width)*0.68);
        line.translation_x=Math.round(x-dx-11.5)-line.x;
        line.translation_y=Math.round(y-dy-box.height/2)-line.y;
        return line;
    }

    _layout(dock, items, container, lines, dash) {
        const grid = items.find(i=>i.id==='vel-grid');
        if (grid && container && grid.box.get_parent() !== container) {
            const parent = grid.box.get_parent();
            if (parent.name === 'dashtodockDashContainer') {
                const state = this._actors.get(grid.box);
                state.home = parent;
                state.index = parent.get_children().indexOf(grid.box);
                parent.remove_child(grid.box);
                container.add_child(grid.box);
                this._schedule();
                return;
            }
        }
        const order = this._settings.get_strv('dock-order');
        const rank = item => {
            const i = order.indexOf(item.id);
            return i<0 ? order.length : i;
        };
        const sorted = items.slice().sort((a,b)=>rank(a)-rank(b));
        // Dash inserts new children before allocating them. Never use their
        // temporary zero coordinates as slots for other applications.
        for (const {box} of sorted) {
            const state=this._actors.get(box);
            if ('offset' in state) continue;
            state.offset=box.translation_x;
            for (const signal of ['notify::allocation','notify::mapped','notify::visible','transitions-completed'])
                state.signals.push(box.connect(signal,()=>this._schedule()));
        }
        if (!sorted.length || !container || sorted.some(({box})=>
            !box.mapped || box.width<=0)) return;
        // Grid is a direct child, apps are inside the inner box.
        const origin=box=>box.get_allocation_box().x1 + (box.get_parent()===container ? 0 : box.get_parent().get_allocation_box().x1);
        const slots=items.map(({box})=>origin(box)+box.width/2).sort((a,b)=>a-b);
        if (slots.some((x,i)=>!Number.isFinite(x) || (i && x<=slots[i-1]))) return;
        // The invisible Dash separator still occupies space. Distribute the
        // available span evenly, leaving any spare pixels at the two ends.
        const count=slots.length-1;
        const pitch=count ? Math.floor((slots[count]-slots[0])/count) : 0;
        const start=(slots[0]+slots[count]-count*pitch)/2;
        sorted.forEach(({box},i)=>{
            const delta=Math.round(start+i*pitch-box.width/2)-origin(box);
            if (box.translation_x!==delta && this._tile===sorted[i].tile) this._reset();
            if (box.translation_x!==delta) box.translation_x=delta;
        });
        sorted.forEach((item,i)=>{
            item.handle=this._divider(item.box,dash,lines.includes(i+1),sorted,i+1);
        });
        if (sorted.length) this._arrange.groups.push({dock,items:sorted,lines});
    }

    _sync() {
        this._arrange.groups = [];
        const seen = new Set();
        const alpha = (100-this._settings.get_int('transparency'))/100;
        const lines = this._settings.get_value('dividers').deepUnpack();
        for (const dock of Main.uiGroup.get_children().filter(a=>a.name==='dashtodockContainer')) {
            if (!dock.has_style_class_name('bottom')) continue;
            const items = [];
            let container, dash;
            const walk = a=>{
                if (a.name==='aphenaris-divider') return;
                if (a.name==='dash') dash=a;
                seen.add(a);
                this._watch(a);
                if (a.name === 'dashtodockBoxContainer') container = a;
                if (a.has_style_class_name?.('dash-separator')) {
                    const state = this._actors.get(a);
                    state.opacity ??= a.opacity;
                    a.opacity = 0;
                }
                const background=a.has_style_class_name?.('dash-background');
                if (background || a.name==='bms-dash-backgroundgroup') {
                    const state=this._actors.get(a);
                    state.opacity ??= a.opacity;
                    a.opacity=Math.round(255*alpha);
                    if (background) {
                        this._style(a,Main.uiGroup.has_style_class_name('vel-day') ||
                            Main.uiGroup.has_style_class_name('vel-night') ? null : 'background-color: #13213a; background-gradient-direction: horizontal;'+
                            'background-gradient-start: #0c283a; background-gradient-end: #271a41;'+
                            'border-color: rgba(184,216,255,0.42);');
                    }
                }
                if (a.has_style_class_name?.('overview-tile') || a.has_style_class_name?.('show-apps')) {
                    let id = a.app?.get_id() ?? 'vel-grid';
                    let fallback=null;
                    // Shell may still be rebuilding its application cache after install.
                    if (id.startsWith('window:')) {
                        const state=this._actors.get(a);
                        const gtkId=a.app.get_windows()[0]?.get_gtk_application_id();
                        if (gtkId && Gio.Application.id_is_valid(gtkId)) {
                            const desktop=gtkId+'.desktop';
                            if (state.pendingId!==desktop || state.generation!==this._generation) {
                                state.pendingId=desktop;
                                state.generation=this._generation;
                                state.pendingInfo=Gio.DesktopAppInfo.new(desktop);
                            }
                            if (state.pendingInfo?.should_show()) {
                                id=desktop;
                                fallback=state.pendingInfo.get_icon();
                            }
                        }
                    }
                    if (id==='vel-grid' && a instanceof St.Button) {
                        const state=this._actors.get(a);
                        if (!('toggle' in state)) {
                            state.toggle=a.toggle_mode;
                            state.signals.push(a.connect('clicked',(_tile,button)=>{
                                if(button!==1 || !this._settings.get_boolean('classic-menu'))return;
                                this._reset();
                                state.classic??=new Classic(a,this);
                                state.classic.toggle();
                            }));
                        }
                        const classic=this._settings.get_boolean('classic-menu');
                        a.toggle_mode=classic?false:state.toggle;
                        if(!classic && state.classic){state.classic.destroy();state.classic=null;}
                    }
                    const box = a.get_parent();
                    if (box.visible && !box.animatingOut) items.push({tile:a,box,id});
                    const icon = a.icon?.icon ?? iconIn(a);
                    if (id && icon instanceof St.Icon) {
                        this._watch(icon);
                        const state = this._actors.get(icon);
                        let key = id==='vel-grid' && this._settings.get_boolean('classic-menu')?'vel-menu':id;
                        if (id.startsWith('location:trash:')) {
                            if (!state.trash) {
                                state.trash = true;
                                state.info = a.app.get_app_info();
                                if (typeof state.info?.empty === 'boolean')
                                    state.trashSignal = state.info.connect('notify::empty',()=>this._schedule());
                                state.signals.push(icon.connect('notify::gicon',()=>{
                                    if (state.replacing) return;
                                    state.originalIcon = icon.gicon;
                                    this._schedule();
                                }));
                            }
                            const name = (state.originalIcon ?? icon.gicon)?.to_string() ?? '';
                            key = (state.info?.empty === false || name.includes('full')) ? 'vel-trash-full' : 'vel-trash';
                        }
                        state.replacing = true;
                        this._replace(icon,key,fallback);
                        state.replacing = false;
                    }
                }
                for (const child of a.get_children()) walk(child);
            };
            walk(dock);
            this._layout(dock,items,container,lines,dash);
        }
        for (const a of this._actors.keys()) if (!seen.has(a)) this._release(a);
    }

    _release(a) {
        const state = this._actors.get(a);
        if (state.trashSignal) state.info.disconnect(state.trashSignal);
        for (const signal of state.signals) a.disconnect(signal);
        state.line?.destroy();
        if ('opacity' in state) a.opacity = state.opacity;
        if ('offset' in state) a.translation_x = state.offset;
        if (state.home && state.home.get_stage() && a.get_parent()?.name === 'dashtodockBoxContainer') {
            a.get_parent().remove_child(a);
            state.home.insert_child_at_index(a,state.index);
        }
        state.classic?.destroy();
        if('toggle' in state)a.toggle_mode=state.toggle;
        if ('originalStyle' in state) a.style = state.originalStyle;
        if ('originalIcon' in state) a.gicon = state.originalIcon;
        this._actors.delete(a);
    }

    enable() {
        this._stopping=false;
        this._uiDestroy=Main.uiGroup.connect("destroy",()=>{
            this._stopping=true;
            this._uiDestroy=0;
            if(this._pending)GLib.Source.remove(this._pending);
            if(this._settling)GLib.Source.remove(this._settling);
            this._pending=this._settling=0;
        });
        this._actors = new Map();
        this._cache = new Map();
        this._settings = this.getSettings();
        this._arrange = new Arrange(this._settings,()=>this._reset());
        this._zoom = this._settings.get_int('zoom');
        this._changed = this._settings.connect('changed',(_settings,key)=>{
            if (key==='zoom') {
                this._zoom = this._settings.get_int('zoom');
                if (this._tile) this._magnify();
            } else {
                this._schedule();
            }
        });
        this._generation=0;
        this._installed=Shell.AppSystem.get_default().connect('installed-changed',()=>{
            this._generation++;
            this._settle();
        });
        this._appChanged=Shell.AppSystem.get_default().connect('app-state-changed',()=>this._settle());
        this._added = Main.uiGroup.connect('child-added',(_g,a)=>{
            if (a.name === 'dashtodockContainer') this._schedule();
        });
        this._removed = Main.uiGroup.connect('child-removed',(_g,a)=>{
            if (this._actors.has(a)) this._schedule();
        });
        this._schedule();
    }

    _highlight(tile) {
        if (this._tile === tile || this._arrange.drag || this._stopping)
            return;
        this._reset();
        const source = tile.icon?.icon ?? iconIn(tile);
        if (!source?.gicon || !source.mapped || !source.width || !this._zoom)
            return;
        const [x,y] = source.get_transformed_position();
        const [width,height] = source.get_transformed_size();
        if (![x,y,width,height].every(Number.isFinite) || width<=0 || height<=0) return;
        // Keep the source in the scroll view for hit testing. Paint the enlarged
        // icon above its clipping ancestors and below menus and tooltips.
        const layer = new Clutter.Actor({x,y,width,height,reactive:false});
        layer.set_pivot_point(.5,.5);
        const size = Math.ceil(Math.max(width,height)*1.6);
        const image = new St.Icon({gicon:source.gicon,icon_size:size,width:size,height:size,reactive:false});
        image.set_scale(width/size,height/size);
        layer.add_child(image);
        let dock=tile;
        while (dock.get_parent() && dock.get_parent()!==Main.uiGroup)
            dock=dock.get_parent();
        if (dock.get_parent()!==Main.uiGroup) {
            layer.destroy();
            return;
        }
        Main.uiGroup.insert_child_above(layer,dock);
        this._tile=tile;
        this._icon=layer;
        this._source=source;
        this._oldOpacity=source.opacity;
        source.opacity=0;
        this._sourceSignals=[
            source.connect('destroy',()=>this._reset(true)),
            source.connect('notify::mapped',()=>{if (!source.mapped) this._reset();}),
            source.connect('notify::gicon',()=>{image.gicon=source.gicon;}),
        ];
        this._magnify();
    }

    _magnify() {
        const zoom=this._zoom/100;
        if (!zoom) {
            this._reset();
            return;
        }
        const group=this._arrange.groups.find(g=>g.items.some(i=>i.tile===this._tile));
        let shift=0;
        if (group) {
            const index=group.items.findIndex(i=>i.tile===this._tile);
            const left=group.items[index-1]?.handle;
            const right=group.items[index]?.handle;
            const mid=this._icon.x+this._icon.width/2;
            const radius=this._icon.width*(1+zoom)/2+4;
            if (left && right) {
                this._reset();
                return;
            }
            if (left) shift=Math.max(0,gap(group.items,index)[0]+radius-mid);
            if (right) shift=Math.min(0,gap(group.items,index+1)[0]-radius-mid);
        }
        if (!Number.isFinite(shift)) {
            this._reset();
            return;
        }
        this._icon.ease({translation_x:shift,scale_x:1+zoom,scale_y:1+zoom,translation_y:-16*zoom,
            duration:St.Settings.get().enable_animations ? 145 : 0});
    }

    _leave() {
        if (!this._icon) return;
        const layer=this._icon;
        this._tile=null;
        layer.ease({translation_x:0,scale_x:1,scale_y:1,translation_y:0,
            duration:St.Settings.get().enable_animations ? 115 : 0,
            onComplete:()=>{if (this._icon===layer) this._reset();}});
    }

    _reset(destroyed=false) {
        if (!this._icon) return;
        const layer=this._icon;
        this._icon=this._tile=null;
        for (const id of this._sourceSignals) this._source.disconnect(id);
        if (!destroyed) this._source.opacity=this._oldOpacity;
        this._source=null;
        layer.destroy();
    }

    disable() {
        this._stopping=true;
        this._reset();
        Shell.AppSystem.get_default().disconnect(this._installed);
        Shell.AppSystem.get_default().disconnect(this._appChanged);
        if (this._settling) GLib.Source.remove(this._settling);
        this._settling=0;
        this._arrange.destroy();
        if(this._uiDestroy){
            Main.uiGroup.disconnect(this._uiDestroy);
            Main.uiGroup.disconnect(this._added);
            Main.uiGroup.disconnect(this._removed);
            this._uiDestroy=0;
        }
        this._settings.disconnect(this._changed);
        if (this._pending) GLib.Source.remove(this._pending);
        this._pending = 0;
        for (const a of this._actors.keys()) this._release(a);
        this._settings = this._cache = null;
        this._reset();
    }
}
