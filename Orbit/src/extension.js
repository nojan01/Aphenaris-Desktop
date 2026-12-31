import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';
import {calculate} from './calculate.js';
import * as SystemActions from 'resource:///org/gnome/shell/misc/systemActions.js';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import St from 'gi://St';
import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as ShellEntry from 'resource:///org/gnome/shell/ui/shellEntry.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

function normalize(s) {
    return s.toLowerCase().normalize('NFD').replace(/\p{M}/gu,'');
}

export default class Orbit extends Extension {
    enable() {
        this._signals = [];
        this._windows = new Map();
        this._entry = new St.Entry({hint_text:'Suchen …',can_focus:true,
            track_hover:true, reactive:true,style_class:'vel-orbit',accessible_name:'Orbit Suche'});
        this._entry.set_primary_icon(new St.Icon({icon_name:'edit-find-symbolic',icon_size:17}));
        this._text = this._entry.clutter_text;
        this._text.accessible_name=this._entry.accessible_name;
        this._list = new St.BoxLayout({vertical:true,visible:false,style_class:'vel-results'});
        for (const actor of [this._list,this._entry])
            Main.layoutManager.addChrome(actor,{affectsStruts:false,trackFullscreen:actor===this._entry});
        this._contrast=new Gio.Settings({schema_id:'org.gnome.desktop.a11y.interface'});
        this._on(this._contrast,'changed::high-contrast',()=>this._fade());
        this._entry.opacity = 136;
        this._fade();
        Main.ctrlAltTabManager.addGroup(this._entry,'Orbit','edit-find-symbolic',{
            focusCallback:()=>this._text.grab_key_focus(),
        });
        this._entry.connect('notify::hover',()=>this._fade());
        this._entry.connect('button-press-event',()=>{
            this._text.grab_key_focus();
            return Clutter.EVENT_PROPAGATE;
        });
        ShellEntry.addContextMenu(this._entry);
        this._list.connect('notify::allocation',list=>{
            // Anchor the bottom edge using the actual height, including CSS padding.
            list.translation_y=-list.height;
        });
        this._text.connect('text-changed',()=>this._search());
        this._text.connect('key-press-event',(_t,event)=>{
            const key=event.get_key_symbol();
            if (key===Clutter.KEY_Escape) this._close();
            else if (key===Clutter.KEY_Return || key===Clutter.KEY_KP_Enter) this._open();
            else if (this._rows?.length && (key===Clutter.KEY_Up || key===Clutter.KEY_Down))
                this._select(this._index+(key===Clutter.KEY_Up?1:-1));
            else return Clutter.EVENT_PROPAGATE;
            return Clutter.EVENT_STOP;
        });
        const focusId=global.stage.connect('notify::key-focus',()=>{
            if (!this._entry.menu?.isOpen && !this._entry.has_key_focus() && !this._text.has_key_focus()) this._clear();
            this._fade();
        });
        // Shell may destroy the chrome before disabling extensions.
        let listening=true;
        this._stopFocus=()=>{
            if(listening)global.stage.disconnect(focusId);
            listening=false;
        };
        this._list.connect('destroy',this._stopFocus);
        this._entry.connect('destroy',this._stopFocus);
        this._on(global.stage,'captured-event',(_s,e)=>{
            if (e.type()===Clutter.EventType.BUTTON_PRESS){
                const target=global.stage.get_event_actor(e);
                // Open before ClutterText processes the same press and reclaims focus.
                if (e.get_button()===3 && target && this._entry.contains(target)) {
                    this._text.grab_key_focus();
                    const [x]=e.get_coords();
                    this._entry.menu.setSourceAlignment((x-this._x)/this._width);
                    this._entry.menu.open();
                    return Clutter.EVENT_STOP;
                }
                if (!this._text.has_key_focus()) return Clutter.EVENT_PROPAGATE;
                if (!target || (!this._entry.contains(target) && !this._list.contains(target) && !this._entry.menu?.actor.contains(target)))
                    this._close();
            }
            return Clutter.EVENT_PROPAGATE;
        });
        this._local=[];
        this._privacy=new Gio.Settings({schema_id:'org.gnome.desktop.privacy'});
        this._on(this._text,'key-focus-in',()=>this._loadIndex());
        this._on(Main.sessionMode,'updated',()=>{
            if(Main.sessionMode.isLocked){this._local=[];this._reader=null;this._close();}
        });
        this._settings=Gio.AppInfo.get_all().filter(a=>/^gnome-.*-panel[.]desktop$/.test(a.get_id()));
        const apps=Shell.AppSystem.get_default();
        const reload=()=>{this._apps=apps.get_installed().filter(a=>a.should_show()).map(a=>({
            name:a.get_display_name(),id:a.get_id(),info:a,
            title:normalize(a.get_display_name()),keywords:normalize([a.get_id(),a.get_generic_name(),...(a.get_keywords()??[])].join(' '))
        }));};
        reload();
        this._on(apps,'installed-changed',reload);
        this._on(Main.layoutManager,'monitors-changed',()=>this._position());
        this._on(Main.overview,'showing',()=>this._hide());
        this._on(Main.overview,'hidden',()=>this._sync());
        this._on(global.workspace_manager,'active-workspace-changed',()=>this._sync());
        this._on(global.display,'restacked',()=>this._sync());
        this._on(global.window_group,'child-added',()=>this._sync());
        this._position();
    }
    _on(o,s,cb){this._signals.push([o,o.connect(s,cb)]);}
    _position(){
        const m=Main.layoutManager.primaryMonitor;
        if(!m)return;
        this._width=Math.min(410,m.width-48);
        this._x=m.x+Math.round((m.width-this._width)/2);
        this._y=m.y+m.height-162;
        this._entry.set_size(this._width,44);
        this._entry.set_position(this._x,this._y);
        this._list.width=this._width;
        this._close();
        this._sync();
    }
    _sync(){
        if(this._pending)return;
        this._pending=GLib.idle_add(GLib.PRIORITY_DEFAULT_IDLE,()=>{
            this._pending=0;
            let blocked=Main.overview.visible || Main.sessionMode.isLocked;
            for(const a of global.get_window_actors()){
                const w=a.meta_window;
                if(!w || w.get_window_type()===Meta.WindowType.DESKTOP ||
                    w.get_gtk_application_id()==='com.rastersoft.ding' ||
                    w.get_wm_class()==='com.rastersoft.ding' ||
                    /^(Desktop Icons \d+|@!-?\d+,-?\d+;BDHF)$/.test(w.get_title()??'')) continue;
                if(!this._windows.has(a)){
                    const ids=['notify::allocation','notify::visible'].map(s=>a.connect(s,()=>this._sync()));
                    ids.push(a.connect('destroy',()=>{this._windows.delete(a);this._sync();}));
                    this._windows.set(a,ids);
                }
                if(!a.visible || w.minimized || !w.showing_on_its_workspace()) continue;
                const f=w.get_frame_rect();
                if(f.x<this._x+this._width && f.x+f.width>this._x &&
                    f.y<this._y+44 && f.y+f.height>this._y) blocked=true;
            }
            if(blocked)this._hide();else this._entry.show();
            return GLib.SOURCE_REMOVE;
        });
    }
    _hide(){this._entry.menu?.close();this._close();this._entry.hide();}
    _fade(){
        const contrast=this._contrast.get_boolean('high-contrast');
        this._entry.set_style_class_name(contrast?'vel-orbit vel-contrast':'vel-orbit');
        const active=contrast || this._text.has_key_focus() || this._entry.has_key_focus();
        this._entry.ease({opacity:active?255:this._entry.hover?222:136,duration:160});
    }
    _clear(){if(this._entry.get_text())this._entry.set_text('');this._text.accessible_name=this._entry.accessible_name;this._list.hide();this._rows=[];this._list.destroy_all_children();}
    _close(){
        this._clear();
        if(this._text.has_key_focus() || this._entry.has_key_focus())global.stage.set_key_focus(null);
    }
    _loadIndex(){
        if(this._reader || !this._privacy)return;
        const proc=this._reader=Gio.Subprocess.new(['/usr/bin/python3',this.dir.get_child('orbit_index.py').get_path()],Gio.SubprocessFlags.STDOUT_PIPE);
        proc.communicate_utf8_async(null,null,(p,res)=>{
            if(this._reader!==p)return;
            this._reader=null;
            try{
                const [,out]=p.communicate_utf8_finish(res);
                this._local=JSON.parse(out);
                if(this._text.has_key_focus() && this._entry.get_text() && this._index===0)this._search();
            }catch(_){this._local=[];}
        });
    }
    _confirmAction(name,key){
        const confirm=this._confirm=new ModalDialog.ModalDialog();
        confirm.contentLayout.add_child(new St.Label({text:'Systemaktion ausführen?'+'  '+name}));
        confirm.setButtons([
            {label:'Abbrechen',key:Clutter.KEY_Escape,action:()=>confirm.close()},
            {label:name,action:()=>{
                confirm.close();
                const actions=SystemActions.getDefault();
                if(actions['can'+key])actions['activate'+key]();
            }},
        ]);
        confirm.connect('destroy',()=>{this._confirm=null;});
        if(!confirm.open())confirm.destroy();
    }
    _extras(mode,query){
        const q=normalize(query);
        const icon=name=>new Gio.ThemedIcon({name});
        const limit=mode?7:2;
        const matches=name=>normalize(name).includes(q);
        const row=(name,symbol,action)=>{
            if(this._rows.length<limit)this._row(name,icon(symbol),action);
        };
        if(!mode || mode==='='){
            const answer=calculate(query);
            if(answer!==null && (mode || answer!==query))
                row('= '+answer,'accessories-calculator-symbolic',()=>St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD,answer));
        }
        if(mode==='!'){
            const actions=SystemActions.getDefault();
            for(const [name,key] of [['Bildschirm sperren','LockScreen'],['Bereitschaft','Suspend'],['Abmelden …','Logout'],['Neu starten …','Restart'],['Ausschalten …','PowerOff']]){
                if(matches(name) && actions['can'+key])row(name,'system-shutdown-symbolic',()=>this._confirmAction(name,key));
            }
        }
        if(!mode || mode==='?'){
            if(this.tools)for(const [name,fn] of Object.entries(this.tools))
                if(matches(name))row(name,'preferences-system-symbolic',fn);
            for(const info of this._settings){
                const name=info.get_display_name();
                if(matches(name) || matches(info.get_id()))
                    row(name,'preferences-system-symbolic',()=>info.launch([],global.create_app_launch_context(0,-1)));
            }
        }
        if(mode===':'){
            const history=this.clipboard?.();
            if(history?.recording())for(const item of history.items){
                if(matches(item.label))row(item.label.slice(0,120),item.icon,()=>{
                    if(history.recording() && history.items.includes(item))history.restore(item);
                });
            }
        }
        if(!mode || mode==='@' || mode==='~'){
            for(const [kind,label,uri] of this._local){
                if((mode && kind!==mode) || !matches(label))continue;
                if(kind==='~' && !this._privacy.get_boolean('remember-recent-files'))continue;
                row(label,kind==='@'?'starred-symbolic':'document-open-recent-symbolic',()=>{
                    Gio.AppInfo.launch_default_for_uri_async(uri,global.create_app_launch_context(0,-1),null,(_s,res)=>{
                        try{Gio.AppInfo.launch_default_for_uri_finish(res);}catch(e){Main.notifyError('Orbit',e.message);}
                    });
                });
            }
        }
    }
    _search(){
        this._list.destroy_all_children();
        this._rows=[];
        this._text.accessible_name=this._entry.accessible_name;
        const input=this._entry.get_text().trim();
        const mode=['*','+','#','=','!','?',':','@','~'].includes(input[0]) ? input[0] : '';
        const query=input.slice(mode.length).trimStart();
        if(!query && !['!','?',':','@','~'].includes(mode)){this._list.hide();return;}
        this._extras(mode,query);
        if(!mode || mode==='+'){
            const q=normalize(query);
            const score=a=>a.title===q?0:a.title.startsWith(q)?1:a.title.includes(q)?2:a.keywords.includes(q)?3:4;
            const hits=this._apps.filter(a=>score(a)<4).sort((a,b)=>score(a)-score(b)||a.name.localeCompare(b.name)).slice(0,mode?5:5-this._rows.length);
            for(const a of hits)this._row(a.name,a.info.get_icon(),()=>{
                const app=Shell.AppSystem.get_default().lookup_app(a.id);
                if(app)app.activate();else a.info.launch([],null);
            });
        }
        if(!mode || mode==='#'){
            const scope=this.control?.get_string('file-scope') ?? 'home';
            const title=scope==='filesystem'?'Im gesamten Dateisystem suchen':'Im Home-Ordner suchen';
            this._row(title,new Gio.ThemedIcon({name:'folder-symbolic'}),()=>{
                Gio.Subprocess.new(['/usr/bin/python3',this.dir.get_child('search.py').get_path(),
                    scope,query],Gio.SubprocessFlags.NONE);
            });
        }
        if(!mode || mode==='*'){
            this._row('Im Web suchen',new Gio.ThemedIcon({name:'web-browser-symbolic'}),()=>{
                const uri='https://duckduckgo.com/?q='+encodeURIComponent(query);
                Gio.AppInfo.launch_default_for_uri_async(uri,global.create_app_launch_context(0,-1),null,(_source,result)=>{
                    try{Gio.AppInfo.launch_default_for_uri_finish(result);}
                    catch(e){Main.notifyError("Orbit",e.message);}
                });
            });
        }
        if(!this._rows.length){
            this._text.accessible_name=this._entry.accessible_name+' · '+'Keine Treffer';
            this._list.add_child(new St.Label({text:'Keine Treffer',style_class:'vel-hit'}));
        }else{
            this._select(0);
        }
        this._list.set_position(this._x,this._y-10);
        this._list.show();
    }
    _row(name,icon,action){
        const btn=new St.Button({accessible_name:name,style_class:'vel-hit',reactive:true,track_hover:true,x_expand:true});
        const line=new St.BoxLayout({style:'spacing: 12px;'});
        line.add_child(new St.Icon({gicon:icon,icon_size:22}));
        line.add_child(new St.Label({text:name,y_align:Clutter.ActorAlign.CENTER,x_expand:true}));
        btn.set_child(line);
        const i=this._rows.length;
        btn.connect('clicked',()=>this._open(i));
        this._rows.push({btn,action});
        this._list.insert_child_at_index(btn,0);
    }
    _select(i){
        const n=this._rows.length;
        this._index=(i+n)%n;
        this._text.accessible_name=this._entry.accessible_name+' · '+(this._index+1)+' / '+n+' · '+this._rows[this._index].btn.accessible_name;
        this._rows.forEach(({btn},k)=>btn.set_style_class_name(k===this._index?'vel-hit vel-selected':'vel-hit'));
    }
    _open(i=this._index){
        const item=this._rows?.[i];
        if(!item)return;
        this._close();
        try{item.action();}catch(e){Main.notifyError('Orbit',e.message);}
    }
    disable(){
        this._stopFocus();
        Main.ctrlAltTabManager.removeGroup(this._entry);
        this._confirm?.destroy();
        this._reader=null;this._local=[];
        for(const [o,id] of this._signals)o.disconnect(id);
        for(const [actor,ids] of this._windows)for(const id of ids)actor.disconnect(id);
        if(this._pending)GLib.Source.remove(this._pending);
        this._pending=0;
        for(const a of [this._list,this._entry]){Main.layoutManager.removeChrome(a);a.destroy();}
        this._windows=this._signals=this._apps=this._rows=this._list=this._entry=this._text=null;
    }
}
