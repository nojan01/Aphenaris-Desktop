# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import stat
import threading
from gi.repository import Gio, GLib, Gtk, Pango

SIZE = 'voyager::usage'
BYTES = 'voyager::bytes'


def measure(file, cancel):
    flags = Gio.FileMeasureFlags.NO_XDEV | Gio.FileMeasureFlags.REPORT_ANY_ERROR
    return file.measure_disk_usage(flags, cancel, None).disk_usage


class Properties(Gtk.Window):
    def __init__(self, parent, file, selected, translate):
        self.tr = _ = translate
        super().__init__(transient_for=parent, modal=True, title=_('Eigenschaften'),
                         default_width=565, default_height=605)
        self.file = file
        self.selected = selected
        self.token = Gio.Cancellable()
        self.job = None
        self.connect('close-request', self.stop)
        self.grid = Gtk.Grid(column_spacing=16, row_spacing=10,
                             margin_top=18, margin_bottom=18, margin_start=20, margin_end=20)
        self.set_child(Gtk.ScrolledWindow(child=self.grid, hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.line = 0
        self.add_row(_('Ort'), file.get_parse_name())
        file.query_info_async('standard::*,time::*,owner::*,unix::*,access::*,id::*,trash::*,metadata::*',
            Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS, GLib.PRIORITY_DEFAULT, self.token, self.ready)

    def stop(self, *args):
        self.token.cancel()
        if self.job:
            self.job.cancel()
        return False

    def add_row(self, name, value):
        label = Gtk.Label(label=name, xalign=0, valign=Gtk.Align.START, css_classes=['accent'])
        self.grid.attach(label, 0, self.line, 1, 1)
        if isinstance(value, str):
            value = Gtk.Label(label=value, xalign=0, selectable=True, wrap=True,
                              wrap_mode=Pango.WrapMode.WORD_CHAR, hexpand=True, width_chars=18)
        self.grid.attach(value, 1, self.line, 1, 1)
        self.line += 1
        return value

    def ready(self, file, result):
        _ = self.tr
        try:
            info = file.query_info_finish(result)
        except GLib.Error as exc:
            if not self.token.is_cancelled():
                self.add_row(_('Fehler'), exc.message)
            return
        if self.token.is_cancelled():
            return
        def attr(key):
            return info.get_attribute_as_string(key) if info.has_attribute(key) else '—'
        self.add_row(_('Typ'), attr('standard::content-type'))
        if info.get_is_symlink():
            self.add_row(_('Linkziel'), attr('standard::symlink-target'))
        if info.get_file_type() == Gio.FileType.DIRECTORY:
            if file.is_native():
                self.usage = self.add_row(_('Belegter Speicher'), self.selected.get_attribute_string(SIZE) or '—')
                self.button = Gtk.Button(label=_('Ordnergröße berechnen'))
                self.button.connect('clicked', self.calculate)
                self.add_row('', self.button)
                self.add_row('', _('Mit Unterordnern, ohne andere Dateisysteme.'))
        else:
            self.add_row(_('Größe'), GLib.format_size(info.get_size()) + ' (' + attr('standard::size') + ' B)')
            if info.has_attribute('standard::allocated-size'):
                self.add_row(_('Belegter Speicher'), GLib.format_size(info.get_attribute_uint64('standard::allocated-size')))
        self.add_row(_('Besitzer'), attr('owner::user') + '  (UID ' + attr('unix::uid') + ')')
        self.add_row(_('Gruppe'), attr('owner::group') + '  (GID ' + attr('unix::gid') + ')')
        if info.has_attribute('unix::mode'):
            mode = info.get_attribute_uint32('unix::mode')
            self.add_row(_('Berechtigungen'), f'{stat.filemode(mode)}   ({stat.S_IMODE(mode):04o})')
        for label, key in [(_('Erstellt'), 'created'), (_('Geändert'), 'modified'),
                           (_('Letzter Zugriff'), 'access'), (_('Metadaten geändert'), 'changed')]:
            date = None
            if info.has_attribute('time::'+key):
                date = GLib.DateTime.new_from_unix_local(info.get_attribute_uint64('time::'+key))
            self.add_row(label, date.format('%x %X') if date else _('Nicht verfügbar'))
        more = Gtk.Expander(label=_('Weitere Dateiinformationen'))
        raw = '\n'.join(k+' = '+attr(k) for k in sorted(info.list_attributes(None)))
        more.set_child(Gtk.Label(label=raw, xalign=0, selectable=True, wrap=True,
                                 wrap_mode=Pango.WrapMode.CHAR, width_chars=30))
        self.grid.attach(more, 0, self.line, 2, 1)

    def calculate(self, button):
        if self.job:
            self.job.cancel()
            return
        self.job = token = Gio.Cancellable()
        button.set_label(self.tr('Abbrechen'))
        self.usage.set_text('…')
        def run():
            try:
                size = measure(self.file, token)
            except GLib.Error as exc:
                GLib.idle_add(self.finish, None, exc.message)
            else:
                GLib.idle_add(self.finish, size, '')
        threading.Thread(target=run, daemon=True).start()

    def finish(self, size, error):
        cancelled = self.job.is_cancelled()
        self.job = None
        if self.token.is_cancelled():
            return False
        self.button.set_label(self.tr('Ordnergröße berechnen'))
        if error or cancelled:
            self.usage.set_text('—' if cancelled else error)
            return False
        text = GLib.format_size(size)
        self.usage.set_text(text + f' ({size} B)')
        self.selected.set_attribute_string(SIZE, text)
        self.selected.set_attribute_uint64(BYTES, size)
        row = getattr(self.selected, 'bound_row', lambda: None)()
        if row and row.current == self.selected:
            row.size.set_text(text)
            row.size.set_tooltip_text(text)
        if hasattr(self, "size_changed"):
            self.size_changed()
        return False
