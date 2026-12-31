#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
import subprocess,threading,tempfile,os
from pathlib import Path
from vel_text import tr
import update_core as core
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw,Gtk,GLib

def next_steps(chosen):
    if Path('/run/reboot-required').exists():
        return tr('Das System meldet einen erforderlichen Neustart. Speichere deine Arbeit und starte den Rechner neu.')
    hints=[]
    if 'aphenaris-installer' in chosen:
        hints.append(tr('Bitte ab- und wieder anmelden, um den aktualisierten Desktop zu laden.'))
    if 'aphenaris-boot' in chosen:
        hints.append(tr('Änderungen am Systemstart werden beim nächsten Neustart wirksam.'))
    if 'aphenaris-gdm' in chosen:
        hints.append(tr('Das neue Anmeldedesign wird beim nächsten Start des Anmeldedienstes geladen.'))
    if chosen & {'aphenaris-monitor','aphenaris-voyager','weckpilot-qt6'}:
        hints.append(tr('Bitte schließe die aktualisierten Programme und öffne sie erneut.'))
    return '\n\n'.join(hints)

class Window(Adw.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title=tr('Aphenaris aktualisieren'),default_width=620,default_height=565)
        self.temp=None
        self.busy=False
        content=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14,margin_bottom=18)
        self.set_content(content)
        content.append(Adw.HeaderBar())
        self.status=Gtk.Label(wrap=True,xalign=0,margin_start=20,margin_end=20,selectable=True)
        progress=Gtk.Box(spacing=8,margin_start=20)
        self.spinner=Gtk.Spinner()
        progress.append(self.spinner)
        progress.append(self.status)
        content.append(progress)
        self.rows=Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE,css_classes=['boxed-list'],valign=Gtk.Align.START)
        content.append(Gtk.ScrolledWindow(child=self.rows,vexpand=True,margin_start=20,margin_end=20,hscrollbar_policy=Gtk.PolicyType.NEVER))
        content.append(Gtk.Label(label=tr('Nur ausgewählte Updates werden installiert. Anmeldung und Bootdesign gelten für alle Konten. Ein Bootupdate erstellt GRUB und initramfs neu.'),xalign=0,wrap=True,margin_start=20,margin_end=20))
        bar=Gtk.Box(spacing=12,halign=Gtk.Align.END,margin_end=20)
        content.append(bar)
        self.check=Gtk.Button(label=tr('Erneut prüfen'))
        self.apply=Gtk.Button(label=tr('Herunterladen und installieren'),css_classes=['suggested-action'],sensitive=False)
        bar.append(self.check)
        bar.append(self.apply)
        self.check.connect('clicked',self.scan)
        self.apply.connect('clicked',self.install)
        self.connect('close-request',self.close_request)
        self.scan()

    def close_request(self,*_):
        if self.busy and not self.checking:return True
        self.closed=True
        if not self.busy and self.temp:self.temp.cleanup()
        return False

    def task(self,worker,success,checking):
        self.spinner.start()
        self.busy=True
        self.closed=False
        self.checking=checking
        for widget in (self.rows,self.apply,self.check):widget.set_sensitive(False)
        def finish(result,error):
            self.spinner.stop()
            self.busy=False
            if self.closed:
                if self.temp:self.temp.cleanup()
                return False
            self.check.set_sensitive(True)
            if error:
                self.status.set_text(error)
            else:
                success(result)
            return False
        def run():
            try:
                result=worker()
            except Exception as exc:
                msg=tr('Prüfung fehlgeschlagen. Für das private Repository ist die Anmeldung mit gh auth login erforderlich. Verbindung und Signatur prüfen.') if checking else tr('Aktualisierung nicht abgeschlossen. Paketstand erneut prüfen.')
                if isinstance(exc,subprocess.CalledProcessError) and exc.output:
                    if 'APHENARIS_RECOVERY_FAILED' in str(exc.output):
                        msg=tr('Automatische Wiederherstellung fehlgeschlagen. Sicherung in /var/backups prüfen.')
                    elif 'APHENARIS_RECOVERED' in str(exc.output):
                        msg=tr('Update fehlgeschlagen. Vorherige Paketversionen wiederhergestellt.')
                    else:
                        msg+='\n'+str(exc.output)[-460:]
                GLib.idle_add(finish,None,msg)
            else:
                GLib.idle_add(finish,result,None)
        threading.Thread(target=run,daemon=checking).start()

    def scan(self,*_):
        self.rows.remove_all()
        self.buttons={}
        if self.temp:self.temp.cleanup()
        self.temp=tempfile.TemporaryDirectory(prefix='aphenaris-')
        self.status.set_text(tr('Suche auf GitHub nach signierten Updates …'))
        def read():
            self.release=core.Release(self.temp.name)
            core.publish_count(self.release.packages)
            return [(d,core.installed(d['name'])) for d in self.release.packages]
        self.task(read,self.show_items,True)

    def show_items(self,items):
        self.rows.set_sensitive(True)
        for item,old in items:
            if not old:continue
            name=item['name']
            newer=core.newer(item['version'],old) and item['arch'] in ('all',core.output('/usr/bin/dpkg','--print-architecture'))
            info=old+' → '+item['version']+'   ·   %.1f MB'%(item['size']/1048576) if newer else old+'   ·   '+tr('Aktuell')
            row=Adw.ActionRow(title=core.NAMES[name],subtitle=info)
            if newer:
                button=Gtk.CheckButton(valign=Gtk.Align.CENTER)
                row.add_prefix(button)
                row.set_activatable_widget(button)
                self.buttons[name]=button
                button.connect('toggled',lambda *_:self.apply.set_sensitive(any(b.get_active() for b in self.buttons.values())))
            self.rows.append(row)
        self.status.set_text(tr('Verfügbare Updates auswählen') if self.buttons else tr('Alle erkannten Pakete sind aktuell.'))

    def install(self,*_):
        chosen={name for name,b in self.buttons.items() if b.get_active()}
        if not chosen:return
        self.status.set_text(tr('Lade Pakete, prüfe Signaturen und simuliere die Installation …'))
        def run():
            paths=self.release.prepare(chosen)
            subprocess.run(core.apt_command(paths,True),check=True,stdout=subprocess.PIPE,
                           stderr=subprocess.STDOUT,text=True,errors='replace',cwd='/')
            GLib.idle_add(self.status.set_text,tr('Installiere Updates … Bitte bestätige gegebenenfalls die Systemabfrage.'))
            core.send_update(self.release.folder,paths)
            core.publish_count(self.release.packages)
            if 'aphenaris-installer' in chosen:
                GLib.idle_add(self.status.set_text,tr('Aktualisiere das Desktop-Profil …'))
                subprocess.run(['/usr/bin/python3',str(core.ROOT/'setup_user.py'),'--refresh-profile'],
                               check=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace')
        def done(_):
            self.rows.remove_all()
            self.temp.cleanup()
            title=tr('Aktualisierung erfolgreich abgeschlossen')
            hints=next_steps(chosen)
            self.status.set_text(title+'\n\n'+hints)
            packages='\n'.join('✓ '+core.NAMES[name] for name in sorted(chosen))
            dialog=Adw.AlertDialog(heading=title,body=packages+'\n\n'+hints)
            dialog.add_response('ok',tr('Fertig'))
            dialog.set_default_response('ok')
            dialog.set_close_response('ok')
            dialog.present(self)
        self.task(run,done,False)

if __name__=='__main__':
    if not os.getuid():raise SystemExit(1)
    app=Adw.Application(application_id='local.aphenaris.Updates')
    app.connect('activate',lambda a:(a.get_active_window() or Window(a)).present())
    app.run(None)
