// SPDX-License-Identifier: GPL-2.0-or-later
// © 2026 N. Jander
import Adw from 'gi://Adw';
import Gtk from 'gi://Gtk';
import GLib from 'gi://GLib';
import Gio from 'gi://Gio';
import {tr} from './velText.js';

import {DesktopModes,modes} from './desktopModes.js';

export function profiles(page,window,owner,installation) {
    const manager=new DesktopModes(owner);
    const section=new Adw.PreferencesGroup({title:tr('Desktop-Profile'),
        description:tr('Beim Wechsel werden Änderungen im bisherigen Profil gespeichert. Neue Profile übernehmen die Basis von „Mein Desktop“.')});
    page.add(section);
    const select=new Adw.ComboRow({title:tr('Aktives Profil'),use_subtitle:true,use_markup:false});
    section.add(select);
    const sides=['off','left','right'];
    const edge=new Adw.ComboRow({title:tr('Profil-Dock'),subtitle:tr('Am Hauptbildschirm über den schmalen Griff fahren.'),
        model:Gtk.StringList.new([tr('Aus'),tr('Links'),tr('Rechts')]),
        selected:sides.indexOf(manager.control.get_string('profile-edge'))});
    edge.connect('notify::selected',()=>manager.control.set_string('profile-edge',sides[edge.selected]));
    section.add(edge);
    const shortcuts=new Adw.SwitchRow({title:tr('Tastenkombinationen für Profile'),use_markup:false});
    manager.control.bind('profile-shortcuts',shortcuts,'active',Gio.SettingsBindFlags.DEFAULT);
    section.add(shortcuts);
    const editor=new Adw.ExpanderRow({title:tr('Profilnamen ändern'),
        subtitle:tr('Mit Enter bestätigen. Ein leeres Feld stellt den Standardnamen wieder her.')});
    section.add(editor);
    const fields=modes.map(([id,title],i)=>{
        const field=new Adw.EntryRow({title:(i+1)+' · '+title,show_apply_button:true});
        field.get_delegate().set_max_length(32);
        field.connect('apply',()=>{
            if (!manager.rename(id,field.text)) toast(tr('Profilname konnte nicht gespeichert werden.'));
            field.text=manager.title(id);
        });
        editor.add_row(field);
        return field;
    });
    const reset=new Adw.ActionRow({title:tr('Profil auf Vorlage zurücksetzen'),activatable:true});
    reset.add_suffix(new Gtk.Image({icon_name:'edit-undo-symbolic'}));
    section.add(reset);
    function updateMode() {
        select.selected=modes.findIndex(m=>m[0]===manager.current);
        reset.visible=select.selected!==0;
        reset.subtitle=tr('Vorlage')+' · '+modes[select.selected][2];
    }
    function applyMode(id,restore=false) {
        try {
            manager.switchTo(id,restore);
            toast(tr('Profil aktiviert')+' · '+manager.title(id));
        } catch(e) {console.error(e);toast(tr('Profilwechsel fehlgeschlagen.'));}
        updateMode();
    }
    let updatingNames=false;
    function updateNames() {
        updatingNames=true;
        const titles=modes.map(([id])=>manager.title(id));
        select.model=Gtk.StringList.new(titles);
        updateMode();
        shortcuts.subtitle=titles.map((title,i)=>'Super + Alt + '+(i+1)+' · '+title).join('     ');
        fields.forEach((field,i)=>{if (!field.get_delegate().has_focus) field.text=titles[i];});
        updatingNames=false;
    }
    updateNames();
    const namesSignal=manager.control.connect('changed::profile-names',updateNames);
    select.connect('notify::selected',()=>{
        const id=modes[select.selected]?.[0];
        if(!updatingNames && id && id!==manager.current) applyMode(id);
    });
    const signal=manager.control.connect('changed::active-profile',updateMode);
    window.connect('close-request',()=>{manager.control.disconnect(signal);manager.control.disconnect(namesSignal);return false;});
    reset.connect('activated',()=>{
        const [id,,body]=modes[select.selected];
        const title=manager.title(id);
        const dialog=new Adw.AlertDialog({heading_use_markup:false,heading:tr('Profil zurücksetzen?')+' · '+title,body});
        dialog.add_response('cancel',tr('Abbrechen'));
        dialog.add_response('reset',tr('Zurücksetzen'));
        dialog.default_response=dialog.close_response='cancel';
        dialog.set_response_appearance('reset',Adw.ResponseAppearance.DESTRUCTIVE);
        dialog.connect('response',(_,response)=>{
            if (response==='reset' && id===manager.current) applyMode(id,true);
        });
        dialog.present(window);
    });
    const script=Gio.File.new_for_uri(import.meta.url).get_parent().get_child('profiles.py');
    const folder=Gio.File.new_for_path(GLib.get_user_state_dir()+'/aphenaris/profiles');
    const group=new Adw.PreferencesGroup({title:tr('Einstellungen sichern und wiederherstellen'),
        description:tr('Lokale Sicherung mit Desktop, Dock, Orbit, Hintergrundeinstellungen, persönlichen Symbolen, Voyager und Pulsar einschließlich Weckzeiten.')});
    installation.add(group);
    const save=new Adw.ActionRow({title:tr('Sicherung erstellen'),activatable:true});
    save.add_suffix(new Gtk.Image({icon_name:'document-save-symbolic'}));
    group.add(save);
    const list=new Adw.ComboRow({title:tr('Sicherungsstand'),use_subtitle:true});
    group.add(list);
    const restore=new Adw.ActionRow({title:tr('Einstellungen wiederherstellen'),activatable:true});
    restore.add_suffix(new Gtk.Image({icon_name:'document-revert-symbolic'}));
    group.add(restore);
    const open=new Adw.ActionRow({title:tr('Sicherungsordner öffnen'),activatable:true});
    open.add_suffix(new Gtk.Image({icon_name:'folder-open-symbolic'}));
    group.add(open);
    const toast=title=>window.add_toast(new Adw.Toast({title}));
    let names=[];
    function refresh() {
        names=[];
        try {
            if(folder.query_exists(null)) {
                const dir=folder.enumerate_children('standard::name',0,null);
                let f;
                while((f=dir.next_file(null))) {
                    const n=f.get_name();
                    if(/^\d{4}-\d\d-\d\d_\d\d-\d\d-\d\d-\d{6}-[a-f0-9]{8}\.json$/.test(n)) names.push(n);
                }
                dir.close(null);
            }
        } catch(e) {console.error(e);toast(tr('Sicherungsordner nicht lesbar.'));}
        names.sort().reverse();
        list.model=Gtk.StringList.new(names.map(n=>n.slice(0,10)+'   '+n.slice(11,19).replaceAll('-',':')+'.'+n.slice(20,23)));
        list.selected=0;
        list.sensitive=restore.sensitive=names.length>0;
        open.sensitive=folder.query_exists(null);
    }
    function run(id) {
        group.sensitive=false;
        try {
            const args=id?['--restore',id]:['--backup'];
            const proc=Gio.Subprocess.new(['/usr/bin/python3',script.get_path(),...args],Gio.SubprocessFlags.STDOUT_SILENCE);
            proc.wait_check_async(null,(p,r)=>{
                try {
                    p.wait_check_finish(r);
                    if(id) {const done=new Adw.AlertDialog({heading:tr('Einstellungen wiederhergestellt'),
                        body:tr('Bitte abmelden und erneut anmelden, damit alle Änderungen wirksam werden.'),
                        }); done.add_response('ok','OK'); done.present(window);}
                    else toast(tr('Sicherung erstellt.'));
                } catch(e) {console.error(e);toast(tr('Vorgang fehlgeschlagen. Bitte Sicherung und Zugriffsrechte prüfen.'));}
                group.sensitive=true;
                refresh();
            });
        } catch(e) {group.sensitive=true; console.error(e);toast(tr('Vorgang fehlgeschlagen. Bitte Sicherung und Zugriffsrechte prüfen.'));}
    }
    save.connect('activated',()=>run(null));
    open.connect('activated',()=>Gtk.FileLauncher.new(folder).launch(window,null,null));
    restore.connect('activated',()=>{
        const id=names[list.selected];
        if(!id) return;
        const dialog=new Adw.AlertDialog({heading:tr('Einstellungen wiederherstellen?'),
            body:list.selected_item.string+'\n\n'+tr('Bitte Voyager und Pulsar vorher beenden. Der aktuelle Stand wird automatisch gesichert und anschließend ersetzt. Nur eigene, vertrauenswürdige Sicherungen verwenden.')});
        dialog.add_response('cancel',tr('Abbrechen'));
        dialog.add_response('restore',tr('Einstellungen wiederherstellen'));
        dialog.default_response=dialog.close_response='cancel';
        dialog.set_response_appearance('restore',Adw.ResponseAppearance.DESTRUCTIVE);
        dialog.connect('response',(_,response)=>{if(response==='restore') run(id);});
        dialog.present(window);
    });
    refresh();
}
