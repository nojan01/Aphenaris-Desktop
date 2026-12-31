# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import threading
import stat
from datetime import datetime
from gi.repository import Gtk, GLib, Pango
from foldersync import Plan, Cancelled, Changed


def label(text):
    return Gtk.Label(label=text, xalign=0, hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE,
                     tooltip_text=text, max_width_chars=62)


class SyncDialog(Gtk.Window):
    def __init__(self, owner, paths, translate):
        _ = self.tr = translate
        super().__init__(transient_for=owner, modal=False, destroy_with_parent=True, title=_('Ordner synchronisieren'),
                         default_width=820, default_height=550)
        # Mutter attaches modal transients to the parent. Keep stacking, but
        # block concurrent commands locally so the title bar moves independently.
        self.set_titlebar(Gtk.HeaderBar())
        self.owner = owner
        self.stop = threading.Event()
        self.page = self.done = 0
        self.entries = []
        self.paths = paths
        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        for edge in ('start','end','top','bottom'):
            getattr(main,'set_margin_'+edge)(16)
        self.set_child(main)
        for prefix, path in zip((_('Links'), _('Rechts')), paths):
            main.append(label(prefix+'   '+GLib.filename_display_name(path)))
        main.append(Gtk.Label(label=_('1 · Synchronisationsrichtung'),xalign=0))
        self.mode = Gtk.DropDown.new_from_strings([_('Beidseitig ergänzen'), _('Nur links → rechts'),
                                                  _('Nur rechts → links'), _('Nichts auswählen')])
        self.mode.connect('notify::selected', self.defaults)
        main.append(self.mode)
        main.append(Gtk.Label(label=_('2 · Vergleichsmethode'),xalign=0))
        self.method = Gtk.DropDown.new_from_strings([
            _('Schnellvergleich – Name, Größe und Änderungsdatum'),
            _('Inhaltsvergleich – Dateien vollständig lesen')])
        self.method.set_selected(0)
        self.method.connect('notify::selected', self.reset_preview)
        main.append(self.method)
        main.append(Gtk.Label(label=_('Alle Unterordner einschließlich versteckter Dateien. Keine Löschungen. Bei Konflikten die Kopierrichtung wählen.'),wrap=True,xalign=0))
        self.compare_button = Gtk.Button(label=_('Vergleich starten'),css_classes=['suggested-action'])
        self.compare_button.connect('clicked',self.begin_compare)
        main.append(self.compare_button)
        self.progress = Gtk.ProgressBar(visible=False,show_text=True)
        self.current = label('')
        self.current.set_visible(False)
        main.append(self.progress)
        main.append(self.current)
        self.rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.scroll = Gtk.ScrolledWindow(child=self.rows, vexpand=True, min_content_height=180)
        main.append(self.scroll)
        self.status = Gtk.Label(xalign=0,wrap=True,selectable=True,max_width_chars=90)
        main.append(self.status)
        bar = Gtk.Box(spacing=8)
        main.append(bar)
        self.prev = Gtk.Button(label='‹',tooltip_text=_('Zurück'))
        self.next = Gtk.Button(label='›',tooltip_text=_('Weiter'))
        self.prev.connect('clicked',lambda *_: self.render(self.page-1))
        self.next.connect('clicked',lambda *_: self.render(self.page+1))
        bar.append(self.prev)
        self.pages = Gtk.Label()
        bar.append(self.pages)
        bar.append(self.next)
        bar.append(Gtk.Box(hexpand=True))
        self.cancel = Gtk.Button(label=_('Abbrechen'))
        self.cancel.connect('clicked',lambda *_: self.close())
        bar.append(self.cancel)
        self.start = Gtk.Button(label=_('Synchronisation starten'),css_classes=['suggested-action'])
        self.start.connect('clicked',self.confirm)
        bar.append(self.start)
        self.connect('close-request', self.closing)
        self.running = False
        self.reset_preview()
        owner.set_sensitive(False)
        self.present()

    def reset_preview(self,*args):
        self.entries = []
        self.plan = None
        self.scroll.set_visible(False)
        for widget in (self.prev,self.next,self.pages,self.start):
            widget.set_visible(False)
        self.cancel.set_label(self.tr('Schließen'))
        self.status.set_text(self.tr('Erst vergleichen, dann die Änderungen prüfen. Es wird noch nichts kopiert.'))

    def begin_compare(self,*args):
        if self.running:
            return
        self.reset_preview()
        self.quick = self.method.get_selected()==0
        self.syncing = False
        self.done = 0
        self.run(self.compare, self.tr('Vergleiche Dateinamen, Größen und Änderungszeiten …')
                 if self.quick else self.tr('Vergleiche Dateiinhalte …'))

    def report(self,count,path):
        # The worker only publishes an immutable snapshot. GTK samples it on the main thread.
        self.snapshot = (count,path)

    def update_progress(self):
        count,path = self.snapshot
        if self.syncing:
            self.progress.set_fraction(count/self.total)
            self.progress.set_text(f'{count} / {self.total}')
        else:
            self.progress.pulse()
            self.progress.set_text(self.tr('Geprüfte Dateien')+'  '+str(count))
        text = GLib.filename_display_name(str(path)) if path is not None else ''
        self.current.set_text(text)
        self.current.set_tooltip_text(text)
        return True

    def closing(self,*args):
        if self.running:
            self.stop.set()
            self.status.set_text(self.tr('Wird abgebrochen …'))
            return True
        self.owner.set_sensitive(True)
        return False

    def compare(self):
        self.plan = Plan(*self.paths,self.stop)
        self.entries = self.plan.scan(quick=self.quick,progress=self.report)

    def run(self, action, message):
        self.stop.clear()
        self.report(0,None)
        self.running = self.owner.busy = True
        self.cancel.set_label(self.tr('Abbrechen'))
        self.progress.set_visible(True)
        self.current.set_visible(True)
        self.update_progress()
        self.timer = GLib.timeout_add(100,self.update_progress)
        self.status.set_text(message)
        for widget in (self.mode,self.method,self.compare_button,self.rows,self.prev,self.next,self.start):
            widget.set_sensitive(False)
        def worker():
            error = None
            try:
                action()
            except Cancelled:
                error = self.tr('Abgebrochen')
            except Changed as exc:
                error = self.tr('Ordner oder Datei wurde verändert. Bitte erneut vergleichen.')+' '+str(exc)
            except ValueError:
                error = self.tr('Bitte zwei verschiedene, nicht ineinander liegende Ordner wählen.')
            except Exception as exc:
                error = str(exc)
            GLib.idle_add(self.finish, error)
        threading.Thread(target=worker).start()

    def finish(self,error):
        _ = self.tr
        GLib.source_remove(self.timer)
        self.progress.set_visible(False)
        self.current.set_visible(False)
        self.running = self.owner.busy = False
        for widget in (self.mode,self.method,self.compare_button):
            widget.set_sensitive(True)
        self.cancel.set_label(_('Schließen'))
        if self.syncing or error or not self.entries or self.stop.is_set():
            notice = self.skipped_notice()
            self.reset_preview()
            if self.done:
                for book in self.owner.books:
                    if book.get_visible():
                        self.owner.tab(book).refresh()
            if not error and self.stop.is_set():
                error = _('Abgebrochen')
            msg = error or (_('Synchronisation abgeschlossen.') if self.syncing else
                            _('Keine Unterschiede mit dieser Vergleichsmethode gefunden.'))
            count = self.done if self.syncing else self.snapshot[0]
            self.status.set_text(msg+' · '+(_('Ausgeführt') if self.syncing else _('Geprüfte Dateien'))+' '+str(count)+notice)
            return
        self.scroll.set_visible(True)
        self.rows.set_sensitive(True)
        self.start.set_visible(True)
        for widget in (self.prev,self.next,self.pages):
            widget.set_visible(len(self.entries)>50)
        self.defaults()

    def defaults(self,*args):
        if not self.entries or self.running:
            return
        mode = self.mode.get_selected()
        for e in self.entries:
            e.direction = 0
            if e.kind != 'blocked':
                if e.sides[1] is None and mode in (0,1):
                    e.direction = 1
                elif e.sides[0] is None and mode in (0,2):
                    e.direction = -1
        self.render(0)

    def describe(self,s):
        if not s:
            return '—'
        return GLib.format_size(s.st_size)+' · '+datetime.fromtimestamp(s.st_mtime).strftime('%Y-%m-%d %H:%M:%S')

    def render(self,page):
        _ = self.tr
        if self.page != page:
            self.scroll.get_vadjustment().set_value(0)
        self.page = page
        while self.rows.get_first_child():
            self.rows.remove(self.rows.get_first_child())
        self.prev.set_sensitive(page>0)
        self.next.set_sensitive((page+1)*50<len(self.entries))
        self.pages.set_text(f'{page+1} / {(len(self.entries)+49)//50}')
        for e in self.entries[page*50:page*50+50]:
            row = Gtk.Box(spacing=10)
            self.rows.append(row)
            col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL,hexpand=True)
            row.append(col)
            col.append(label(GLib.filename_display_name(str(e.path))))
            if e.kind == 'blocked':
                if e.denied:
                    detail = _('Keine Leseberechtigung')
                elif e.links:
                    a, b = e.links
                    detail = (_('Verknüpfung fehlt rechts') if b is None else
                              _('Verknüpfung fehlt links') if a is None else
                              _('Unterschiedliche Verknüpfungsziele'))
                    col.append(label('   |   '.join(GLib.filename_display_name(t) if t else '—'
                                                   for t in e.links)))
                elif all(e.sides) and stat.S_IFMT(e.sides[0].st_mode) != stat.S_IFMT(e.sides[1].st_mode):
                    detail = _('Unterschiedliche Dateitypen')
                else:
                    detail = _('Spezialdatei')
                row.append(Gtk.Label(label=detail+' · '+_('Wird übersprungen')))
                continue
            if e.kind == 'folder':
                detail = _('Ordner anlegen')
            else:
                detail = '   |   '.join(self.describe(s) for s in e.sides)
                if all(e.sides):
                    detail = (_('Größe oder Änderungsdatum abweichend') if self.quick else _('Unterschiedlicher Inhalt'))+' · '+detail
            sub = label(detail)
            sub.add_css_class('dim-label')
            col.append(sub)
            values = [0]+[v for v,s in zip((1,-1),e.sides) if s]
            titles = {0:_('Überspringen'),1:_('Links → rechts'),-1:_('Rechts → links')}
            pick = Gtk.DropDown.new_from_strings([titles[i] for i in values])
            pick.set_selected(values.index(e.direction))
            pick.connect('notify::selected',self.select,e,values)
            row.append(pick)
        self.summary()

    def select(self,pick,prop,entry,values):
        entry.direction = values[pick.get_selected()]
        if entry.kind == 'folder':
            for e in self.entries:
                if entry.path in e.path.parents and e.kind != 'blocked':
                    e.direction = entry.direction
        if entry.direction:
            for e in self.entries:
                if e.kind == 'folder' and e.path in entry.path.parents:
                    e.direction = entry.direction
        self.render(self.page)

    def skipped_notice(self):
        count = sum(e.denied for e in self.entries)
        return (' · ' + self.tr('Ohne Leseberechtigung übersprungen') + ' ' + str(count)) if count else ''

    def summary(self):
        _ = self.tr
        chosen = [e for e in self.entries if e.direction]
        replace = sum(all(e.sides) for e in chosen)
        size = sum(e.sides[0 if e.direction==1 else 1].st_size for e in chosen if e.kind=='file')
        self.status.set_text(f"{_('Ausgewählt')} {len(chosen)} / {len(self.entries)} · {GLib.format_size(size)} · {_('Ersetzungen')} {replace}" + self.skipped_notice())
        self.start.set_sensitive(bool(chosen))

    def confirm(self,*args):
        _ = self.tr
        count = sum(bool(e.direction) and all(e.sides) for e in self.entries)
        if not count:
            self.execute()
            return
        prompt = Gtk.Dialog(transient_for=self,modal=True,title=_('Ersetzen bestätigen'))
        prompt.get_content_area().append(Gtk.Label(label=_('Vorhandene Dateien unwiderruflich ersetzen?')+' '+str(count),
                                                   margin_top=18,margin_bottom=18,margin_start=18,margin_end=18))
        prompt.add_button(_('Abbrechen'),Gtk.ResponseType.CANCEL)
        prompt.add_button(_('Ersetzen'),Gtk.ResponseType.OK).add_css_class('destructive-action')
        def respond(d,code):
            d.destroy()
            if code==Gtk.ResponseType.OK:
                self.execute()
        prompt.connect('response',respond)
        prompt.present()

    def execute(self):
        selected = [e for e in self.entries if e.direction]
        if not selected or self.running:
            return
        self.syncing = True
        self.total = len(selected)
        def work():
            for e in selected:
                self.report(self.done,e.path)
                self.plan.apply(e)
                self.done += 1
        self.run(work,self.tr('Synchronisation läuft …'))
