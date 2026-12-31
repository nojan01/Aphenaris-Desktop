import Adw from 'gi://Adw';
import Gtk from 'gi://Gtk';
import Gio from 'gi://Gio';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';
import {themes} from './layout.js';

export default class Preferences extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings=this.getSettings();
        const page=new Adw.PreferencesPage({title:'Hintergründe'});
        const group=new Adw.PreferencesGroup({title:'Alle Bildschirme',
            description:'Die Bildgröße wird für jeden Monitor automatisch gewählt. Bitte die bisherigen einzelnen Aphenaris-Hintergründe deaktivieren.'});
        const names=Object.keys(themes);
        const row=new Adw.ComboRow({title:'Motiv',model:Gtk.StringList.new(names.map(n=>n.replaceAll('-',' '))),
            selected:names.indexOf(settings.get_string('theme'))});
        row.connect('notify::selected',()=>settings.set_string('theme',names[row.selected]));
        const motion=new Adw.SwitchRow({title:'Animiert',subtitle:'Ausgeschaltet bleibt das Motiv als Standbild sichtbar.'});
        settings.bind('animated',motion,'active',Gio.SettingsBindFlags.DEFAULT);
        const refresh=new Adw.ActionRow({
            title:'Bildcache neu erstellen',activatable:true,
            subtitle:'Erstellt alle sechs Motive für die angeschlossenen Monitore neu. Nicht mehr benötigte Größen werden automatisch entfernt.'});
        refresh.add_suffix(Gtk.Image.new_from_icon_name('view-refresh-symbolic'));
        refresh.connect('activated',()=>settings.set_uint('refresh',(settings.get_uint('refresh')+1)>>>0));
        group.add(row); group.add(motion); group.add(refresh); page.add(group); window.add(page);
    }
}
