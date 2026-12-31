"""Read-only viewer for kernel messages from a single boot."""
from vel_text import tr
import json
import subprocess
import threading
import gi
gi.require_version('Gtk','4.0')
gi.require_version('Adw','1')
from gi.repository import Adw, Gtk, GLib

APP='local.aphenaris.KernelLog'
LEVELS=[tr('Notfall'),tr('Alarm'),tr('Kritisch'),tr('Fehler'),tr('Warnung'),tr('Hinweis'),'Info','Debug']

def parse(data):
    rows=[]
    for line in data.splitlines():
        obj=json.loads(line)
        level=int(obj.get('PRIORITY',6))
        msg=obj.get('MESSAGE','')
        if isinstance(msg,list):
            msg=bytes(msg).decode('utf8','replace')
        seconds=int(obj['__MONOTONIC_TIMESTAMP'])/1e6
        rows.append((level,f'{seconds:10.3f} s  {LEVELS[level]:8}  '+msg.replace('\0','�')))
    return rows

def select(rows,mode,query):
    query=query.casefold().strip()
    return [text for level,text in rows if (level<=4,level<=3,level==4,True)[mode]
            and query in text.casefold()]

def read(boot,admin):
    args=['/usr/bin/journalctl','--no-pager','--quiet','--boot='+str(-boot),
          '--output=json','--all','--output-fields=PRIORITY,MESSAGE','_TRANSPORT=kernel']
    if admin:
        args.insert(0,'/usr/bin/pkexec')
    result=subprocess.run(args,capture_output=True,timeout=90)
    if result.returncode in (126,127) and admin:
        raise ValueError(tr('Freigabe abgebrochen oder nicht verfügbar.'))
    if result.returncode:
        raise ValueError(tr('Das Journal für diesen Start ist nicht verfügbar.'))
    return parse(result.stdout)

class Viewer(Adw.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title=tr('Kernelstartprotokoll'),default_width=950,default_height=610)
        self.rows=[]
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=10)
        self.set_content(box)
        header=Adw.HeaderBar()
        box.append(header)
        self.boot=Gtk.DropDown.new_from_strings([tr('Aktueller Start'),tr('Vorheriger Start')])
        header.pack_start(self.boot)
        self.refresh=Gtk.Button(label=tr('Neu laden'))
        header.pack_end(self.refresh)
        bar=Gtk.Box(spacing=10,margin_start=14,margin_end=14)
        box.append(bar)
        self.search=Gtk.SearchEntry(placeholder_text=tr('Protokoll durchsuchen, z. B. nvme oder 05:00.0'),hexpand=True)
        bar.append(self.search)
        self.mode=Gtk.DropDown.new_from_strings([tr('Fehler und Warnungen'),tr('Fehler und schwerwiegender'),tr('Nur Warnungen'),tr('Alle Meldungen')])
        bar.append(self.mode)
        self.status=Gtk.Label(xalign=0,margin_start=16,margin_end=16,wrap=True)
        box.append(self.status)
        self.unlock=Gtk.Button(label=tr('Einmalig mit Administratorrechten lesen'),halign=Gtk.Align.CENTER,visible=False)
        box.append(self.unlock)
        self.text=Gtk.TextView(editable=False,monospace=True,wrap_mode=Gtk.WrapMode.WORD_CHAR,
                               left_margin=14,right_margin=14,top_margin=10,pixels_below_lines=6)
        box.append(Gtk.ScrolledWindow(child=self.text,vexpand=True))
        self.search.connect('search-changed',self.render)
        self.mode.connect('notify::selected',self.render)
        self.boot.connect('notify::selected',lambda *_:self.load())
        self.refresh.connect('clicked',lambda *_:self.load())
        self.unlock.connect('clicked',lambda *_:self.load(True))
        self.load()

    def load(self,admin=False):
        self.rows=[]
        self.text.get_buffer().set_text('')
        self.status.set_text(tr('Kernelmeldungen werden gelesen …'))
        self.unlock.set_visible(False)
        self.boot.set_sensitive(False)
        self.refresh.set_sensitive(False)
        boot=self.boot.get_selected()
        def worker():
            try:
                rows=read(boot,admin)
                error=tr('Keine lesbaren Kernelmeldungen. Das Journal fehlt oder der Zugriff ist eingeschränkt.')
            except (OSError,ValueError,TypeError,IndexError,KeyError,subprocess.TimeoutExpired) as exc:
                rows=[]
                error=str(exc)
            GLib.idle_add(self.finished,rows,error)
        threading.Thread(target=worker,daemon=True).start()

    def finished(self,rows,error):
        self.boot.set_sensitive(True)
        self.refresh.set_sensitive(True)
        self.rows=rows
        self.unlock.set_visible(not rows)
        if rows:
            self.render()
        else:
            self.status.set_text(error)

    def render(self,*_):
        if not self.rows:
            return
        lines=select(self.rows,self.mode.get_selected(),self.search.get_text())
        self.status.set_text(tr('{shown} von {total} Meldungen · Zeit seit dem Systemstart').format(shown=len(lines),total=len(self.rows)))
        self.text.get_buffer().set_text('\n'.join(lines) or tr('Keine Treffer für diesen Filter.'))

def activate(app):
    (app.get_active_window() or Viewer(app)).present()

if __name__=='__main__':
    GLib.set_prgname(APP)
    GLib.set_application_name(tr('Kernelstartprotokoll'))
    app=Adw.Application(application_id=APP)
    app.connect('activate',activate)
    app.run()
