import GObject from 'gi://GObject';
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as PanelMenu from 'resource:///org/gnome/shell/ui/panelMenu.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {cpuCounters,usage,memory,interfaces,rates,speed} from './metrics.js';

const fields=[
    ['cpu','CPU','CPU-Auslastung'],
    ['ram','RAM','Arbeitsspeicher'],
    ['up','↑','Upload'],
    ['down','↓','Download'],
];

export function read(path,cancel) {
    return new Promise(resolve=>{
        Gio.File.new_for_path(path).load_contents_async(cancel,(file,result)=>{
            try { resolve(new TextDecoder().decode(file.load_contents_finish(result)[1])); }
            catch { resolve(null); }
        });
    });
}

const MeterButton = GObject.registerClass(class AphenarisMeterButton extends PanelMenu.Button {
    vfunc_event(event) {
        const type=event.type();
        if ((type===Clutter.EventType.BUTTON_PRESS && event.get_button()===1) ||
            type===Clutter.EventType.TOUCH_BEGIN ||
            (type===Clutter.EventType.KEY_PRESS && [Clutter.KEY_Return,Clutter.KEY_space].includes(event.get_key_symbol()))) {
            this.menu.close();
            this.launchAtlas();
            return Clutter.EVENT_STOP;
        }
        return super.vfunc_event(event);
    }
});

export class Meters {
    constructor(settings,launchAtlas) {
        this.launchAtlas=launchAtlas;
        this.icon=new Gio.ThemedIcon({name:'utilities-system-monitor-symbolic'});
        this.settings=settings;
        this.values=new Map();
    }

    configure() {
        this.stop();
        const enabled=fields.filter(([key])=>this.settings.get_boolean('panel-'+key));
        if(!enabled.length) return;
        this.button=new MeterButton(0.5,'Systemauslastung');
        this.button.launchAtlas=this.launchAtlas;
        const box=new St.BoxLayout({style:'spacing: 14px;'});
        this.button.add_child(box);
        this.compact=new St.Icon({gicon:this.icon,icon_size:17,visible:false});
        box.add_child(this.compact);
        for(const [key,prefix,title] of enabled) {
            const group=new St.BoxLayout({style:'spacing: 5px;'});
            const label=new St.Label({text:prefix,style_class:'vel-meter-key',y_align:Clutter.ActorAlign.CENTER});
            const data=new St.Label({text:'–',y_align:Clutter.ActorAlign.CENTER,
                style:key==='cpu'||key==='ram'?'min-width: 3.2em;':'min-width: 5.3em;'});
            group.add_child(label);
            group.add_child(data);
            box.add_child(group);
            const row=new PopupMenu.PopupMenuItem(title,{reactive:false});
            const detail=new St.Label({text:'–',x_expand:true,x_align:Clutter.ActorAlign.END,
                y_align:Clutter.ActorAlign.CENTER,style:'margin-left: 20px; font-weight: bold;'});
            row.add_child(detail);
            this.button.menu.addMenuItem(row);
            this.values.set(key,{group,data,detail});
        }
        Main.panel.addToStatusArea('aphenaris-meters',this.button,0,'right');
        const cancel=new Gio.Cancellable();
        this.cancel=cancel;
        this.sample(cancel);
        this.timer=GLib.timeout_add(GLib.PRIORITY_DEFAULT,this.settings.get_int('panel-interval')*1000,()=>{
            if(!this.busy && !Main.sessionMode.isLocked) this.sample(cancel);
            return GLib.SOURCE_CONTINUE;
        });
    }

    fit() {
        const panel=Main.panel;
        if(!panel.width) return;
        const spare=(panel.width-panel._centerBox.get_preferred_width(-1)[1])/2;
        const used=panel._rightBox.get_children().filter(a=>a.visible && a!==this.button.container)
            .reduce((n,a)=>n+a.get_preferred_width(-1)[1],0);
        if(!this.compact.visible) this.required=[...this.values.values()].reduce((n,v)=>n+v.group.get_preferred_width(-1)[1]+16,32);
        const small=used+this.required>spare;
        if(small===this.compact.visible) return;
        this.compact.visible=small;
        for(const v of this.values.values()) v.group.visible=!small;
    }

    set(key,value,detail=value) {
        const entry=this.values.get(key);
        if(!entry) return;
        entry.data.text=value;
        entry.detail.text=detail;
    }

    async sample(cancel) {
        this.busy=true;
        try {
            const [stat,mem,net]=await Promise.all([
                this.values.has('cpu')?read('/proc/stat',cancel):null,
                this.values.has('ram')?read('/proc/meminfo',cancel):null,
                this.values.has('up')||this.values.has('down')?read('/proc/net/dev',cancel):null,
            ]);
            if(cancel.is_cancelled()) return;
            const cpu=stat?cpuCounters(stat):null;
            const pct=usage(this.lastCpu,cpu);
            this.lastCpu=cpu;
            this.set('cpu',pct==null?'–':pct+' %');
            const ram=mem?memory(mem):null;
            this.set('ram',ram?ram.percent+' %':'–',ram?.detail??'–');
            const now=net?interfaces(net,GLib.get_monotonic_time()):null;
            const traffic=rates(this.lastNet,now);
            this.lastNet=now;
            this.set('up',speed(traffic?.up));
            this.set('down',speed(traffic?.down));
            this.fit();
        } finally {
            if(this.cancel===cancel) this.busy=false;
        }
    }

    stop() {
        this.cancel?.cancel();
        this.cancel=null;
        if(this.timer) GLib.Source.remove(this.timer);
        this.timer=0;
        this.button?.destroy();
        this.button=null;
        this.values.clear();
        this.lastCpu=this.lastNet=null;
    }
}
