// SPDX-License-Identifier: GPL-2.0-or-later
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import St from 'gi://St';
import Clutter from 'gi://Clutter';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {tr} from './velText.js';

const checker='/usr/share/aphenaris-installer/Installer/update_core.py';

export class UpdateIndicator {
    constructor(settings) {
        this.settings=settings;
        this.file=Gio.File.new_for_path(GLib.build_filenamev([GLib.get_user_runtime_dir(),'aphenaris-updates']));
        this.button=new St.Button({style_class:'panel-button',can_focus:true,reactive:true,visible:false});
        const line=new St.BoxLayout({style:'spacing: 4px;',y_align:Clutter.ActorAlign.CENTER});
        line.add_child(new St.Icon({icon_name:'software-update-available-symbolic',icon_size:17,style:'color: #ffd35a;'}));
        this.count=new St.Label({style:'color: #ffd35a; font-weight: bold;',y_align:Clutter.ActorAlign.CENTER});
        line.add_child(this.count);
        this.button.set_child(line);
        this.button.connect('clicked',()=>{
            try {
                const launcher=Gio.DesktopAppInfo.new('local.aphenaris.Updates.desktop');
                if(!launcher) throw Error(tr('Bitte den aktuellen Aphenaris-Installer installieren.'));
                launcher.launch([],global.create_app_launch_context(0,-1));
            } catch(e) {Main.notifyError('Aphenaris',e.message);}
        });
        Main.panel._rightBox.insert_child_at_index(this.button,0);
        this.signal=settings.connect('changed::panel-updates',()=>this.configure());
        this.intervalSignal=settings.connect('changed::update-interval',()=>this.schedule());
        this.configure();
    }

    configure() {
        this.stop();
        if(!this.settings.get_boolean('panel-updates'))return;
        this.monitor=this.file.monitor_file(Gio.FileMonitorFlags.NONE,null);
        this.monitor.connect('changed',()=>this.read());
        this.read();
        this.startup=GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,25,()=>{
            this.startup=0;
            this.check();
            return GLib.SOURCE_REMOVE;
        });
        this.schedule();
    }

    schedule() {
        if(!this.monitor)return;
        if(this.timer)GLib.Source.remove(this.timer);
        const seconds=this.settings.get_int('update-interval')*60;
        this.timer=GLib.timeout_add_seconds(GLib.PRIORITY_DEFAULT,seconds,()=>{
            this.check();
            return GLib.SOURCE_CONTINUE;
        });
    }

    read() {
        const serial=++this.serial;
        this.file.load_contents_async(null,(file,res)=>{
            if(serial!==this.serial)return;
            let number=0;
            try {
                const content=new TextDecoder().decode(file.load_contents_finish(res)[1]);
                if(/^\d{1,3}$/.test(content))number=Number(content);
            } catch (_) { /* no successful check in this session */ }
            this.count.text=String(number);
            this.button.accessible_name=tr('Verfügbare Updates')+' · '+number;
            this.button.visible=number>0;
        });
    }

    check() {
        if(this.worker || !Gio.NetworkMonitor.get_default().network_available ||
            !GLib.file_test(checker,GLib.FileTest.IS_REGULAR))return;
        try {
            const worker=Gio.Subprocess.new(['/usr/bin/python3','-I',checker,'--check'],
                Gio.SubprocessFlags.STDOUT_SILENCE|Gio.SubprocessFlags.STDERR_SILENCE);
            this.worker=worker;
            worker.wait_async(null,(p,res)=>{
                try {p.wait_finish(res);} catch (_) {}
                if(this.worker===worker)this.worker=null;
            });
        } catch(e) {console.warn(e.message);}
    }

    stop() {
        this.serial=(this.serial??0)+1;
        for(const key of ['startup','timer']){
            if(this[key]) GLib.Source.remove(this[key]);
            this[key]=0;
        }
        this.monitor?.cancel();
        this.monitor=null;
        if(this.worker){
            this.worker.force_exit();
            this.worker=null;
        }
        this.button.hide();
    }

    destroy() {
        this.settings.disconnect(this.signal);
        this.settings.disconnect(this.intervalSignal);
        this.stop();
        this.button.destroy();
    }
}
