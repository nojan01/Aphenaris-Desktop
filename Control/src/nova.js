import {read as readMetric} from './meters.js';
// © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import * as ModalDialog from 'resource:///org/gnome/shell/ui/modalDialog.js';
import {tr} from './velText.js';
import {cpuCounters,usage,memory} from './metrics.js';

export function nova(owner) {
    if(owner.novaDialog){owner.novaDialog.close();return;}
    if(Main.sessionMode.isLocked || Main.sessionMode.currentMode!=='user')return;
    const dialog=new ModalDialog.ModalDialog();
    owner.novaDialog=dialog;
    const box=new St.BoxLayout({vertical:true,style:'width: 30em; spacing: 10px; padding: 18px; border-radius: 18px; background-gradient-direction: vertical; background-gradient-start: #142942; background-gradient-end: #191534;'});
    dialog.contentLayout.add_child(box);
    const line=(text,style='')=>{
        const label=new St.Label({text,style:'color: #f0f6ff; '+style,x_expand:true});
        box.add_child(label);
        return label;
    };
    const heading='color: #70ebff; font-weight: bold; margin-top: 6px;';
    line('APHENARIS    /    NOVA',heading);
    const time=line('','font-size: 1.8em; font-weight:bold;');
    const date=line('');
    line(tr('Heute'),heading);
    const events=line('');
    line(tr('Wetter'),heading);
    const weather=line('');
    line(tr('Systemzustand'),heading);
    const system=line('');
    const updates=line('');
    const menu=Main.panel.statusArea.dateMenu;
    const cancel=new Gio.Cancellable();
    let last=null, busy=false;
    const read=async path=>(await readMetric(path,cancel))??'';
    async function sample(){
        if(busy)return;
        busy=true;
        const [stat,mem,available]=await Promise.all([read('/proc/stat'),read('/proc/meminfo'),
            read(GLib.build_filenamev([GLib.get_user_runtime_dir(),'aphenaris-updates']))]);
        if(cancel.is_cancelled())return;
        const current=cpuCounters(stat);
        const percent=usage(last,current);
        last=current;
        system.text='CPU   '+(percent??'–')+' %       RAM   '+(memory(mem)?.percent??'–')+' %';
        updates.text=tr('Verfügbare Updates')+'    '+(/^\d{1,3}$/.test(available.trim())?available.trim():'–');
        busy=false;
    }
    function tick(){
        const now=GLib.DateTime.new_now_local();
        const fmt=owner.ui.get_string('clock-format')==='12h'?'%I:%M %p':'%H:%M';
        time.text=now.format(fmt);
        date.text=now.format('%A, %d. %B %Y');
        const end=new Date();
        end.setHours(24,0,0,0);
        const agenda=menu?._eventSource?.getEvents(new Date(),end)??[];
        events.text=agenda.slice(0,3).map(e=>(e.date.getHours()===0 && e.date.getMinutes()===0 && e.end.getHours()===0 && e.end.getMinutes()===0?tr('Ganztägig'):
            GLib.DateTime.new_from_unix_local(Math.floor(e.date.getTime()/1000)).format(fmt))+
            '   '+String(e.summary).replace(/\s+/g,' ').slice(0,50)).join('\n')||tr('Keine weiteren Termine angezeigt');
        const info=menu?._weatherItem?._weatherClient?.info;
        weather.text=info?.is_valid()?info.get_location_name()+'   '+info.get_temp_summary()+'   '+info.get_sky():
            tr('Keine Wetterdaten · GNOME Wetter einrichten');
        sample().catch(console.error);
        return true;
    }
    dialog.setButtons([{label:'Updates',action:()=>{
            dialog.close();
            const app=Gio.DesktopAppInfo.new('local.aphenaris.Updates.desktop');
            if(app)app.launch([],global.create_app_launch_context(0,-1));
            else Main.notifyError('Nova',tr('Bitte den aktuellen Aphenaris-Installer installieren.'));
        }},{label:'Atlas',action:()=>{dialog.close();owner.openAtlas();}},
        {label:tr('Schließen'),key:Clutter.KEY_Escape,action:()=>dialog.close()}]);
    let timer=0;
    dialog.connect('destroy',()=>{
        if(timer)GLib.Source.remove(timer);
        cancel.cancel();
        owner.novaDialog=null;
    });
    if(!dialog.open()){dialog.destroy();return;}
    tick();
    timer=GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,2,tick);
}
