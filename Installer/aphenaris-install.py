#!/usr/bin/python3
from vel_text import tr, language
from pathlib import Path
import os, shutil, subprocess, threading
import setup_user as setup
import system_parts as parts
import remove
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw, Gtk, GLib, Gio

ROOT=Path(__file__).resolve().parents[1]
def check():
    if os.getuid()==0:
        return tr('Bitte im normalen Benutzerkonto starten.')
    if GLib.get_os_info('ID')!='debian' or GLib.get_os_info('VERSION_ID')!='13':
        return tr('Diese Ausgabe ist für Debian 13 vorgesehen.')
    for program in ('gnome-shell','gnome-extensions','dpkg-deb','glib-compile-schemas','python3'):
        if not shutil.which(program):
            return tr('Fehlendes Programm ')+program
    return setup.compatibility()

class Wizard(Adw.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title=tr('Aphenaris einrichten'),default_width=610,default_height=690)
        self.stage=0
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(box)
        header=Adw.HeaderBar()
        help_button=Gtk.Button(label=tr('Hilfe'))
        help_button.connect('clicked',self.open_help)
        header.pack_start(help_button)
        box.append(header)
        shortcut=Gtk.ShortcutController()
        shortcut.add_shortcut(Gtk.Shortcut.new(Gtk.ShortcutTrigger.parse_string('F1'),Gtk.CallbackAction.new(self.open_help)))
        self.add_controller(shortcut)
        body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=16,margin_start=26,margin_end=26,margin_bottom=24)
        box.append(Gtk.ScrolledWindow(child=body,vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER))
        body.append(Gtk.Image.new_from_file(str(ROOT/'Control/src/panel-logo.svg')))
        body.get_last_child().set_pixel_size(68)
        self.title_text=Gtk.Label(label=tr('Aphenaris für Debian 13'))
        self.title_text.add_css_class('title-1')
        body.append(self.title_text)
        self.details=Gtk.Label(wrap=True,xalign=0,max_width_chars=58,selectable=True)
        body.append(self.details)
        self.backups=[p.name for p in reversed(remove.snapshots())]
        self.remove_index=2+len(self.backups)
        self.action=Gtk.DropDown.new_from_strings([tr('Desktop aktualisieren') if setup.EXT.exists() else tr('Desktop installieren'),tr('Systempakete für alle Benutzer')]+
            [tr('Wiederherstellen · ')+n[:10]+' '+n[11:19].replace('-',':')+' · '+n[20:24] for n in self.backups]+[tr('Aphenaris vollständig entfernen')])
        body.append(self.action)
        self.group=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.group.add_css_class('boxed-list')
        body.append(self.group)
        def switch(title,active):
            item=Adw.SwitchRow(title=title,active=active)
            self.group.append(item)
            return item
        self.switches={}
        old=setup.settings(setup.SCHEMA) if (setup.EXT/'schemas/gschemas.compiled').exists() else None
        for key,label in zip(setup.MODULES,['Dock',tr('Obere Leiste'),tr('Orbit-Suche'),tr('Hintergrundverwaltung')]):
            self.switches[key]=switch(label,old[key] if old else True)
        self.ding=switch(tr('Desktop-Symbole'),setup.ding_default())
        self.ding.set_subtitle(tr('Dateien, Ordner und Verknüpfungen mit Desktop Icons NG anzeigen.'))
        self.style=switch(tr('Dunkles Fensterdesign bei Ersteinrichtung'),not (setup.WINDOWS['windows']/'original.json').exists())
        self.cursor=switch(tr('Mauszeiger Aphenaris Cyan'),False)
        self.system_group=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        self.system_group.add_css_class('boxed-list')
        body.append(self.system_group)
        self.packages={}
        for key,(title,*_) in parts.PARTS.items():
            label,available=parts.status(key)
            item=Adw.SwitchRow(title=title,subtitle=label,sensitive=available)
            self.system_group.append(item)
            self.packages[key]=item
            item.connect('notify::active',lambda *_:self.intro())
        self.make_default=Adw.SwitchRow(title=tr('Voyager als Standard-Dateimanager für Ordner verwenden?'),
            subtitle=tr('Nur für dieses Benutzerkonto. Ausgeschaltet bleibt die bisherige Zuordnung erhalten.'))
        self.system_group.append(self.make_default)
        self.make_default.connect('notify::active',lambda *_:self.intro())
        self.action.connect('notify::selected',lambda *_: self.intro())
        row=Gtk.Box(spacing=10,margin_start=22)
        notice=Gtk.Label(label='© 2026 N. Jander',hexpand=True,xalign=0)
        notice.add_css_class('dim-label')
        notice.add_css_class('caption')
        row.append(notice)
        row.set_margin_end(22)
        row.set_margin_bottom(16)
        box.append(row)
        self.back=Gtk.Button(label=tr('Abbrechen'))
        self.next=Gtk.Button(label=tr('Weiter'))
        self.next.add_css_class('suggested-action')
        row.append(self.back)
        row.append(self.next)
        self.next.connect('clicked',self.advance)
        self.back.connect('clicked',self.cancel)
        self.connect('close-request',lambda *_: self.stage==2)
        self.intro()
        if not setup.EXT.exists() and not self.backups and not check():
            self.stage=-1
            self.title_text.set_text(tr('Willkommen bei Aphenaris'))
            self.details.set_text(tr('Wähle zuerst ein Startprofil. Im nächsten Schritt kannst du jede Komponente einzeln anpassen. Erst nach deiner Bestätigung wird installiert.'))
            self.action.set_visible(False)
            self.group.set_visible(False)
            self.welcome=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
            self.welcome.add_css_class('boxed-list')
            body.append(self.welcome)
            self.minimal=Adw.SwitchRow(title=tr('Kompakter Desktop'),subtitle=tr('Nur Dock und obere Leiste vorauswählen.'))
            self.welcome.append(self.minimal)
            self.welcome.append(Adw.ActionRow(title=tr('Lesbarkeit und Kontrast'),subtitle=tr('Nach der Einrichtung unter Control → Design anpassen.')))
            self.welcome.append(Adw.ActionRow(title=tr('Sicherung und Rückkehr'),subtitle=tr('Vor Änderungen wird dein bisheriger Desktop gesichert. F1 öffnet die Hilfe.')))
            self.next.grab_focus()

    def open_help(self,*args):
        path=ROOT/'Docs'/f'help-{language}.html'
        if not path.is_file():
            path=ROOT/'Docs/help-en.html'
        try:
            Gio.AppInfo.launch_default_for_uri(path.as_uri(),None)
        except GLib.Error:
            self.details.set_text(str(path))
        return True

    def intro(self):
        self.stage=0
        self.system_group.set_visible(self.action.get_selected()==1)
        self.system_group.set_sensitive(True)
        self.group.set_sensitive(True)
        self.action.set_sensitive(True)
        self.group.set_visible(self.action.get_selected()==0)
        self.back.set_label(tr('Abbrechen'))
        self.next.set_label(tr('Weiter'))
        self.next.remove_css_class('destructive-action')
        self.next.add_css_class('suggested-action')
        error=check()
        self.next.set_sensitive(not error)
        if self.action.get_selected()==1:
            available=self.packages['voyager'].get_active() or remove.desktop_app(remove.VOYAGER_ID) is not None
            self.make_default.set_sensitive(available)
            self.next.set_sensitive(not error and (any(v.get_active() for v in self.packages.values()) or (available and self.make_default.get_active())))
            if available and self.make_default.get_active() and not any(v.get_active() for v in self.packages.values()):
                self.details.set_text(tr('Nur die Ordnerzuordnung dieses Kontos wird geändert.'))
                return
            self.details.set_text(error or tr('Diese Pakete gelten für alle Benutzer und benötigen Administratorrechte. Die Sicherung des Benutzerprofils umfasst sie nicht. Es erfolgt kein automatischer Neustart.'))
            return
        if self.action.get_selected()==self.remove_index:
            self.details.set_text(error or tr('Entfernt Aphenaris aus diesem Konto einschließlich generierten Symbolen, Cache und Installationssicherungen. Persönliche Dateien sowie Profil- und Symbolsicherungen bleiben erhalten. Weiter zeigt die Paketliste.'))
            return
        self.details.set_text(error or (tr('Die Sicherung ersetzt die damals erfassten Dateien und Einstellungen. Der aktuelle Stand wird vorher gesichert.') if self.action.get_selected() else tr('Wähle die aktiven Desktop-Funktionen. Control und die zugehörigen Anwendungen werden immer eingerichtet.')))

    def cancel(self,*_):
        if self.stage==1:
            self.intro()
        elif self.stage!=2:
            self.close()

    def advance(self,*_):
        if self.stage==-1:
            if self.minimal.get_active():
                for key,widget in self.switches.items():
                    widget.set_active(key in ('dock','panel'))
                for widget in (self.ding,self.cursor,self.style):
                    widget.set_active(False)
            self.welcome.set_visible(False)
            self.title_text.set_text(tr('Aphenaris für Debian 13'))
            self.action.set_visible(True)
            self.intro()
            return
        if self.stage==0:
            self.stage=1
            self.group.set_sensitive(False)
            self.action.set_sensitive(False)
            self.back.set_label(tr('Zurück'))
            index=self.action.get_selected()
            self.command=['/usr/bin/python3',str(ROOT/'Installer/setup_user.py')]
            if index==self.remove_index:
                packages=remove.packages()
                self.command+=['--remove',*packages]
                self.next.remove_css_class('suggested-action')
                self.next.add_css_class('destructive-action')
                self.next.set_label(tr('Endgültig entfernen'))
                self.details.set_text(tr('Die Installationssicherungen werden gelöscht. Profil- und Symbolsicherungen bleiben erhalten. DING bleibt ohne Installationsnachweis erhalten. Diese Pakete werden für alle Konten entfernt: ')+', '.join(packages))
                return
            if index==1:
                selected=[k for k,v in self.packages.items() if v.get_active()]
                self.change_default=self.make_default.get_sensitive() and self.make_default.get_active()
                if not selected and self.change_default:
                    self.command=[]
                    self.system_group.set_sensitive(False)
                    self.next.set_label(tr('Übernehmen'))
                    self.details.set_text(tr('Voyager öffnet künftig Ordner in diesem Konto.'))
                    return
                try:
                    self.command=parts.command(selected)
                except ValueError as exc:
                    self.command=None
                    self.intro()
                    self.details.set_text(str(exc))
                    return
                self.system_group.set_sensitive(False)
                self.next.set_label(tr('Systempakete installieren'))
                note=tr('Die ausgewählten Pakete und nötige Abhängigkeiten werden systemweit installiert.')
                if self.change_default:
                    note+=' '+tr('Voyager öffnet künftig Ordner in diesem Konto.')
                elif 'voyager' in selected:
                    note+=tr(' Der Standard-Dateimanager bleibt unverändert.')
                if 'boot' in selected:
                    note+=tr(' Das Bootpaket sichert die Startkonfiguration und erstellt GRUB-Konfiguration und initramfs neu.')
                if 'gdm' in selected:
                    note+=tr(' Das Anmeldedesign und die Benutzerbilder ändern sich für alle Konten.')
                self.details.set_text(note+tr(' Bitte bestätige anschließend die Administratorabfrage.'))
                return
            if index:
                self.command+=['--restore',self.backups[index-2]]
                self.next.set_label(tr('Wiederherstellen'))
                intro=tr('Die ausgewählte Sicherung ersetzt die enthaltenen Dateien und Einstellungen im Benutzerkonto.')
            else:
                self.command+=['--modules']+[k for k,v in self.switches.items() if v.get_active()]
                self.command.append('--ding' if self.ding.get_active() else '--no-ding')
                if self.style.get_active():
                    self.command.append('--windows')
                if self.cursor.get_active():
                    self.command.append('--cursor')
                self.next.set_label(tr('Aktualisieren') if setup.EXT.exists() else tr('Installieren'))
                intro=tr('Die Erweiterung wird aktiviert. Abgewählte Desktop-Funktionen werden deaktiviert. Abgewählte Designs bleiben unverändert.')
                if self.ding.get_active() and not setup.ding_present():
                    intro+=' '+tr('APT installiert Desktop Icons NG für alle Benutzer. Bestätige die Administratorabfrage. Die Aktivierung gilt für dein Konto.')
            self.details.set_text(intro+tr(' Vorher wird eine Sicherung angelegt. Anmeldung und Bootmenü bleiben unverändert.'))
        elif self.stage==1:
            self.stage=2
            self.back.set_sensitive(False)
            self.next.set_sensitive(False)
            self.details.set_text(tr('Aphenaris wird entfernt …') if self.action.get_selected()==self.remove_index else tr('Systempakete werden installiert …') if self.action.get_selected()==1 else tr('Sicherung und Einrichtung laufen …'))
            if not self.command:
                self.finish(0,'')
                return
            command=self.command
            threading.Thread(target=self.run_install,args=(command,),daemon=True).start()
        elif self.stage==3:
            self.close()

    def run_install(self,command):
        try:
            fresh=[]
            for key,mark in [('voyager',remove.VOYAGER_MARK),('pulsar',remove.PULSAR_MARK),('monitor',remove.MONITOR_MARK)]:
                name=parts.PARTS[key][1]
                if str(parts.archive(key)) in command and subprocess.run(
                        ['dpkg-query','-W',name],capture_output=True).returncode==1:
                    fresh.append((mark,name))
            p=subprocess.run(command,cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
            if fresh and p.returncode==0:
                setup.BACKUPS.mkdir(parents=True,exist_ok=True)
                for mark,name in fresh:
                    if not mark.is_symlink():
                        mark.write_text(name)
            GLib.idle_add(self.finish,p.returncode,p.stdout[-600:])
        except OSError as exc:
            GLib.idle_add(self.finish,1,str(exc))

    def finish(self,code,output):
        self.stage=3
        if not code and self.action.get_selected()==1 and self.change_default:
            try:
                remove.use_voyager()
            except (OSError,GLib.Error) as exc:
                code,output=1,str(exc)
            else:
                if not self.command:
                    self.title_text.set_text(tr('Standard-Dateimanager eingerichtet'))
                    self.details.set_text(tr('Voyager öffnet künftig Ordner in diesem Konto.'))
                    self.back.set_visible(False)
                    self.next.set_label(tr('Schließen'))
                    self.next.set_sensitive(True)
                    return
        if self.action.get_selected()==self.remove_index:
            self.title_text.set_text(tr('Entfernung unvollständig') if code else tr('Aphenaris entfernt'))
            self.details.set_text(output if code else tr('Bitte starte den Rechner neu.'))
            self.back.set_visible(False)
            self.next.remove_css_class('destructive-action')
            self.next.set_label(tr('Schließen'))
            self.next.set_sensitive(True)
            return
        if self.action.get_selected()==1:
            self.title_text.set_text(tr('Systeminstallation unvollständig') if code else tr('Systempakete installiert'))
            self.details.set_text((tr('Administratorfreigabe abgebrochen oder nicht verfügbar.') if code in (126,127) else output or tr('Bitte die Paketverwaltung prüfen.')) if code else tr('Die Änderungen werden bei der nächsten Anmeldung bzw. beim nächsten Start sichtbar.'))
            self.back.set_visible(False)
            self.next.set_label(tr('Schließen'))
            self.next.set_sensitive(True)
            return
        self.title_text.set_text(tr('Installation unvollständig') if code else tr('Wiederherstellung abgeschlossen') if self.action.get_selected() else tr('Aphenaris ist eingerichtet'))
        self.details.set_text((tr('Bitte prüfe die folgenden Meldungen.\n')+output) if code else tr('Bitte melde dich erneut an. Deine Sicherungen findest du unter ')+str(setup.BACKUPS)+'')
        self.back.set_visible(False)
        self.next.set_label(tr('Schließen'))
        self.next.set_sensitive(True)

if __name__=='__main__':
    app=Adw.Application(application_id='local.aphenaris.Installer')
    app.connect('activate',lambda a:(a.get_active_window() or Wizard(a)).present())
    app.run()
