import Adw from 'gi://Adw?version=1';
import Gtk from 'gi://Gtk?version=4.0';
import GLib from 'gi://GLib';
import ControlPrefs from './prefs.js';

const id='local.aphenaris.Control';
GLib.set_prgname(id);
GLib.set_application_name('Aphenaris Control');
const app=new Adw.Application({application_id:id});
app.connect('activate',()=>{
    if (app.active_window) {
        app.active_window.present();
        return;
    }
    const window=new Adw.PreferencesWindow({application:app,title:'Aphenaris Control',icon_name:id});
    new ControlPrefs().fillPreferencesWindow(window);
    // Standalone Control is a main window, not a modal preferences dialog.
    window.set_modal(false);
    window.present();
});
app.run(ARGV);
