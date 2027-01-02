import {profiles} from './profiles.js';
import {addLicenses} from './licenses.js';
import {preference} from './language.js';
import Pango from 'gi://Pango';
import Adw from 'gi://Adw';
import Gtk from 'gi://Gtk';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import AuroraPrefs from './auroraPrefs.js';
import GObject from 'gi://GObject';
import Gdk from 'gi://Gdk?version=4.0';
import {themes} from './layout.js';

function group(page,title,description='') {
    const section=new Adw.PreferencesGroup({title,description});
    page.add(section);
    return section;
}
function toggle(section,settings,key,title,subtitle='') {
    const row=new Adw.SwitchRow({title,subtitle});
    settings.bind(key,row,'active',Gio.SettingsBindFlags.DEFAULT);
    section.add(row);
    return row;
}
function number(section,settings,key,title,min,max) {
    const row=Adw.SpinRow.new_with_range(min,max,1);
    row.title=title;
    settings.bind(key,row,'value',Gio.SettingsBindFlags.DEFAULT);
    section.add(row);
    return row;
}
function choice(section,settings,key,title,values) {
    const keys=Object.keys(values);
    const row=new Adw.ComboRow({title,model:Gtk.StringList.new(Object.values(values)),
        selected:keys.indexOf(settings.get_string(key))});
    row.connect('notify::selected',()=>settings.set_string(key,keys[row.selected]));
    section.add(row);
    return row;
}

