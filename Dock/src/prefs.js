import GLib from 'gi://GLib';
import Adw from 'gi://Adw';
import Gtk from 'gi://Gtk';
import Gio from 'gi://Gio';
import {ExtensionPreferences} from 'resource:///org/gnome/Shell/Extensions/js/extensions/prefs.js';

function button(row, icon, label, action) {
    const b = new Gtk.Button({icon_name: icon, valign: Gtk.Align.CENTER});
    b.add_css_class('flat');
    b.update_property([Gtk.AccessibleProperty.LABEL], [label]);
    const motion = new Gtk.EventControllerMotion();
    let timer = 0, tip = null;
    function hide() {
        if (timer) GLib.Source.remove(timer);
        timer = 0;
        if (tip) {
            const old = tip;
            tip = null;
            old.visible = false;
            old.unparent();
        }
    }
    motion.connect('enter', () => {
        hide();
        timer = GLib.timeout_add(GLib.PRIORITY_DEFAULT, 450, () => {
            timer = 0;
            if (b.get_mapped() && b.is_sensitive()) {
                tip = new Gtk.Popover({position: Gtk.PositionType.TOP, autohide: false,
                    focusable: false, can_target: false, child: new Gtk.Label({label})});
                tip.set_parent(b);
                tip.set_offset(0, -6);
                tip.popup();
            }
            return GLib.SOURCE_REMOVE;
        });
    });
    motion.connect('leave', hide);
    b.add_controller(motion);
    b.connect('unmap', hide);
    b.connect('notify::sensitive', hide);
    b.connect('clicked', hide);
    b.connect('clicked', action);
    row.add_suffix(b);
    return b;
}

