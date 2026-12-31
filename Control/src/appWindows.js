import Gio from 'gi://Gio';
import Meta from 'gi://Meta';
import Shell from 'gi://Shell';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

// Read-only. No window titles, command lines or process control on D-Bus.
export function exportWindows() {
    const xml='<node><interface name="local.aphenaris.Windows"><method name="List"><arg type="s" direction="out"/></method></interface></node>';
    const service=Gio.DBusExportedObject.wrapJSObject(xml,{
        List() {
            if(Main.sessionMode.isLocked) return '[]';
            const tracker=Shell.WindowTracker.get_default();
            const result=[];
            for(const actor of global.get_window_actors()) {
                const w=actor.meta_window;
                if(!w || w.skip_taskbar || ![Meta.WindowType.NORMAL,Meta.WindowType.DIALOG,Meta.WindowType.MODAL_DIALOG].includes(w.get_window_type())) continue;
                const app=tracker.get_window_app(w);
                const id=app?.get_id() ?? '';
                if(!id || id.includes('rastersoft.ding') || id==='local.aphenaris.AppManager.desktop') continue;
                const pid=w.get_pid();
                if(pid>1) result.push([pid,id,app.get_name(),w.is_alive===false]);
            }
            return JSON.stringify(result);
        },
    });
    service.export(Gio.DBus.session,'/local/aphenaris/Windows');
    return service;
}