export default class ControlPrefs extends AuroraPrefs {
    pulsarStartup(window,desktop) {
        const section=group(desktop,'Aphenaris Pulsar');
        const installed=!!GLib.find_program_in_path('weckpilot-qt6');
        const dir=GLib.build_filenamev([GLib.get_user_config_dir(),'autostart']);
        const path=GLib.build_filenamev([dir,'weckpilot-qt6.desktop']);
        const groupName='Desktop Entry';
        const commands=['','weckpilot-qt6 --hidden','weckpilot-qt6'];
        function mode() {
            if(!GLib.file_test(path,GLib.FileTest.EXISTS)) return 0;
            const entry=new GLib.KeyFile();
            entry.load_from_file(path,GLib.KeyFileFlags.NONE);
            const keys=entry.get_keys(groupName)[0];
            const index=commands.indexOf(entry.get_string(groupName,'Exec'));
            if(index<1) return -1;
            if((keys.includes('Hidden') && entry.get_boolean(groupName,'Hidden')) ||
               (keys.includes('X-GNOME-Autostart-enabled') && !entry.get_boolean(groupName,'X-GNOME-Autostart-enabled'))) return 0;
            return index;
        }
        let current=-1;
        try { current=mode(); } catch (_) {}
        section.description=!installed?'Pulsar über den Installer einrichten.':current<0?'Eigener Autostart-Eintrag bleibt unverändert.':
            'Im Hintergrund bleiben die Weckzeiten aktiv. Die Auswahl gilt ab der nächsten Anmeldung.';
        const row=new Adw.ComboRow({
            title:'Wecker bei der Anmeldung',use_subtitle:true,
            model:Gtk.StringList.new(['Nicht starten','Im Hintergrund starten','Auf dem Desktop anzeigen']),
            selected:Math.max(current,0),sensitive:installed && current>=0,
        });
        section.add(row);
        row.connect('notify::selected',()=>{
            if(row.selected===current) return;
            try {
                if(mode()<0 || GLib.file_test(path,GLib.FileTest.IS_SYMLINK)) throw Error();
                if(row.selected===0) {
                    const file=Gio.File.new_for_path(path);
                    if(file.query_exists(null)) file.delete(null);
                } else {
                    if(GLib.mkdir_with_parents(dir,0o700)!==0) throw Error();
                    GLib.file_set_contents(path,'[Desktop Entry]\nType=Application\nName=Aphenaris Pulsar\nExec='+commands[row.selected]+'\n');
                }
                current=row.selected;
            } catch (_) {
                row.selected=current;
                window.add_toast(new Adw.Toast({title:'Autostart konnte nicht gespeichert werden.'}));
            }
        });
        return row;
    }
    languages(window,desktop) {
        const section=group(desktop,'Sprache','Programme neu öffnen. Für die Desktop-Leiste und das Dock einmal ab- und wieder anmelden.');
        const base=Gio.File.new_for_uri(import.meta.url).get_parent();
        const modes=['auto','de','en','custom'];
        const names=['Systemsprache',"Deutsch","English",'Eigene Sprachdatei'];
        const row=new Adw.ComboRow({title:'Sprache für Aphenaris'});
        section.add(row);
        const toast=title=>window.add_toast(new Adw.Toast({title}));
        const action=(title,icon,fn)=>{
            const item=new Adw.ActionRow({title,activatable:true});
            item.add_suffix(new Gtk.Image({icon_name:icon}));
            item.connect('activated',fn);
            section.add(item);
            return item;
        };
        let updating=false;
        const refresh=()=>{
            updating=true;
            const data=preference();
            if(!row.model || row.model.get_n_items()!==(data.translations?4:3)) row.model=Gtk.StringList.new(data.translations?names:names.slice(0,3));
            row.selected=modes.indexOf(data.language);
            gnome.sensitive=['de','en'].includes(data.language);
            updating=false;
        };
        const save=(...args)=>{
            try {
                const proc=Gio.Subprocess.new(['/usr/bin/python3','-I',base.get_child('language.py').get_path(),...args],
                    Gio.SubprocessFlags.STDERR_SILENCE);
                if(!proc.wait_check(null)) throw Error();
                toast('Gespeichert. Programme neu öffnen und für den Desktop neu anmelden.');
            } catch (_) {
                toast('Speichern fehlgeschlagen. JSON, Schlüssel und Platzhalter prüfen.');
            }
            refresh();
        };
        row.connect('notify::selected',()=>{if(!updating && modes[row.selected]!==preference().language) save(modes[row.selected]);});
        action('Sprachdatei importieren …','document-open-symbolic',()=>{
            const dialog=new Gtk.FileDialog({title:'Sprachdatei importieren …'});
            dialog.open(window,null,(d,res)=>{
                try {
                    const path=d.open_finish(res).get_path();
                    if(path) save('import',path);
                    else toast('Bitte eine lokale JSON-Datei wählen.');
                } catch(e) {if(!e.matches(Gtk.DialogError,Gtk.DialogError.DISMISSED)) logError(e);}
            });
        }).subtitle='Lokale JSON-Datei bis 1 MB. Ersetzt die bisherige eigene Übersetzung. Leere Felder bleiben Englisch.';
        action('Übersetzungsvorlage speichern …','document-save-symbolic',()=>{
            const dialog=new Gtk.FileDialog({initial_name:'Aphenaris.json'});
            dialog.save(window,null,(d,res)=>{
                try {
                    const dest=d.save_finish(res);
                    base.get_child('language-template.json').copy(dest,Gio.FileCopyFlags.OVERWRITE,null,null);
                    toast('Vorlage gespeichert.');
                } catch(e) {if(!e.matches(Gtk.DialogError,Gtk.DialogError.DISMISSED)) toast('Vorlage konnte nicht gespeichert werden.');}
            });
        });
        const gnome=action('Auswahl auch für GNOME übernehmen','preferences-desktop-locale-symbolic',()=>{
            const code={de:'de_DE.UTF-8',en:'en_US.UTF-8'}[preference().language];
            if(!code) return;
            const service='org.freedesktop.Accounts';
            const fail=()=>toast('GNOME-Sprache konnte nicht geändert werden. Installierte Sprachen prüfen.');
            Gio.DBus.system.call(service,'/org/freedesktop/Accounts',service,'FindUserByName',
                new GLib.Variant('(s)',[GLib.get_user_name()]),null,0,5000,null,(bus,res)=>{
                try {
                    const [path]=bus.call_finish(res).deepUnpack();
                    bus.call(service,path,service+'.User','SetLanguage',new GLib.Variant('(s)',[code]),null,
                        Gio.DBusCallFlags.ALLOW_INTERACTIVE_AUTHORIZATION,60000,null,(b,r)=>{
                            try {b.call_finish(r);toast('GNOME-Sprache gespeichert. Bitte neu anmelden.');}
                            catch(_){fail();}
                        });
                } catch(_){fail();}
            });
        });
        gnome.subtitle='Ändert die Sitzungssprache dieses Kontos auch für andere Anwendungen. Nur für Deutsch oder Englisch.';
        refresh();
    }
    fillDockOptions(window,options) {
        const dash=this.getSettings('org.gnome.shell.extensions.dash-to-dock');
        const placement=group(options,'Position und Größe',
            'Vergrößerung und freie Anordnung stehen am unteren Bildschirmrand zur Verfügung.');
        choice(placement,dash,'dock-position','Bildschirmrand',{BOTTOM:'Unten',LEFT:'Links',RIGHT:'Rechts',TOP:'Oben'});
        const multi=toggle(placement,dash,'multi-monitor','Auf allen Bildschirmen anzeigen');
        const monitors=window.get_display().get_monitors();
        const monitor=new Adw.ComboRow({title:'Bildschirm'});
        placement.add(monitor);
        let connectors=[];
        let updating=false;
        const updateMonitors=()=>{
            updating=true;
            const labels=['Hauptbildschirm'];
            connectors=['primary'];
            for(let i=0;i<monitors.get_n_items();i++) {
                const m=monitors.get_item(i);
                const port=m.get_connector();
                if(!port) continue;
                connectors.push(port);
                labels.push([m.get_model(),port].filter(Boolean).join(' · '));
            }
            const index=dash.get_int('preferred-monitor');
            const port=dash.get_string('preferred-monitor-by-connector');
            if(index===-2 && port && !connectors.includes(port)) {
                connectors.push(port);
                labels.push(port+' (nicht verbunden)');
            }
            monitor.model=Gtk.StringList.new(labels);
            monitor.selected=index===-2 ? Math.max(0,connectors.indexOf(port)) :
                index>=0 && index<monitors.get_n_items()?index+1:0;
            updating=false;
        };
        updateMonitors();
        monitor.connect('notify::selected',()=>{
            if(updating || !connectors[monitor.selected]) return;
            dash.set_string('preferred-monitor-by-connector',connectors[monitor.selected]);
            dash.set_int('preferred-monitor',-2);
        });
        const monitorSignal=monitors.connect('items-changed',updateMonitors);
        window.connect('close-request',()=>{monitors.disconnect(monitorSignal);return false;});
        const depend=(source,target,invert=false)=>source.bind_property('active',target,'sensitive',
            GObject.BindingFlags.SYNC_CREATE | (invert?GObject.BindingFlags.INVERT_BOOLEAN:0));
        depend(multi,monitor,true);
        const switches=(parent,pairs)=>{
            for(const [key,title] of pairs) toggle(parent,dash,key,title);
        };
        function details(parent,title) {
            const row=new Adw.ExpanderRow({title});
            parent.add(row);
            return {add:child=>row.add_row(child)};
        }
        const percent=(parent,key,title,min=0)=>{
            const row=Adw.SpinRow.new_with_range(min,100,1);
            row.title=title+' (%)';
            row.value=Math.round(dash.get_double(key)*100);
            row.connect('notify::value',()=>dash.set_double(key,row.value/100));
            parent.add(row);
            return row;
        };
        number(placement,dash,'dash-max-icon-size','Maximale Symbolgröße in Pixeln',16,128);
        toggle(placement,dash,'icon-size-fixed','Feste Symbolgröße');
        const full=toggle(placement,dash,'extend-height','Gesamten Bildschirmrand nutzen');
        depend(full,percent(placement,'height-fraction','Maximale Länge',33),true);
        depend(full,toggle(placement,dash,'always-center-icons','Symbole zentrieren'));
        const shape=details(placement,'Form und Abstände');
        switches(shape,[['custom-theme-shrink','Kompakte Abstände'],['force-straight-corner','Eckige Dock-Ränder'],['apply-custom-theme','Integriertes Design der Dock-Basis']]);
        const visibility=group(options,'Sichtbarkeit');
        const fixedDock=toggle(visibility,dash,'dock-fixed','Dock immer anzeigen');
        const hide=new Adw.ExpanderRow({title:'Automatisches Ausblenden'});
        depend(fixedDock,hide,true);
        visibility.add(hide);
        const hiding={add:item=>hide.add_row(item)};
        switches(hiding,[['autohide','Ausblenden, wenn die Maus das Dock verlässt'],
            ['intellihide','Bei überlappenden Fenstern ausblenden'],
            ['autohide-in-fullscreen','Auch im Vollbild ausblenden'],
            ['show-dock-urgent-notify','Bei dringenden Meldungen einblenden']]);
        choice(hiding,dash,'intellihide-mode','Fenster berücksichtigen',{ALL_WINDOWS:'Alle Fenster',FOCUS_APPLICATION_WINDOWS:'Aktive Anwendung',MAXIMIZED_WINDOWS:'Maximierte Fenster',ALWAYS_ON_TOP:'Immer im Vordergrund'});
        toggle(hiding,dash,'require-pressure-to-show','Zeiger gegen den Rand drücken');
        number(hiding,dash,'pressure-threshold','Druckschwelle',0,1000);
        for(const [key,label] of [['show-delay','Einblendverzögerung'],['hide-delay','Ausblendverzögerung'],['animation-time','Animationsdauer']]) {
            const row=Adw.SpinRow.new_with_range(0,5000,10);
            row.title=label+' in ms';
            row.value=Math.round(dash.get_double(key)*1000);
            row.connect('notify::value',()=>dash.set_double(key,row.value/1000));
            hiding.add(row);
        }
        switches(visibility,[['show-favorites','Favoriten anzeigen'],['show-running','Laufende Anwendungen anzeigen']]);
        const windows=details(visibility,'Fenster und Arbeitsflächen');
        switches(windows,[['isolate-workspaces','Nur aktuelle Arbeitsfläche'],['workspace-agnostic-urgent-windows','Dringende Fenster aller Arbeitsflächen'],
            ['isolate-monitors','Nur Fenster dieses Bildschirms'],['scroll-to-focused-application','Zur aktiven Anwendung scrollen'],
            ['show-windows-preview','Fenstervorschau anzeigen'],['default-windows-preview-to-open','Vorschau direkt aufklappen'],
            ['disable-overview-on-startup','Nach der Anmeldung direkt zum Desktop']]);
        percent(windows,'preview-size-scale','Vorschaugröße, 0 für Automatik');
        const volumes=details(visibility,'Laufwerke und Netzwerk');
        switches(volumes,[['show-mounts','Laufwerke anzeigen'],['show-mounts-only-mounted','Nur eingebundene Laufwerke'],
            ['show-mounts-network','Netzlaufwerke anzeigen'],['isolate-locations','Getrennte Fenster für Laufwerke und Papierkorb']]);
        const controls=group(options,'Bedienung');
        const clicks={skip:'Aktivieren',minimize:'Minimieren',launch:'Neues Fenster','cycle-windows':'Fenster wechseln',
            'minimize-or-overview':'Minimieren oder Übersicht',previews:'Vorschau','minimize-or-previews':'Minimieren oder Vorschau',
            'focus-or-previews':'Aktivieren oder Vorschau','focus-or-appspread':'Aktivieren oder Fensterübersicht',
            'focus-minimize-or-previews':'Aktivieren, minimieren oder Vorschau',
            'focus-minimize-or-appspread':'Aktivieren, minimieren oder Übersicht',quit:'Beenden'};
        choice(controls,dash,'click-action','Klick auf eine laufende App',clicks);
        choice(controls,dash,'scroll-action','Mausrad',{'do-nothing':'Keine Aktion','cycle-windows':'Fenster wechseln','switch-workspace':'Arbeitsfläche wechseln'});
        const extra=details(controls,'Weitere Mausaktionen');
        for(const [key,label] of [['shift-click-action','Umschalt + Klick'],['middle-click-action','Mittelklick'],['shift-middle-click-action','Umschalt + Mittelklick']])
            choice(extra,dash,key,label,clicks);
        switches(extra,[['minimize-shift','Mit Umschalt minimieren'],['activate-single-window','Einzelnes Fenster aktivieren'],['scroll-switch-workspace','Auf leerer Fläche Arbeitsflächen wechseln'],['hide-tooltip','Hinweistexte ausblenden']]);
        const keys=details(controls,'Tastenkürzel');
        switches(keys,[['hot-keys','Super + Ziffer aktivieren'],['hotkeys-overlay','Nummern einblenden'],['hotkeys-show-dock','Dock bei Tastenkürzeln anzeigen']]);
        const shortcut=new Adw.EntryRow({title:'Tastenkürzel für die Nummern',text:dash.get_string('shortcut-text'),show_apply_button:true});
        shortcut.connect('apply',()=>{
            const [ok,key,mods]=Gtk.accelerator_parse(shortcut.text);
            if(!ok || !key) {shortcut.add_css_class('error');return;}
            shortcut.remove_css_class('error');
            dash.set_string('shortcut-text',shortcut.text);
            dash.set_strv('shortcut',[Gtk.accelerator_name(key,mods)]);
        });
        keys.add(shortcut);
        number(keys,dash,'shortcut-timeout','Anzeigedauer in Sekunden',1,60);
        const indicators=group(options,'Status der Anwendungen');
        choice(indicators,dash,'running-indicator-style','Markierung',{DEFAULT:'Standard',DOTS:'Punkte',SQUARES:'Quadrate',DASHES:'Striche',SEGMENTED:'Unterstrich mit Segmenten',SOLID:'Durchgehende Linie',CILIORA:'Ciliora',METRO:'Metro',BINARY:'Binär',DOT:'Einzelner Punkt'});
        const colors=details(indicators,'Farben und Effekte');
        switches(colors,[['running-indicator-dominant-color','Farbe des Symbols übernehmen'],['custom-theme-customize-running-dots','Eigene Farben verwenden']]);
        for(const [key,title] of [['custom-theme-running-dots-color','Füllfarbe'],['custom-theme-running-dots-border-color','Randfarbe']]) {
            const row=new Adw.ActionRow({title});
            const color=new Gdk.RGBA();
            color.parse(dash.get_string(key));
            const button=new Gtk.ColorDialogButton({dialog:new Gtk.ColorDialog({with_alpha:false}),rgba:color,valign:Gtk.Align.CENTER});
            button.connect('notify::rgba',()=>{
                const c=button.rgba;
                dash.set_string(key,'#'+[c.red,c.green,c.blue].map(v=>Math.round(v*255).toString(16).padStart(2,'0')).join(''));
            });
            row.add_suffix(button);
            colors.add(row);
        }
        number(colors,dash,'custom-theme-running-dots-border-width','Randbreite in Pixeln',0,10);
        switches(colors,[['unity-backlit-items','Symbole hinterleuchten'],['apply-glossy-effect','Glanz hinzufügen'],
            ['dance-urgent-applications','Dringende Anwendungen animieren']]);
        switches(indicators,[['show-icons-emblems','Embleme anzeigen'],['show-icons-notifications-counter','Benachrichtigungen zählen'],
            ['application-counter-overrides-notifications','App-Zähler bevorzugen']]);
    }