export default class Preferences extends ExtensionPreferences {
    fillPreferencesWindow(window) {
        const settings = this.getSettings();
        const shell = new Gio.Settings({schema_id:'org.gnome.shell'});
        const page = new Adw.PreferencesPage({title:'Aurora', icon_name:'preferences-desktop-appearance-symbolic'});
        window.add(page);
        const appearance = new Adw.PreferencesGroup({title:'Erscheinungsbild'});
        page.add(appearance);
        const modes=['native','adaptive','original'];
        const mode=settings.get_user_value('icon-mode')?.unpack() ??
            (settings.get_boolean('native-icons')?'native':'original');
        const icons = new Adw.ComboRow({title:'Programmsymbole',
            subtitle:'Kreativ zeichnet eigene Motive. Adaptiv rahmt installierte Symbole lokal ein. Original stellt das vorherige Thema wieder her.',
            model:Gtk.StringList.new(['Kreativ','Adaptiv','Original']),
            selected:modes.indexOf(mode)});
        icons.connect('notify::selected',()=>settings.set_string('icon-mode',modes[icons.selected]));
        appearance.add(new Adw.ActionRow({title:'Rechtlicher Hinweis',subtitle:'Die Symbolgenerierung erfolgt ausschließlich lokal auf deinem Computer. Es werden keine Bilder an externe Server übertragen.' + "\n\n" + 'Die Urheber- und Markenrechte an vorhandenen Programmsymbolen verbleiben bei den jeweiligen Rechteinhabern. Bitte beachte deren Lizenzbedingungen, insbesondere bei der Bearbeitung, kommerziellen Nutzung und Weitergabe generierter Symbole.',subtitle_lines:0}));
        appearance.add(icons);
        const generate=new Adw.ActionRow({title:'Symbole neu generieren',activatable:true});
        generate.add_suffix(new Gtk.Image({icon_name:'view-refresh-symbolic'}));
        generate.subtitle='Vor jedem Durchlauf wird der aktuelle Stand mit Datum und Uhrzeit gesichert. Alle Sicherungen bleiben lokal erhalten.';
        const original=new Adw.ActionRow({title:'Originalsymbole wiederherstellen',activatable:true});
        original.add_suffix(new Gtk.Image({icon_name:'edit-undo-symbolic'}));
        const history=new Adw.ComboRow({title:'Gesicherte Symbolstände'});
        const restore=new Adw.ActionRow({title:'Ausgewählte Sicherung wiederherstellen',activatable:true});
        restore.add_suffix(new Gtk.Image({icon_name:'document-revert-symbolic'}));
        const historyDir=GLib.build_filenamev([GLib.get_user_state_dir(),'aphenaris','icon-backups']);
        const folder=Gio.File.new_for_path(historyDir);
        const generatorPath=GLib.build_filenamev([GLib.get_user_data_dir(),'gnome-shell','extensions','control@aphenaris.local','iconTheme.py']);
        let entries=[], running=false;
        const sync=()=>{
            icons.sensitive=!running;
            generate.sensitive=original.sensitive=!running && icons.selected!==2;
            history.sensitive=restore.sensitive=!running && entries.length>0;
        };
        const reloadHistory=()=>{
            const previous=entries[history.selected];
            entries=[];
            if (folder.query_exists(null)) {
                const files=folder.enumerate_children('standard::name,standard::type',Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS,null);
                let file;
                while ((file=files.next_file(null))) {
                    const id=file.get_name();
                    if (file.get_file_type()===Gio.FileType.DIRECTORY && /^\d{4}-\d\d-\d\d_[\d-]{8}\.\d{6}[+-]\d{4}(-[a-f0-9]+)?$/.test(id))
                        entries.push(id);
                }
                files.close(null);
            }
            entries.sort().reverse();
            const labels=entries.map(id=>id.slice(0,10)+'  '+id.slice(11,19).replaceAll('-',':')+'.'+id.slice(20,23));
            history.model=Gtk.StringList.new(labels.length ? labels : ['Noch keine Sicherungen']);
            history.selected=Math.max(0,entries.indexOf(previous));
            sync();
        };
        const runIcons=(args,success)=>{
            running=true;
            sync();
            const done=ok=>{
                icons.selected=modes.indexOf(settings.get_string('icon-mode'));
                running=false;
                if (ok) entries=[];
                reloadHistory();
                window.add_toast(new Adw.Toast({title:ok?success:'Aktualisierung fehlgeschlagen'}));
            };
            try {
                const proc=Gio.Subprocess.new(['/usr/bin/python3',generatorPath,...args],Gio.SubprocessFlags.NONE);
                proc.wait_check_async(null,(job,res)=>{
                    try { job.wait_check_finish(res); }
                    catch(error) { console.error(error); done(false); return; }
                    done(true);
                });
            } catch(error) { console.error(error); done(false); }
        };
        generate.connect('activated',()=>runIcons(['--apply','--force'],'Symbole aktualisiert'));
        original.connect('activated',()=>runIcons(['--original'],'Originalsymbole wiederhergestellt'));
        restore.connect('activated',()=>runIcons(['--restore',entries[history.selected]],'Sicherung wiederhergestellt'));
        icons.connect('notify::selected',sync);
        appearance.add(generate);
        appearance.add(original);
        appearance.add(history);
        appearance.add(restore);
        GLib.mkdir_with_parents(historyDir,0o700);
        let watch=null;
        history.connect('map',()=>{
            reloadHistory();
            watch=folder.monitor_directory(Gio.FileMonitorFlags.NONE,null);
            watch.connect('changed',reloadHistory);
        });
        history.connect('unmap',()=>{watch?.cancel(); watch=null;});
        reloadHistory();
        for (const [key,title,max] of [['transparency','Transparenz des Hintergrunds (%)',100],['zoom','Symbolvergrößerung (%)',60]]) {
            const row = Adw.SpinRow.new_with_range(0,max,1);
            row.title = title;
            settings.bind(key,row,'value',Gio.SettingsBindFlags.DEFAULT);
            appearance.add(row);
        }
        const reset = new Adw.ActionRow({title:'Dock-Reihenfolge zurücksetzen',activatable:true,
            subtitle:'Symbole und Trennlinien lassen sich direkt im Dock ziehen. Rechtsklick auf eine Linie zum Entfernen. Zurücksetzen stellt die GNOME-Reihenfolge wieder her und behält die Linien.'});
        reset.connect('activated',()=>settings.reset('dock-order'));
        appearance.add(reset);
        const actions=new Adw.PreferencesGroup({title:'Funktionstasten',
            description:'Jede Taste einzeln ein- oder ausblenden. Systemaktionen werden auch in den GNOME-Favoriten geändert.'});
        page.add(actions);
        const switches=new Map();
        const keys=[
            ['local.aphenaris.AppManager.desktop','App-Manager'],
            ['aphenaris-lock.desktop','Bildschirm sperren'],
            ['aphenaris-suspend.desktop','Bereitschaft'],
            ['aphenaris-hibernate.desktop','Ruhezustand'],
            ['abmelden.desktop','Abmelden'],
            ['neustart.desktop','Neu starten'],
            ['ausschalten.desktop','Ausschalten'],
        ];
        for(const [id,title] of keys) {
            const app=Gio.DesktopAppInfo.new(id);
            const pinned=shell.get_strv('favorite-apps').includes(id);
            const row=new Adw.SwitchRow({title,active:pinned,sensitive:!!app || pinned});
            if(app?.get_icon()) row.add_prefix(Gtk.Image.new_from_gicon(app.get_icon()));
            if(!app) row.subtitle='Kein Starter installiert';
            actions.add(row);
            switches.set(id,row);
            row.connect('notify::active',()=>{
                const ids=shell.get_strv('favorite-apps');
                if(row.active===ids.includes(id)) return;
                const layout=settings.get_strv('dock-order');
                if(row.active) {
                    const index=layout.indexOf(id);
                    const next=index<0 ? -1 : ids.indexOf(layout.slice(index+1).find(n=>ids.includes(n)));
                    ids.splice(next<0 ? ids.length : next,0,id);
                    if(index<0 && layout.length) settings.set_strv('dock-order',[...layout,id]);
                } else {
                    if(!layout.length) settings.set_strv('dock-order',ids);
                    ids.splice(ids.indexOf(id),1);
                }
                shell.set_strv('favorite-apps',ids);
            });
        }
        const dash=this.getSettings('org.gnome.shell.extensions.dash-to-dock');
        for(const [key,title,icon] of [['show-trash','Papierkorb','user-trash-symbolic'],
            ['show-show-apps-button','Anwendungstaste anzeigen','view-grid-symbolic']]) {
            const row=new Adw.SwitchRow({title});
            row.add_prefix(Gtk.Image.new_from_icon_name(icon));
            dash.bind(key,row,'active',Gio.SettingsBindFlags.DEFAULT);
            actions.add(row);
        }
        const menuMode=new Adw.ComboRow({title:'Anwendungsmenü',
            subtitle:'Legt fest, was die Anwendungstaste im Dock öffnet.',
            model:Gtk.StringList.new(['GNOME-Anwendungsraster','Klassisches Menü']),
            selected:settings.get_boolean('classic-menu')?1:0});
        menuMode.connect('notify::selected',()=>settings.set_boolean('classic-menu',menuMode.selected===1));

        dash.bind('show-show-apps-button',menuMode,'sensitive',Gio.SettingsBindFlags.GET);
        actions.add(menuMode);
        const order = new Adw.PreferencesGroup({title:'Reihenfolge der GNOME-Favoriten',
            description:'Die Pfeile verschieben angeheftete Programme. Die Änderung gilt auch in der GNOME-Übersicht.'});

        const lines = new Adw.PreferencesGroup({title:'Trennlinien',
            description:'Positionen von links gezählt. Mehrere Linien sind möglich. Eine Linie erscheint, sobald genügend Symbole sichtbar sind.'});
        page.add(lines);
        page.add(order);
        const position = Adw.SpinRow.new_with_range(1,256,1);
        position.title = 'Nach Symbol Nr.';
        lines.add(position);
        const toggle = new Adw.ActionRow({activatable:true});
        lines.add(toggle);
        const redraw = () => {
            const values = settings.get_value('dividers').deepUnpack().sort((a,b)=>a-b);
            toggle.title = values.includes(position.value) ? 'Trennlinie entfernen' : 'Trennlinie einfügen';
            toggle.subtitle = values.length ? 'Gesetzt nach Symbol '+values.join(', ') : 'Keine eigenen Trennlinien';
        };
        toggle.connect('activated',()=>{
            const n = position.value;
            const values = settings.get_value('dividers').deepUnpack();
            const next = values.includes(n) ? values.filter(x=>x!==n) : [...values,n];
            settings.set_value('dividers',new GLib.Variant('ai',next));
            redraw();
        });
        position.connect('notify::value',redraw);
        redraw();
        let rows = [];
        const refresh = () => {
            for (const [group,row] of rows) group.remove(row);
            rows = [];
            const ids = shell.get_strv('favorite-apps');
            for(const [id,row] of switches) row.active=ids.includes(id);
            ids.forEach((id,i)=>{
                const app = Gio.DesktopAppInfo.new(id);
                const row = new Adw.ActionRow({title:(i+1)+' · '+(app?.get_display_name() ?? id),use_markup:false});
                if (app?.get_icon()) row.add_prefix(Gtk.Image.new_from_gicon(app.get_icon()));
                const move = j => {
                    const next = ids.slice();
                    [next[i],next[j]] = [next[j],next[i]];
                    const layout = settings.get_strv('dock-order');
                    const first = layout.indexOf(ids[i]), second = layout.indexOf(ids[j]);
                    if (first>=0 && second>=0) {
                        [layout[first],layout[second]] = [layout[second],layout[first]];
                        settings.set_strv('dock-order',layout);
                    }
                    shell.set_strv('favorite-apps',next);
                };
                button(row,'go-previous-symbolic','Nach links',()=>move(i-1)).sensitive = i>0;
                button(row,'go-next-symbolic','Nach rechts',()=>move(i+1)).sensitive = i<ids.length-1;
                order.add(row);
                rows.push([order,row]);
            });
        };
        refresh();
        const update = settings.connect('changed::dividers',redraw);
        const change = shell.connect('changed::favorite-apps', refresh);
        window.connect('close-request',()=>{settings.disconnect(update);shell.disconnect(change);return false;});
    }
}