    fillPreferencesWindow(window) {
        window.set_default_size(1190,780);
        const control=this.getSettings('org.gnome.shell.extensions.aphenaris-control');

        const page=(title,icon_name)=>{
            const p=new Adw.PreferencesPage({title,icon_name});
            window.add(p);
            return p;
        };
        const installation=page('Installation','system-software-install-symbolic');
        const setup=group(installation,'Aphenaris einrichten');
        const script=Gio.File.new_for_uri(import.meta.url).get_parent().get_child('setup_panel.py');
        const installer='/usr/share/aphenaris-installer/Installer/aphenaris-install.py';
        const launch=(section,title,subtitle,icon_name,mode)=>{
            const row=new Adw.ActionRow({title,subtitle,activatable:true});
            row.add_prefix(new Gtk.Image({icon_name}));
            row.add_suffix(new Gtk.Image({icon_name:'go-next-symbolic'}));
            row.connect('activated',()=>{
                try {
                    if(!GLib.file_test(installer,GLib.FileTest.IS_REGULAR))throw new Error(installer);
                    const proc=Gio.Subprocess.new(['/usr/bin/python3','-I',script.get_path(),mode],Gio.SubprocessFlags.NONE);
                    proc.wait_check_async(null,(p,r)=>{
                        try {p.wait_check_finish(r);}
                        catch {
                            const missing=p.get_if_exited() && p.get_exit_status()===3;
                            window.add_toast(new Adw.Toast({title:missing?'Keine Installationssicherung vorhanden.':'Installationsassistent konnte nicht gestartet werden.'}));
                        }
                    });
                } catch {
                    window.add_toast(new Adw.Toast({title:'Bitte den aktuellen Aphenaris-Installer installieren.'}));
                }
            });
            section.add(row);
        };
        launch(setup,'Desktop aktualisieren','Desktop-Komponenten auswählen und erneut einrichten.',
            'preferences-desktop-appearance-symbolic','desktop');
        launch(setup,'Systempakete für alle Benutzer','Installierte Versionen prüfen und weitere Pakete auswählen.',
            'package-x-generic-symbolic','system');
        super.fillPreferencesWindow(window);
        const options=page('Dock-Optionen','preferences-system-symbolic');
        this.fillDockOptions(window,options);
        const topBar=page('Obere Leiste','go-top-symbolic');
        const panel=group(topBar,'Menü und Darstellung','Das Aphenaris-Menü öffnet Control, die Aktivitäten und die Systemaktionen.');
        toggle(panel,control,'panel','Aphenaris-Leiste','Ausgeschaltet erscheint die ursprüngliche GNOME-Leiste.');
        number(panel,control,'panel-transparency','Transparenz in Prozent',0,100);
        toggle(panel,control,'panel-app','Name der aktiven Anwendung');
        toggle(panel,control,'panel-notifications','Benachrichtigungszentrale','Bis zu 30 Meldungen im Arbeitsspeicher. Beim Sperren löschen.');
        toggle(panel,control,'clipboard-history','Zwischenablageverlauf','Bis zu 20 Einträge im Arbeitsspeicher. Beim Sperren löschen. Unmarkierte Passwörter können erfasst werden.');
        toggle(panel,control,'panel-updates','Update-Hinweis anzeigen',
            'Auf GitHub nach Updates suchen. Ein Klick auf das gelbe Symbol öffnet die verfügbaren Updates.');
        const interval=number(panel,control,'update-interval','Update-Prüfintervall in Minuten',5,1440);
        control.bind('panel-updates',interval,'sensitive',Gio.SettingsBindFlags.GET);
        toggle(panel,control,'panel-spaces','Arbeitsflächen im Aphenaris-Menü');
        toggle(panel,control,'panel-activities','Arbeitsflächenanzeige neben dem Logo');
        choice(panel,control,'panel-clock','Position der Uhr',{left:'Links',center:'Mitte',right:'Rechts'});
        const stats=group(topBar,'Systemauslastung','Ein Klick auf die Werte zeigt Details. Bei wenig Platz erscheint ein gemeinsames Symbol.');
        toggle(stats,control,'panel-cpu','CPU-Auslastung','Durchschnitt aller Kerne in Prozent');
        toggle(stats,control,'panel-ram','Arbeitsspeicher','Belegung in Prozent, im Menü zusätzlich in GiB');
        toggle(stats,control,'panel-up','↑ Upload','Gesendete Daten pro Sekunde');
        toggle(stats,control,'panel-down','↓ Download','Empfangene Daten pro Sekunde');
        number(stats,control,'panel-interval','Messintervall in Sekunden',1,10);
        const panelUI=new Gio.Settings({schema_id:'org.gnome.desktop.interface'});
        const clock=group(topBar,'Uhr und Kalender');
        toggle(clock,panelUI,'clock-show-date','Datum');
        toggle(clock,panelUI,'clock-show-weekday','Wochentag');
        toggle(clock,panelUI,'clock-show-seconds','Sekunden');
        const search=page('Orbit','edit-find-symbolic');
        const bar=group(search,'Suchleiste','Ohne Kürzel stehen alle Sucharten zur Auswahl. * sucht im Web, + in den Programmen und # in Dateien.');
        bar.add(new Adw.ActionRow({title:'= Rechnen und Umrechnen · ? Einstellungen · : Zwischenablage · @ Lesezeichen · ~ Letzte Dateien · ! Systemaktionen'}));
        toggle(bar,control,'orbit','Orbit anzeigen');
        choice(bar,control,'file-scope','Dateisuche',{home:'Suche im Home-Ordner',filesystem:'Suche im gesamten Dateisystem'});
        number(bar,control,'search-width','Breite in Pixeln',250,800);
        number(bar,control,'search-gap','Abstand zum unteren Rand in Pixeln',0,600);
        number(bar,control,'search-opacity','Deckkraft im Ruhezustand (%)',5,100);

        const novaGroup=group(search,'Nova','Tastenkürzel mit Strg, Alt oder Super. Leeres Feld deaktiviert das Kürzel.');
        const novaKey=new Adw.EntryRow({title:'Nova öffnen',text:control.get_strv('aphenaris-nova')[0]??'',show_apply_button:true});
        novaKey.connect('apply',()=>{
            const value=novaKey.text.trim();
            const [ok,key,mods]=Gtk.accelerator_parse(value);
            if(value && (!ok || !Gtk.accelerator_valid(key,mods) ||
                !(mods & (Gdk.ModifierType.CONTROL_MASK|Gdk.ModifierType.ALT_MASK|Gdk.ModifierType.SUPER_MASK)))){
                novaKey.add_css_class('error');return;
            }
            novaKey.remove_css_class('error');
            control.set_strv('aphenaris-nova',value?[Gtk.accelerator_name(key,mods)]:[]);
        });
        novaGroup.add(novaKey);
        const missionGroup=group(search,'Mission Control','Tastenkürzel mit Strg, Alt oder Super. Leeres Feld deaktiviert das Kürzel.');
        const missionKey=new Adw.EntryRow({title:'Mission Control öffnen',text:control.get_strv('aphenaris-mission')[0]??'',show_apply_button:true});
        missionKey.connect('apply',()=>{
            const value=missionKey.text.trim();
            const [ok,key,mods]=Gtk.accelerator_parse(value);
            if(value && (!ok || !Gtk.accelerator_valid(key,mods) ||
                !(mods & (Gdk.ModifierType.CONTROL_MASK|Gdk.ModifierType.ALT_MASK|Gdk.ModifierType.SUPER_MASK)))){
                missionKey.add_css_class('error');return;
            }
            missionKey.remove_css_class('error');
            control.set_strv('aphenaris-mission',value?[Gtk.accelerator_name(key,mods)]:[]);
        });
        missionGroup.add(missionKey);
        const backgrounds=page('Hintergründe','preferences-desktop-wallpaper-symbolic');
        const images=group(backgrounds,'Alle Bildschirme','Jeder Bildschirm erhält die passende Auflösung. Beim ersten Start kann die Erzeugung einige Sekunden dauern.');
        toggle(images,control,'background','Aphenaris-Hintergrund anzeigen','Ausgeschaltet erscheint der GNOME-Hintergrund.');
        const wall=this.getSettings('org.gnome.shell.extensions.aphenaris-wallpapers');
        const fixed=choice(images,wall,'theme','Festes Motiv',Object.fromEntries(Object.keys(themes).map(n=>[n,n.replaceAll('-',' ')])));
        toggle(images,wall,'animated','Animiert');
        const refresh=new Adw.ActionRow({title:'Bildcache neu erstellen',activatable:true});
        refresh.add_suffix(Gtk.Image.new_from_icon_name('view-refresh-symbolic'));
        refresh.connect('activated',()=>wall.set_uint('refresh',(wall.get_uint('refresh')+1)>>>0));
        images.add(refresh);

        const cycle=group(backgrounds,'Automatischer Hintergrundwechsel',
            'Alle Bildschirme wechseln gemeinsam. Beim Ausschalten kehrt das feste Motiv zurück.');
        toggle(cycle,wall,'rotate','Automatisch wechseln');
        wall.bind('rotate',fixed,'sensitive',Gio.SettingsBindFlags.GET | Gio.SettingsBindFlags.INVERT_BOOLEAN);
        number(cycle,wall,'interval','Anzeigedauer pro Bild in Minuten',1,10080);
        toggle(cycle,wall,'shuffle','Zufällige Reihenfolge','Kein Motiv erscheint zweimal hintereinander.');
        number(cycle,wall,'fade','Überblendung in Sekunden',0,60);
        const presets=new Adw.ActionRow({title:'Übergang',subtitle:'0 wechselt sofort. Standard sind 5 Sekunden.'});
        const buttons=new Gtk.Box({valign:Gtk.Align.CENTER});
        buttons.add_css_class('linked');
        for(const seconds of [0,1,3,5,10]) {
            const b=new Gtk.Button({label:String(seconds)});
            b.connect('clicked',()=>wall.set_int('fade',seconds));
            buttons.append(b);
        }
        presets.add_suffix(buttons);
        cycle.add(presets);
        const advance=new Adw.ActionRow({title:'Jetzt wechseln',activatable:true});
        advance.add_suffix(Gtk.Image.new_from_icon_name('media-skip-forward-symbolic'));
        advance.connect('activated',()=>wall.set_uint('advance',(wall.get_uint('advance')+1)>>>0));
        cycle.add(advance);
        const selection=group(backgrounds,'Motive','Ohne Zufall gilt die Reihenfolge dieser Liste.');
        const switches=new Map();
        const updateSelection=()=>{
            const names=wall.get_strv('playlist');
            for(const [name,row] of switches) row.active=names.includes(name);
            const count=[...switches.values()].filter(row=>row.active).length;
            advance.sensitive=count>=2 && wall.get_boolean('rotate') && control.get_boolean('background');
            advance.subtitle=count<2?'Bitte mindestens zwei Motive auswählen.':'';
        };
        for(const name of Object.keys(themes)) {
            const row=new Adw.SwitchRow({title:name.replaceAll('-',' ')});
            selection.add(row);
            switches.set(name,row);
            row.connect('notify::active',()=>{
                if(wall.get_strv('playlist').includes(name)===row.active) return;
                wall.set_strv('playlist',[...switches].filter(([,r])=>r.active).map(([n])=>n));
            });
        }
        updateSelection();
        wall.connect('changed::playlist',updateSelection);
        wall.connect('changed::rotate',updateSelection);
        control.connect('changed::background',updateSelection);

        const design=page('Design','applications-graphics-symbolic');
        const ui=new Gio.Settings({schema_id:'org.gnome.desktop.interface'});
        const dock=this.getSettings('org.gnome.shell.extensions.aphenaris-dock');
        const style=Adw.StyleManager.get_default();
        const provider=new Gtk.CssProvider();
        provider.load_from_path(this.path+'/aphenaris.css');
        const display=window.get_display();
        Gtk.StyleContext.add_provider_for_display(display,provider,Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION);
        const appearance=group(design,'Erscheinungsbild');
        toggle(appearance,control,'appearance','Aphenaris-Design','Für Dock, Orbit, Control sowie Menüs und Dialoge der GNOME Shell.');
        const scheme=choice(appearance,ui,'color-scheme','GNOME-Farbmodus',{default:'Standard','prefer-light':'Hell','prefer-dark':'Dunkel'});
        scheme.subtitle='Gilt auch für Anwendungen, die dem System folgen.';
        choice(appearance,ui,'accent-color','GNOME-Akzentfarbe',{blue:'Blau',teal:'Türkis',green:'Grün',yellow:'Gelb',orange:'Orange',red:'Rot',pink:'Rosa',purple:'Violett',slate:'Schiefer'});
        const font=new Adw.ActionRow({title:'GNOME-Systemschrift'});
        const picker=new Gtk.FontDialogButton({dialog:new Gtk.FontDialog(),valign:Gtk.Align.CENTER});
        picker.font_desc=Pango.FontDescription.from_string(ui.get_string('font-name'));
        picker.connect('notify::font-desc',()=>ui.set_string('font-name',picker.font_desc.to_string()));
        font.add_suffix(picker);
        appearance.add(font);
        const night=group(design,'Automatischer Nachtmodus','Lokale Uhrzeit im Format HH:MM. Tagsüber gilt der helle Standard, nachts der dunkle Farbmodus.');
        toggle(night,control,'night-enabled','Nach Zeitplan wechseln');
        ui.connect('changed::color-scheme',()=>{
            const n=['default','prefer-light','prefer-dark'].indexOf(ui.get_string('color-scheme'));
            if(n>=0 && scheme.selected!==n)scheme.selected=n;
        });
        control.bind('night-enabled',scheme,'sensitive',Gio.SettingsBindFlags.GET|Gio.SettingsBindFlags.INVERT_BOOLEAN);
        for(const [key,title,other] of [['night-start','Nachtbeginn','night-end'],['night-end','Tagesbeginn','night-start']]) {
            const minutes=control.get_int(key);
            const text=[Math.floor(minutes/60),minutes%60].map(n=>String(n).padStart(2,'0')).join(':');
            const row=new Adw.EntryRow({title,text,show_apply_button:true});
            row.connect('apply',()=>{
                const parts=/^([01]\d|2[0-3]):([0-5]\d)$/.exec(row.text.trim());
                const value=parts?Number(parts[1])*60+Number(parts[2]):-1;
                if(value<0 || value===control.get_int(other)){
                    row.add_css_class('error');
                    row.title='Ungültige oder gleiche Uhrzeit';
                    return;
                }
                row.title=title;
                row.remove_css_class('error');
                control.set_int(key,value);
            });
            night.add(row);
        }
        const accessible=group(design,'Barrierefreiheit','Diese Einstellungen gelten für das gesamte GNOME-Benutzerkonto.');
        const scaling=Adw.SpinRow.new_with_range(0.75,3.0,0.05);
        scaling.title='Schriftgröße · Faktor (1,00 = 100 %)';
        scaling.digits=2;
        ui.bind('text-scaling-factor',scaling,'value',Gio.SettingsBindFlags.DEFAULT);
        accessible.add(scaling);
        const a11y=new Gio.Settings({schema_id:'org.gnome.desktop.a11y.interface'});
        toggle(accessible,a11y,'high-contrast','Hoher Kontrast');
        toggle(accessible,ui,'enable-animations','GNOME-Animationen');
        const resetSize=new Adw.ActionRow({title:'Schriftgröße zurücksetzen',activatable:true});
        resetSize.connect('activated',()=>ui.reset('text-scaling-factor'));
        accessible.add(resetSize);
        const sample=group(design,'Live-Vorschau','Fahre mit der Maus über die Symbole, um die Vergrößerung zu testen.');
        const background=new Gtk.Box({orientation:Gtk.Orientation.VERTICAL,spacing:15,css_classes:['vel-preview']});
        const query=new Gtk.Label({label:'⌕   Suchen …',halign:Gtk.Align.CENTER,css_classes:['vel-preview-search']});
        background.append(query);
        const previewDock=new Gtk.Overlay({halign:Gtk.Align.CENTER});
        const plate=new Gtk.Box({css_classes:['vel-preview-bar']});
        const tiles=new Gtk.Box({spacing:10,halign:Gtk.Align.CENTER,valign:Gtk.Align.END,
            margin_start:12,margin_end:12,margin_top:9,margin_bottom:9});
        plate.set_can_target(false);
        previewDock.set_child(plate);
        previewDock.add_overlay(tiles);
        previewDock.set_measure_overlay(tiles,true);
        const iconDir=GLib.build_filenamev([GLib.get_user_data_dir(),'gnome-shell','extensions','control@aphenaris.local','icons']);
        for(const name of ['vel-grid','vel-folder','vel-document','vel-code','vel-audio','vel-trash']) {
            const tile=Gtk.Image.new_from_file(iconDir+'/'+name+'.svg');
            tile.pixel_size=36;
            tile.valign=Gtk.Align.END;
            const hover=new Gtk.EventControllerMotion();
            hover.connect('enter',()=>tile.pixel_size=Math.round(36*(1+dock.get_int('zoom')/100)));
            hover.connect('leave',()=>tile.pixel_size=36);
            tile.add_controller(hover);
            tiles.append(tile);
        }
        background.append(previewDock);
        sample.add(background);
        const update=()=>{
            const enabled=control.get_boolean('appearance') && !style.high_contrast;
            for(const name of ['vel-night','vel-day']) window.remove_css_class(name);
            if(enabled) window.add_css_class(style.dark?'vel-night':'vel-day');
            plate.opacity=1-dock.get_int('transparency')/100;
            query.opacity=control.get_int('search-opacity')/100;
        };
        const hooks=[[style,'notify::dark'],[style,'notify::high-contrast'],[control,'changed::appearance'],
            [control,'changed::search-opacity'],[dock,'changed::transparency']].map(([obj,event])=>[obj,obj.connect(event,update)]);
        update();
        window.connect('close-request',()=>{
            for(const [obj,id] of hooks) obj.disconnect(id);
            Gtk.StyleContext.remove_provider_for_display(display,provider);
            return false;
        });

        const desktop=page('Desktop','user-desktop-symbolic');

        const spacesGroup=group(desktop,'Arbeitsflächen','Beim Reduzieren verschiebt GNOME die betroffenen Fenster auf eine verbleibende Arbeitsfläche.');
        const mutter=new Gio.Settings({schema_id:'org.gnome.mutter'});
        const workspacePrefs=new Gio.Settings({schema_id:'org.gnome.desktop.wm.preferences'});
        toggle(spacesGroup,mutter,'dynamic-workspaces','Dynamische Arbeitsflächen','GNOME hält automatisch eine freie Arbeitsfläche bereit. Ausschalten für eine feste Anzahl.');
        const spaceCount=number(spacesGroup,workspacePrefs,'num-workspaces','Feste Anzahl der Arbeitsflächen',1,36);
        mutter.bind('dynamic-workspaces',spaceCount,'visible',Gio.SettingsBindFlags.GET|Gio.SettingsBindFlags.INVERT_BOOLEAN);

        toggle(spacesGroup,mutter,'workspaces-only-on-primary','Arbeitsflächen nur auf dem Hauptmonitor');
        toggle(spacesGroup,control,'monitor-independent','Unabhängige Arbeitsflächen pro Monitor','Ab zwei Monitoren mit mindestens zwei festen Arbeitsflächen. „Nur auf dem Hauptmonitor“ ausschalten. Zuordnung in Mission Control (Super+Alt+M).');

        toggle(spacesGroup,control,'workspace-edge-drag','Fenster am Bildschirmrand verschieben','Fenster 0,6 Sekunden am linken oder rechten Außenrand halten. Zum Andocken vorher loslassen.');

        const devices=group(desktop,'Geräteverwaltung');
        const launchDevices=new Adw.ActionRow({title:'Laufwerke und Speicherplatz',subtitle:'Laufwerkszustand prüfen und externe Geräte sicher entfernen',activatable:true});
        launchDevices.add_suffix(new Gtk.Image({icon_name:'go-next-symbolic'}));
        launchDevices.connect('activated',()=>{
            const tool=Gio.File.new_for_uri(import.meta.url).get_parent().get_child('devices.py');
            Gio.Subprocess.new(['/usr/bin/python3',tool.get_path()],Gio.SubprocessFlags.NONE);
        });
        devices.add(launchDevices);
        const widgets=group(desktop,'Desktop-Widgets','Auf dem Hauptbildschirm hinter den Fenstern. Notizen werden lokal gespeichert und mitgesichert.');
        choice(widgets,control,'widget-side','Bildschirmseite',{left:'Links',right:'Rechts'});
        toggle(widgets,control,'widget-calendar','Kalender','Heute und die nächsten Termine aus GNOME');
        toggle(widgets,control,'widget-weather','Wetter','Verwendet den Standort aus GNOME Wetter');
        toggle(widgets,control,'widget-system','Systemzustand','CPU und Arbeitsspeicher');
        toggle(widgets,control,'widget-notes','Notizen');
        const note=new Adw.EntryRow({title:'Notiz bearbeiten'});
        note.get_delegate().set_max_length(320);
        control.bind('widget-text',note,'text',Gio.SettingsBindFlags.DEFAULT);
        widgets.add(note);
        const tiling=group(desktop,'Fenstermanagement','An den Seiten halbieren, in den Ecken vierteln. Für eine freie Fläche beim Ziehen Umschalt drücken und bis nach dem Loslassen der Maustaste halten.');
        toggle(tiling,control,'window-tiling','Erweitertes Andocken');
        addLicenses(page('Lizenz','text-x-generic-symbolic'),window);
        const updates=group(installation,'Aktualisierungen');
        const updatePath='/usr/share/aphenaris-installer/Installer/updates.py';
        const check=new Adw.ActionRow({title:'Nach Updates suchen',activatable:true,
            subtitle:'Installierte Teilprojekte prüfen und Updates einzeln auswählen.'});
        check.add_suffix(new Gtk.Image({icon_name:'software-update-available-symbolic'}));
        check.connect('activated',()=>{
            if(GLib.file_test(updatePath,GLib.FileTest.IS_REGULAR))
                Gio.Subprocess.new(['/usr/bin/python3',updatePath],Gio.SubprocessFlags.NONE);
            else window.add_toast(new Adw.Toast({title:'Bitte den aktuellen Aphenaris-Installer installieren.'}));
        });
        updates.add(check);
        profiles(desktop,window,this,installation);
        const maintenance=group(installation,'Wartung');
        launch(maintenance,'Installationsstand wiederherstellen','Im Assistenten eine frühere Installation auswählen.',
            'document-revert-symbolic','restore');
        launch(maintenance,'Aphenaris vollständig entfernen','Der Assistent zeigt die betroffenen Pakete vor der Bestätigung.',
            'user-trash-symbolic','remove');
        window.visible_page=installation;
        this.pulsarStartup(window,desktop);
        const saver=group(desktop,'Bildschirmschoner','Raumschiff mit digitaler Borduhr vor der rotierenden Galaxie auf allen Monitoren. GNOME sperrt und verdunkelt den Bildschirm weiterhin wie eingestellt.');
        toggle(saver,control,'saver-enabled','Bei Inaktivität starten');
        const wait=number(saver,control,'saver-minutes','Wartezeit in Minuten',1,120);
        const session=new Gio.Settings({schema_id:'org.gnome.desktop.session'});
        const timing=()=>{
            const idle=session.get_uint('idle-delay');
            wait.subtitle=idle && wait.value*60>=idle
                ? 'GNOME schaltet den Bildschirm vorher oder gleichzeitig ab. Wähle eine kürzere Wartezeit.' : '';
        };
        wait.connect('notify::value',timing);
        session.connect('changed::idle-delay',timing);
        timing();
        const testSaver=new Adw.ActionRow({title:'Vorschau starten',activatable:true,
            subtitle:'12 Sekunden · Mit Mausbewegung oder Tastendruck beenden'});
        testSaver.add_suffix(new Gtk.Image({icon_name:'media-playback-start-symbolic'}));
        testSaver.connect('activated',()=>control.set_string('saver-preview',GLib.uuid_string_random()));
        saver.add(testSaver);
        this.languages(window,desktop);
        const look=group(desktop,'Symbolthema','Gilt auch im Dateimanager. Im Modus Original bleibt das bisherige Thema aktiv.');
        toggle(look,this.getSettings('org.gnome.shell.extensions.aphenaris-dock'),'desktop-icons','Aphenaris-Desktopsymbole','Home-Ordner, Papierkorb, Laufwerke, Ordner und Dateitypen');

        const cursors=group(desktop,'Mauszeiger','Manche Anwendungen übernehmen das Thema erst nach einem Neustart der Anwendung.');
        const current=ui.get_string('cursor-theme');
        const installed=new Set([current]);
        const locations=[GLib.build_filenamev([GLib.get_home_dir(),'.icons']),
            ...[GLib.get_user_data_dir(),...GLib.get_system_data_dirs()].map(dir=>GLib.build_filenamev([dir,'icons']))];
        for (const path of locations) {
            const dir=Gio.File.new_for_path(path);
            if (!dir.query_exists(null)) continue;
            try {
                const entries=dir.enumerate_children('standard::name',Gio.FileQueryInfoFlags.NONE,null);
                let info;
                while ((info=entries.next_file(null))) {
                    const name=info.get_name();
                    if (dir.get_child(name).get_child('cursors').get_child('left_ptr').query_exists(null))
                        installed.add(name);
                }
                entries.close(null);
            } catch (error) { console.warn(error.message); }
        }
        const names=[...installed].sort((a,b)=>a.localeCompare(b,'de'));
        choice(cursors,ui,'cursor-theme','Zeigerthema',Object.fromEntries(names.map(n=>[n,n.replaceAll('-',' ')])));
        number(cursors,ui,'cursor-size','Größe in Pixeln',12,128);
        const dir=GLib.build_filenamev([GLib.get_user_data_dir(),'gnome-shell','extensions','ding@rastersoft.com','schemas']);
        let source=Gio.SettingsSchemaSource.get_default();
        if (GLib.file_test(dir+'/gschemas.compiled',GLib.FileTest.EXISTS))
            source=Gio.SettingsSchemaSource.new_from_directory(dir,source,false);
        const schema=source.lookup('org.gnome.shell.extensions.ding',true);
        if(schema) {
            const ding=new Gio.Settings({settings_schema:schema});
            const icons=group(desktop,'Desktop-Symbole','Benötigt die aktivierte Erweiterung Desktop Icons NG.');
            choice(icons,ding,'icon-size','Symbolgröße',{tiny:'Sehr klein',small:'Klein',standard:'Normal',large:'Groß'});
            toggle(icons,ding,'show-home','Persönlicher Ordner');
            toggle(icons,ding,'show-trash','Papierkorb auf dem Desktop');
            toggle(icons,ding,'show-volumes','Laufwerke');
            toggle(icons,ding,'show-network-volumes','Netzlaufwerke');
        }
    }
}
