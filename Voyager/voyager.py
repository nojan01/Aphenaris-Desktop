#!/usr/bin/python3
# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import os
import json
from collections import deque
from dataclasses import dataclass
import stat
import tempfile
import fnmatch
import re
import gettext
import sys
import threading
from pathlib import Path
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk, Gio, GLib, Gdk, Pango

from preview import Preview
import archives
import transfers
import panels
import bookmarks
import columns
import weakref
import properties
from concurrent.futures import ThreadPoolExecutor
import subprocess

BASE = Path(__file__).resolve().parent
from language import read_language
language, custom = read_language({'en'})
english = gettext.translation('voyager', BASE/'locale', languages=[language], fallback=True).gettext
def _(text):
    return custom.get(text) or english(text)
GNOME_FILES = 'x-special/gnome-copied-files'
HOME = Gio.File.new_for_path(GLib.get_home_dir())
DIR = Gio.FileType.DIRECTORY
FLAGS = Gio.MountMountFlags.NONE
ATTRS = 'standard::*,time::*,owner::user,owner::group,unix::mode,unix::uid,unix::gid,unix::inode'


def name_matcher(query):
    query = query.casefold()
    if any(c in query for c in '*?['):
        match = re.compile(fnmatch.translate(query)).fullmatch
        return lambda name: bool(match(name.casefold()))
    return lambda name: query in name.casefold()


def scan_tree(root, matches, hidden, token, deliver):
    # Only the worker touches the enumerator. GTK receives batches on its main loop.
    todo = [root]
    batch = []
    skipped = total = 0
    flags = Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS
    while todo and not token.is_cancelled():
        folder = todo.pop()
        try:
            stream = folder.enumerate_children('standard::name,standard::display-name,standard::type,standard::is-hidden,standard::is-symlink', flags, token)
            try:
                while not token.is_cancelled():
                    info = stream.next_file(token)
                    if not info:
                        break
                    if not hidden and info.get_is_hidden():
                        continue
                    child = stream.get_child(info)
                    if info.get_file_type() == DIR and not info.get_is_symlink():
                        if local(child).get_path() not in ('/proc', '/sys', '/dev', '/run'):
                            todo.append(child)
                    if not matches(info.get_display_name()):
                        continue
                    try:
                        hit = child.query_info(ATTRS, flags, token)
                    except GLib.Error:
                        skipped += 1
                        continue
                    hit.set_attribute_object('voyager::source', child)
                    if not root.equal(folder):
                        hit.set_display_name(GLib.filename_display_name(root.get_relative_path(child) or child.get_parse_name()))
                    batch.append(hit)
                    total += 1
                    if total == 2000:
                        GLib.idle_add(deliver, batch, 'limit', skipped)
                        return
                    if len(batch) >= 64:
                        GLib.idle_add(deliver, batch, None, skipped)
                        batch = []
            finally:
                stream.close(None)
        except GLib.Error:
            skipped += 1
        if batch and not token.is_cancelled():
            GLib.idle_add(deliver, batch, None, skipped)
            batch = []
    if not token.is_cancelled():
        GLib.idle_add(deliver, batch, 'done', skipped)


def local(file):
    if file.get_uri_scheme() == 'admin':
        return Gio.File.new_for_uri('file:' + file.get_uri()[6:])
    return file


def elevated(file):
    if not file.is_native():
        raise ValueError(_('Nur für lokale Ordner verfügbar.'))
    return Gio.File.new_for_uri('admin:' + file.get_uri()[5:])


def error_is(error, code):
    return error.matches(Gio.io_error_quark(), code)


def box(vertical=False, spacing=4):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL,
                   spacing=spacing)


def button(icon, label, action, text=False):
    b = Gtk.Button(tooltip_text=label)
    if text:
        line = box()
        line.append(Gtk.Image(icon_name=icon))
        line.append(Gtk.Label(label=label))
        b.set_child(line)
    else:
        b.set_icon_name(icon)
    b.add_css_class('flat')
    b.connect('clicked', lambda *_: action())
    return b


def field_value(info, key):
    if key == 'name':
        return info.get_display_name().casefold()
    if key == 'size':
        if info.get_file_type() == DIR:
            return info.get_attribute_uint64(properties.BYTES) if info.has_attribute(properties.BYTES) else None
        return info.get_size()
    if key in ('mode', 'octal'):
        return info.get_attribute_uint32('unix::mode') & 0o7777 if info.has_attribute('unix::mode') else None
    if key == 'type':
        return columns.value(info, key).casefold() if info.get_content_type() else None
    if not info.has_attribute(key):
        return None
    if key.startswith('time::'):
        return (info.get_attribute_uint64(key), info.get_attribute_uint32(key+'-usec'))
    if key in ('unix::uid', 'unix::gid'):
        return info.get_attribute_uint32(key)
    if key in ('unix::inode', 'standard::allocated-size'):
        return info.get_attribute_uint64(key)
    return columns.value(info, key).casefold()


def compare(a, b, key='name', descending=False):
    x, y = a.get_file_type() == DIR, b.get_file_type() == DIR
    if x != y:
        return -1 if x else 1
    left, right = field_value(a, key), field_value(b, key)
    if left is None or right is None:
        if left is not right:
            return 1 if left is None else -1
        result = 0
    elif isinstance(left, str):
        result = GLib.utf8_collate(left, right)
    else:
        result = (left > right) - (left < right)
    if not result:
        result = GLib.utf8_collate(a.get_display_name(), b.get_display_name())
    return -result if descending else result


def bind(_, item, page):
    info = item.get_item()
    row = item.get_child()
    row.current = info
    page.win.marks.bind(row.icon, page, info)
    row.name.set_text(info.get_display_name())
    info.bound_row = weakref.ref(row)
    row.size.set_text((info.get_attribute_string(properties.SIZE) or '—') if info.get_file_type() == DIR else GLib.format_size(info.get_size()))
    for key, label in row.fields.items():
        if key != 'size':
            label.set_text(columns.value(info, key))
        label.set_tooltip_text(label.get_text())


def make_row(factory, item, layout):
    row = box(spacing=10)
    row.set_size_request(-1,34)
    row.icon = Gtk.Image(pixel_size=26)
    row.name = Gtk.Label(xalign=0, hexpand=True, max_width_chars=1, ellipsize=Pango.EllipsizeMode.MIDDLE)
    name = box(spacing=10)
    name.append(row.icon)
    name.append(row.name)
    row.size = columns.cell('size')
    row.fields = {}
    for key in layout.order:
        if key == 'name':
            layout.bind(key, name)
            row.append(name)
        elif key in layout.visible:
            label = row.size if key == 'size' else columns.cell(key)
            layout.bind(key, label)
            row.fields[key] = label
            row.append(label)
    row.icon.add_css_class('accent')

    row.file_row = True
    item.set_child(row)


def details_factory(keys, page):
    factory = Gtk.SignalListItemFactory()
    factory.connect('setup', make_row, keys)
    factory.connect('bind', bind, page)
    return factory


@dataclass(frozen=True)
class ClosedTab:
    pane: int
    index: int
    history: tuple
    position: int
    tiles: bool
    sort_key: str
    descending: bool
    query: str


class Tab(Gtk.Box):
    def __init__(self, win, book):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.win, self.book = win, book
        self.place = None
        self.history = []
        self.position = -1
        self.restoring = None
        self.pending = None
        self.header = box()
        self.title = Gtk.Label(width_chars=12, max_width_chars=16, ellipsize=Pango.EllipsizeMode.END)
        self.header.append(self.title)
        self.header.append(button('window-close-symbolic', _('Tab schließen'), self.close))
        nav = box()
        self.append(nav)
        self.back = button('go-previous-symbolic', _('Zurück'), lambda: self.travel(-1))
        self.forward = button('go-next-symbolic', _('Vorwärts'), lambda: self.travel(1))
        nav.append(self.back)
        nav.append(self.forward)
        nav.append(button('go-up-symbolic', _('Übergeordneten Ordner öffnen'), self.up))
        self.address = Gtk.Entry(hexpand=True, width_chars=5)
        self.address.connect('activate', self.enter)
        self.crumbs = box(spacing=1)
        self.crumbs.add_css_class('path')
        self.pathbox = Gtk.Stack(hexpand=True, hhomogeneous=False)
        self.pathbox.add_child(self.address)
        self.pathbox.add_child(self.crumbs)
        nav.append(self.pathbox)
        self.mode = button('view-grid-symbolic', _('Ansicht wechseln'), self.flip)
        nav.append(self.mode)
        nav.append(button('view-refresh-symbolic', _('Aktualisieren'), self.refresh))
        nav.append(button('changes-allow-symbolic', _('Als Administrator öffnen'), self.admin))
        self.exit_button = Gtk.Button(label=_('🔒 Administrator · Beenden'))
        self.exit_button.connect('clicked', lambda *_: self.leave())
        self.exit_button.set_visible(False)
        self.append(self.exit_button)
        factory = details_factory(win.column_layout, self)
        self.selection = Gtk.MultiSelection()
        self.selection.connect("selection-changed", win.preview.update)
        self.view = Gtk.ListView(model=self.selection, factory=factory)
        self.view.connect('activate', self.activate_file)
        self.listing = self.view
        self.tiles = panels.gallery(self)
        self.tiles.connect('activate', self.activate_file)
        for view in (self.tiles, self.listing):
            quick = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
            quick.connect('key-pressed', self.quick_view)
            view.add_controller(quick)
            actions = Gdk.DragAction.COPY | Gdk.DragAction.MOVE
            source = Gtk.DragSource(actions=actions, propagation_phase=Gtk.PropagationPhase.CAPTURE)
            source.connect('prepare', self.drag_prepare)
            view.add_controller(source)
            target = Gtk.DropTarget.new(Gdk.FileList, actions)
            target.set_preload(True)
            target.connect('accept', self.accept_drag)
            target.connect('enter', self.drag_motion)
            target.connect('motion', self.drag_motion)
            target.connect('leave', lambda *_: self.highlight_drop(None))
            target.connect('drop', self.drop_files)
            view.add_controller(target)
        self.drop_highlight = None
        self.matches = name_matcher('')
        self.scan = None
        self.scan_status = ''
        self.search = Gtk.SearchEntry(placeholder_text=_('Filtern · Enter für Unterordner'), width_chars=30)
        self.search.set_tooltip_text(_('Strg+F · Namen filtern mit *, ? und [a-z]. Enter durchsucht Unterordner, Esc setzt zurück.'))
        self.search.connect('changed', self.filter_changed)
        self.search.connect('activate', self.search_tree)
        self.search.connect('stop-search', lambda *_: self.clear_search())
        win.search_stack.add_child(self.search)
        self.sort_key = 'name'
        self.descending = False
        self.sorter = Gtk.CustomSorter.new(lambda a, b, *args: compare(a, b, self.sort_key, self.descending))
        self.columns = columns.Header(win, _, self.sort_by)
        self.append(self.columns)
        self.scroll = Gtk.ScrolledWindow(child=self.view, vexpand=True)
        self.append(self.scroll)
        self.scroll.get_hadjustment().connect('value-changed', lambda adj:
            self.columns.get_hadjustment().set_value(adj.get_value()))
        self.space = ''
        self.selection.connect('selection-changed', self.summary)
        self.status = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        footer = box()
        footer.add_css_class('status')
        self.status.set_hexpand(True)
        footer.append(self.status)
        self.zoom_bar = box()
        self.zoom_bar.set_visible(False)
        self.zoom_slider = Gtk.Scale(orientation=Gtk.Orientation.HORIZONTAL,
                                     adjustment=win.zoom, width_request=110, digits=0)
        self.zoom_slider.set_tooltip_text(_('Größe der Bildminiaturen'))
        self.zoom_bar.append(self.zoom_slider)
        self.zoom_bar.append(button('zoom-original-symbolic', _('Auf 100 % zurücksetzen'),
                                    lambda: win.zoom.set_value(100)))
        footer.append(self.zoom_bar)
        self.append(footer)
        click = Gtk.GestureClick(button=0, propagation_phase=Gtk.PropagationPhase.CAPTURE)
        click.connect('pressed', self.clicked)
        self.add_controller(click)
        focus = Gtk.EventControllerFocus()
        focus.connect('enter', lambda *_: win.choose(book))
        self.add_controller(focus)
        self.popup = Gtk.Popover()
        menu = box(True)
        self.popup.set_child(menu)
        self.popup.set_parent(self.view)
        if win.tile_modes[win.books.index(book)]:
            self.flip()

    def move_selected(self):
        files = self.selected_files()
        if not files or not self.win.writable(self, transfer=True):
            return
        dialog = Gtk.FileDialog(title=_('Zielordner auswählen'), accept_label=_('Verschieben'),
                                initial_folder=self.place)
        def chosen(chooser, result):
            try:
                folder = chooser.select_folder_finish(result)
            except GLib.Error as error:
                if not error.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                    self.win.message(error.message)
                return
            if folder and not folder.is_native():
                self.win.message(_('Bitte einen lokalen Zielordner auswählen.'))
            elif folder:
                self.win.transfer_files(files, folder, True)
        dialog.select_folder(self.win, None, chosen)

    def archive(self, extract=False, choose=False):
        if not self.win.writable(self):
            return
        files = [Path(f.get_path()) for f in self.selected_files() if f.is_native()]
        if not files or len(files) != self.selection.get_selection().get_size():
            return
        source = files[0]
        if any(f.parent != source.parent for f in files):
            self.win.message(_('Bitte Dateien aus demselben Ordner auswählen.'))
            return
        if any(f.is_symlink() for f in files):
            self.win.message(_('Bitte keine symbolischen Verknüpfungen auswählen.'))
            return

        def ask_password(folder, name, retry):
            field = Gtk.PasswordEntry(placeholder_text=_('Passwort'), show_peek_icon=True,
                                      activates_default=True)
            prompt = (_('Passwort falsch oder Archiv beschädigt. Bitte erneut versuchen.')
                      if retry else _('Passwort zum Entpacken eingeben'))
            self.win.message(prompt + '\n' + source.name,
                             lambda key: start(folder, name, password=key),
                             _('Entpacken'), field)
            dialog = field.get_root()
            dialog.set_default_response(Gtk.ResponseType.OK)
            ok = dialog.get_widget_for_response(Gtk.ResponseType.OK)
            ok.set_sensitive(False)
            field.connect('changed', lambda f: ok.set_sensitive(bool(f.get_text())))
            field.grab_focus()

        def start(folder, name, fmt='', password=None, hidden=False):
            name = name.strip()
            if not name or '/' in name or name in ('.', '..'):
                self.win.message(_('Ungültiger Name'))
                return
            if fmt and not name.lower().endswith(fmt):
                name += fmt
            dest = Path(folder.get_path()) / name
            if os.path.lexists(dest):
                self.win.message(_('Ziel existiert bereits.') + ' ' + str(dest))
                return

            def job():
                try:
                    if extract:
                        archives.unpack(source, dest, password)
                    else:
                        archives.pack(files, dest, password, hidden)
                except archives.PasswordRequired:
                    retry = password is not None
                    def prompt():
                        ask_password(folder, name, retry)
                    prompt.skip_refresh = True
                    return prompt
                except subprocess.CalledProcessError:
                    raise OSError(_('Archivvorgang fehlgeschlagen. Bitte Format, Passwortschutz, Speicherplatz und Zugriffsrechte prüfen.')) from None
            self.win.work(job, (self, folder, name))

        parent = Gio.File.new_for_path(str(source.parent))
        if extract:
            name = source.name[:-len(archives.suffix(source.name))]
            if name in ('', '.', '..'):
                name = _('Archiv')
            if not choose:
                start(parent, name)
                return
            picker = Gtk.FileDialog(title=_('Zielordner auswählen'), initial_folder=parent)
            def chosen(dialog, result):
                try:
                    folder = dialog.select_folder_finish(result)
                except GLib.Error as error:
                    if not error.matches(Gtk.dialog_error_quark(), Gtk.DialogError.DISMISSED):
                        self.win.message(error.message)
                    return
                if folder and folder.is_native():
                    start(folder, name)
                elif folder:
                    self.win.message(_('Bitte einen lokalen Zielordner auswählen.'))
            picker.select_folder(self.win, None, chosen)
            return

        entry = Gtk.Entry(text=source.name if len(files) == 1 else _('Archiv'),
                          width_chars=36, activates_default=True)
        formats = Gtk.DropDown.new_from_strings(list(archives.FORMATS))
        secure = Gtk.CheckButton(label=_('Mit Passwort verschlüsseln (AES-256)'))
        hide = Gtk.CheckButton(label=_('Dateinamen verschlüsseln'), active=True)
        first = Gtk.PasswordEntry(placeholder_text=_('Passwort'), show_peek_icon=True,
                                  activates_default=True)
        second = Gtk.PasswordEntry(placeholder_text=_('Passwort bestätigen'), show_peek_icon=True,
                                   activates_default=True)
        hint = Gtk.Label(wrap=True, max_width_chars=42, xalign=0)
        dialog = Gtk.Dialog(title=_('Archivname und Format'), transient_for=self.win, modal=True)
        area = dialog.get_content_area()
        area.set_spacing(10)
        for edge in ('start', 'end', 'top', 'bottom'):
            getattr(area, 'set_margin_' + edge)(18)
        for item in (entry, formats, secure, first, second, hide, hint):
            area.append(item)
        dialog.add_button(_('Abbrechen'), Gtk.ResponseType.CANCEL)
        ok = dialog.add_button(_('Komprimieren'), Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.OK)

        def validate(*args):
            fmt = archives.FORMATS[formats.get_selected()]
            secure.set_visible(fmt in ('.zip', '.7z'))
            if not secure.get_visible() and secure.get_active():
                secure.set_active(False)
            enabled = secure.get_active()
            first.set_visible(enabled)
            second.set_visible(enabled)
            hide.set_visible(enabled and fmt == '.7z')
            error = ''
            if enabled:
                password = first.get_text()
                if not password:
                    error = _('Bitte ein Passwort eingeben.')
                elif fmt == '.zip' and not all(32 <= ord(c) <= 126 for c in password):
                    error = _('ZIP erlaubt nur druckbare ASCII-Zeichen. Für Umlaute bitte 7z wählen.')
                elif password != second.get_text():
                    error = _('Die Passwörter stimmen nicht überein.')
            hint.set_text(error)
            hint.set_visible(bool(error))
            ok.set_sensitive(bool(entry.get_text().strip()) and not error)

        def respond(d, result):
            fmt = archives.FORMATS[formats.get_selected()]
            password = first.get_text() if secure.get_active() else None
            hidden = bool(password and fmt == '.7z' and hide.get_active())
            name = entry.get_text()
            accepted = result == Gtk.ResponseType.OK and ok.get_sensitive()
            first.set_text('')
            second.set_text('')
            d.get_display().sync()
            d.destroy()
            if accepted:
                start(parent, name, fmt, password, hidden)

        for item in (entry, first, second):
            item.connect('changed', validate)
        formats.connect('notify::selected', validate)
        secure.connect('toggled', validate)
        dialog.connect('response', respond)
        validate()
        dialog.present()
        entry.grab_focus()
        entry.select_region(0, -1)

    def file_menu(self, x, y, on_item):
        menu = box(True)
        self.popup.set_child(menu)
        def add(icon, label, fn, enabled=True):
            item = button(icon, label, lambda: (self.popup.popdown(), fn()), True)
            item.set_sensitive(enabled)
            menu.append(item)
        selected = self.selected() if on_item else None
        folder = selected and selected[1] == DIR
        dest = selected[0] if folder else self.place
        local = bool(dest and dest.is_native() and not self.pending and not self.win.busy)
        transferable = bool(dest and dest.is_native() and not self.pending and self.win.can_transfer())
        has_files = on_item and not self.pending and self.selection.get_selection().get_size() > 0
        formats = self.get_clipboard().get_formats()
        can_paste = (formats.contain_gtype(Gdk.FileList) or formats.contain_mime_type('text/uri-list')
                     or formats.contain_mime_type(GNOME_FILES))
        add('edit-copy-symbolic', _('Kopieren'), self.copy_files, has_files)
        add('go-jump-symbolic', _('Verschieben'), self.move_selected, transferable and has_files)
        add('edit-paste-symbolic', _('In diesen Ordner einfügen') if folder else _('Einfügen'),
            lambda: self.paste_files(dest), transferable and can_paste)
        add('folder-new-symbolic', _('Neuer Ordner'), lambda: self.win.mkdir(self, dest), local)
        if on_item:
            menu.append(Gtk.Separator())
            if folder and local:
                add('drive-harddisk-symbolic', _('Speicherplatzanalyse'), lambda: self.win.usage(dest))
                path = dest.get_path()
                marks = self.win.marks
                pinned = path in marks.favorites
                add('starred-symbolic' if pinned else 'non-starred-symbolic',
                    _('Aus Favoriten entfernen') if pinned else _('Zu Favoriten hinzufügen'),
                    lambda: marks.toggle(self.win, path))
                palette = box(spacing=1)
                menu.append(palette)
                for key in [*bookmarks.COLORS, None]:
                    def choose_color(widget, color=key):
                        self.popup.popdown()
                        marks.color(self.win, path, color)
                    title = _(key) if key else _('Markierung entfernen')
                    swatch = Gtk.Button(tooltip_text=title, css_classes=['flat'],
                                        child=Gtk.Image.new_from_gicon(bookmarks.ICONS.get(key, panels.FOLDER)))
                    if marks.colors.get(path) == key:
                        swatch.add_css_class('suggested-action')
                    swatch.connect('clicked', choose_color)
                    palette.append(swatch)
            add('document-edit-symbolic', _('Umbenennen'), lambda: self.win.rename(self), local and has_files)
            add('user-trash-symbolic', _('Löschen'), self.win.trash, local and has_files)
            add('edit-cut-symbolic', _('Ausschneiden'), lambda: self.copy_files(True), transferable and has_files)
            if local and has_files:
                chosen = self.selection.get_selection()
                if chosen.get_size() <= 2:
                    infos = [self.selection.get_item(chosen.get_nth(i)) for i in range(chosen.get_size())]
                    if all(info.get_file_type() == Gio.FileType.REGULAR and not info.get_is_symlink()
                           and self.file_for(info).is_native() for info in infos):
                        import checksums
                        paths = [Path(self.file_for(info).get_path()) for info in infos]
                        add('emblem-ok-symbolic', _('Prüfsummen'), lambda: checksums.show(self.win, paths, _))
                add('package-x-generic-symbolic', _('Komprimieren …'), self.archive)
                if (selected and selected[1] == Gio.FileType.REGULAR
                        and archives.suffix(selected[0].get_basename())):
                    add('folder-symbolic', _('Hier entpacken'), lambda: self.archive(True))
                    add('folder-open-symbolic', _('Entpacken nach …'), lambda: self.archive(True, True))
            for title, fn in [(_('Öffnen'), self.open_selected), (_('Als Administrator öffnen'), self.admin_selected),
                              (_('In neuem Tab öffnen'), self.new_selected), (_('Eigenschaften'), self.properties)]:
                add('go-next-symbolic', title, fn, bool(selected))
        rect = Gdk.Rectangle()
        rect.x, rect.y, rect.width, rect.height = int(x), int(y), 1, 1
        self.popup.set_pointing_to(rect)
        self.popup.popup()

    def highlight_drop(self, row):
        if self.drop_highlight is row:
            return
        if self.drop_highlight is not None:
            self.drop_highlight.remove_css_class('drop-folder')
        self.drop_highlight = row
        if row is not None:
            row.add_css_class('drop-folder')

    def accept_drag(self, target, drop):
        formats = drop.get_formats()
        # On Wayland get_actions() can narrow to the selected action after enter.
        if not hasattr(drop, 'voyager_actions'):
            drop.voyager_actions = drop.get_actions()
        # DING supplies URI lists. Preload them to choose the action before release.
        return bool(drop.voyager_actions & target.get_actions() and
                    (formats.contain_gtype(Gdk.FileList) or formats.contain_mime_type('text/uri-list')))

    def row_at(self, x, y):
        row = self.row_widget(x, y)
        return row.current if row else None

    def row_widget(self, x, y):
        widget = self.view.pick(x, y, Gtk.PickFlags.DEFAULT)
        while widget and widget != self.view:
            if getattr(widget, 'file_row', False):
                return widget
            widget = widget.get_parent()

    def drag_prepare(self, source, x, y):
        info = self.row_at(x, y)
        if not info or self.pending or not self.place or not self.place.is_native():
            return None
        pos = next((i for i, item in enumerate(self.selection.get_model()) if item == info), None)
        if pos is None:
            return None
        if not self.selection.is_selected(pos):
            self.selection.select_item(pos, True)
        files = self.selected_files()
        source.set_icon(Gtk.WidgetPaintable.new(self.view.pick(x, y, Gtk.PickFlags.DEFAULT)), 0, 0)
        return Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list(files))

    def drop_destination(self, x, y):
        info = self.row_at(x, y)
        if info and info.get_file_type() == DIR:
            return self.file_for(info)
        return self.place

    def drag_motion(self, target, x, y):
        action = self.drop_action(target, x, y)
        row = self.row_widget(x, y) if action else None
        info = getattr(row, 'current', None)
        self.highlight_drop(row if info and info.get_file_type() == DIR else None)
        return action

    def drop_action(self, target, x, y):
        if self.pending or not self.win.can_transfer() or not self.place or not self.place.is_native():
            return Gdk.DragAction(0)
        drop = target.get_current_drop()
        if not drop:
            return Gdk.DragAction(0)
        offered = getattr(drop, 'voyager_actions', drop.get_actions())
        data = target.get_value()
        # Unrelated external applications remain copy-only.
        action = Gdk.DragAction.COPY
        if data and (drop.get_drag() or from_desktop(data.get_files())):
            if not offered & Gdk.DragAction.MOVE:
                return Gdk.DragAction.COPY
            keyboard = self.get_display().get_default_seat().get_keyboard()
            mods = keyboard.get_modifier_state() if keyboard else target.get_current_event_state()
            action = drag_action(data.get_files(), self.drop_destination(x, y),
                                 mods)
        return action if offered & action else Gdk.DragAction(0)

    def drop_files(self, target, data, x, y):
        self.highlight_drop(None)
        action = self.drop_action(target, x, y)
        if not action or not data:
            return False
        # Wayland negotiates modifiers with the drag source, which can retain
        # keyboard focus. Honour the final action rather than stale key state.
        drop = target.get_current_drop()
        if not drop.get_drag() and from_desktop(data.get_files()):
            final = drop.get_actions()
            if final in (Gdk.DragAction.COPY, Gdk.DragAction.MOVE) and drop.voyager_actions & final:
                action = final
        return self.win.transfer_files(data.get_files(), self.drop_destination(x, y),
                                       action == Gdk.DragAction.MOVE)

    def copy_files(self, cut=False):
        files = self.selected_files()
        if files and (not cut or self.win.writable(self, transfer=True)):
            uris = [f.get_uri() for f in files]
            operation = 'cut' if cut else 'copy'
            provider = Gdk.ContentProvider.new_union([
                Gdk.ContentProvider.new_for_value(Gdk.FileList.new_from_list(files)),
                Gdk.ContentProvider.new_for_bytes(GNOME_FILES,
                    GLib.Bytes.new(('\n'.join([operation, *uris])).encode())),
                Gdk.ContentProvider.new_for_bytes('text/uri-list',
                    GLib.Bytes.new(('\r\n'.join(uris)+'\r\n').encode())),
            ])
            if self.get_clipboard().set_content(provider):
                self.win.get_application().cut_provider = provider if cut else None

    def paste_files(self, destination):
        if not destination or not self.win.writable(self, transfer=True):
            return
        clipboard = self.get_clipboard()
        owner = clipboard.get_content()
        def invalid():
            self.win.message(_('Bitte lokale Dateien oder Ordner kopieren.'))
        def transfer(files, move):
            if not files or any(not f.is_native() or not f.get_parent() for f in files):
                invalid()
                return
            if self.get_root() and self.win.can_transfer():
                def done():
                    if move and owner is not None and clipboard.get_content() == owner:
                        clipboard.set_content(None)
                        self.win.get_application().cut_provider = None
                self.win.transfer_files(files, destination, move, done)
        def received(clip, result):
            try:
                data = clip.read_value_finish(result)
                cut = getattr(self.win.get_application(), 'cut_provider', None)
                transfer(data.get_files() if data else [], cut is not None and owner == cut)
            except GLib.Error:
                invalid()
        def gnome_data(clip, result):
            try:
                stream, mime = clip.read_finish(result)
            except GLib.Error:
                invalid()
                return
            buf = bytearray()
            def chunk(src, res):
                try:
                    block = src.read_bytes_finish(res).get_data()
                    if block:
                        buf.extend(block)
                        if len(buf) > 8 * 1024 * 1024:
                            raise ValueError()
                        src.read_bytes_async(65536, GLib.PRIORITY_DEFAULT, None, chunk)
                        return
                    operation, *uris = buf.decode('utf-8').splitlines()
                    if operation not in ('copy', 'cut') or not all(u.startswith('file:///') and '\0' not in u for u in uris):
                        raise ValueError()
                    transfer([Gio.File.new_for_uri(u) for u in uris], operation == 'cut')
                except (GLib.Error, ValueError):
                    invalid()
            stream.read_bytes_async(65536, GLib.PRIORITY_DEFAULT, None, chunk)
        if owner is None and clipboard.get_formats().contain_mime_type(GNOME_FILES):
            clipboard.read_async([GNOME_FILES], GLib.PRIORITY_DEFAULT, None, gnome_data)
        else:
            clipboard.read_value_async(Gdk.FileList, GLib.PRIORITY_DEFAULT, None, received)

    def flip(self):
        if self.pending:
            return
        self.popup.popdown()
        self.popup.unparent()
        self.view.set_model(None)
        tiles = self.view is self.listing
        self.view = self.tiles if tiles else self.listing
        self.mode.set_icon_name('view-list-symbolic' if tiles else 'view-grid-symbolic')
        self.columns.set_visible(not tiles)
        self.zoom_bar.set_visible(tiles)
        self.scroll.set_child(self.view)
        self.view.set_model(self.selection)
        self.popup.set_parent(self.view)

    def clear_search(self):
        self.search.set_text('')
        self.view.grab_focus()

    def file_for(self, info):
        if info.has_attribute('voyager::source'):
            return info.get_attribute_object('voyager::source')
        return self.place.get_child(info.get_name())

    def stop_scan(self):
        if self.scan:
            self.scan.cancel()
            self.scan = None
        self.scan_status = ''

    def search_tree(self, *args):
        if self.pending or not self.place or not self.search.get_text():
            return
        self.stop_scan()
        token = self.scan = Gio.Cancellable()
        store = Gio.ListStore.new(Gio.FileInfo)
        self.scan_status = _('Suche läuft …')
        self.selection.unselect_all()
        self.selection.set_model(Gtk.SortListModel(model=store, sorter=self.sorter))
        self.summary()

        def deliver(batch, state, skipped):
            if self.scan is not token:
                return False
            if batch:
                store.splice(store.get_n_items(), 0, batch)
            if state:
                self.scan_status = _('Limit von 2000 Treffern erreicht') if state == 'limit' else _('Mit Unterordnern')
                if skipped:
                    self.scan_status += ' · ' + (_('%d übersprungen') % skipped)
            self.summary()
            return False
        threading.Thread(target=scan_tree, args=(self.place, self.matches, self.win.hidden, token, deliver), daemon=True).start()

    def sort_by(self, key):
        self.descending = not self.descending if key == self.sort_key else False
        self.sort_key = key
        self.columns.indicate(key, self.descending)
        self.sorter.changed(Gtk.SorterChange.DIFFERENT)

    def filter_changed(self, *args):
        self.matches = name_matcher(self.search.get_text())
        if self.scan:
            self.stop_scan()
            self.selection.unselect_all()
            self.selection.set_model(self.folder_model)
        if hasattr(self, 'filter'):
            self.filter.changed(Gtk.FilterChange.DIFFERENT)
            self.summary()

    def summary(self, *args):
        if self.pending or not self.place:
            return
        n = self.selection.get_n_items()
        text = _('1 Objekt') if n == 1 else _('%d Objekte') % n
        count = self.selection.get_selection().get_size()
        if count > 1:
            text += '  ·  ' + (_('%d ausgewählt') % count)
        info = self.single_info()
        if info:
            text += '  ·  ' + _('1 ausgewählt')
            if info.get_file_type() == Gio.FileType.REGULAR:
                text += '  ' + GLib.format_size(info.get_size())
        self.status.set_text((self.scan_status + ' · ' if self.scan_status else '') + text + self.space)

    def edit_path(self):
        self.pathbox.set_visible_child(self.address)
        self.address.grab_focus()

    def breadcrumbs(self, file):
        while self.crumbs.get_first_child():
            self.crumbs.remove(self.crumbs.get_first_child())
        parts = []
        current = file
        while current and len(parts) < 2 and not current.equal(HOME):
            parts.append(current)
            current = current.get_parent()
        self.crumbs.append(button('user-home-symbolic', _('Persönlicher Ordner'), lambda: self.go(HOME)))
        for part in reversed(parts):
            label = Gtk.Label(label=part.get_basename() or '/', ellipsize=Pango.EllipsizeMode.MIDDLE,
                              max_width_chars=15, width_chars=1)
            b = Gtk.Button(child=label, tooltip_text=part.get_parse_name(), css_classes=['flat'])
            b.connect('clicked', lambda widget, target=part: self.go(target))
            self.crumbs.append(Gtk.Label(label='›'))
            self.crumbs.append(b)
        self.crumbs.append(Gtk.Box(hexpand=True))
        self.crumbs.append(button('document-edit-symbolic', _('Strg+L'), self.edit_path))
        self.pathbox.set_visible_child(self.crumbs if file.is_native() else self.address)

    def clicked(self, gesture, count, x, y):
        self.win.choose(self.book)
        if gesture.get_current_button() != 3:
            return
        coords = self.translate_coordinates(self.view, x, y)
        if not coords:
            return
        vx, vy = coords[-2:]
        target = self.view.pick(vx, vy, Gtk.PickFlags.DEFAULT)
        while target and target != self.view:
            if hasattr(target, 'file_row'):
                position = next((i for i, info in enumerate(self.selection.get_model()) if info == target.current), None)
                if position is None:
                    return
                if not self.selection.is_selected(position):
                    self.selection.select_item(position, True)
                gesture.set_state(Gtk.EventSequenceState.CLAIMED)
                self.file_menu(vx, vy, True)
                return
            target = target.get_parent()
        if target == self.view:
            gesture.set_state(Gtk.EventSequenceState.CLAIMED)
            self.selection.unselect_all()
            self.file_menu(vx, vy, False)

    def close(self):
        index = self.book.page_num(self)
        if self.book.get_n_pages() > 1 and index >= 0:
            if self.restoring:
                self.win.closed_tabs.append(self.restoring)
            elif self.place and not self.is_admin() and self.position >= 0:
                self.win.closed_tabs.append(ClosedTab(
                    self.win.books.index(self.book), index, tuple(self.history), self.position,
                    self.view is self.tiles, self.sort_key, self.descending, self.search.get_text()))
            self.cancel()
            self.columns.menu.unparent()
            self.popup.unparent()
            self.win.search_stack.remove(self.search)
            self.book.remove_page(index)

    def cancel(self):
        self.stop_scan()
        if self.pending:
            self.pending.cancel()
            self.pending = None

    def travel(self, delta):
        index = self.position + delta
        if 0 <= index < len(self.history):
            self.go(self.history[index], index)

    def up(self):
        if self.place and self.place.get_parent():
            self.go(self.place.get_parent())

    def enter(self, entry):
        value = entry.get_text().strip()
        if not value:
            return
        file = Gio.File.parse_name(os.path.expanduser(value))
        if self.is_admin() and file.is_native():
            file = elevated(file)
        self.go(file)

    def is_admin(self):
        return self.place and self.place.get_uri_scheme() == 'admin'

    def admin(self):
        if self.place:
            self.ask_admin(self.place)

    def ask_admin(self, file):
        if not file.is_native():
            self.win.message(_('Nur für lokale Ordner verfügbar.'))
            return
        self.win.message(_('Als Administrator öffnen') + '\n' + file.get_parse_name(),
                         lambda: self.go(elevated(file)), _('Öffnen'))

    def leave(self):
        self.cancel()
        self.history.clear()
        self.position = -1
        self.selection.set_model(None)
        self.place = None
        self.style(HOME)
        self.go(HOME)

    def style(self, file):
        admin = file.get_uri_scheme() == 'admin'
        self.exit_button.set_visible(admin)
        (self.add_css_class if admin else self.remove_css_class)('admin')
        name = local(file).get_basename() or '/'
        self.title.set_text(('🔒 ' if admin else '') + name)
        self.address.set_text(local(file).get_parse_name())
        self.breadcrumbs(file)
        self.back.set_sensitive(self.position > 0)
        self.forward.set_sensitive(self.position + 1 < len(self.history))

    def refresh(self):
        if self.place:
            self.go(self.place, self.position)

    def go(self, file, index=None, mounted=False, reveal=None):
        if self.restoring and not mounted and index != self.restoring.position:
            self.restoring = None
        if self.scan:
            self.search.set_text('')
        self.cancel()
        token = self.pending = Gio.Cancellable()
        if self.win.active == self.book:
            self.win.preview.update()
        self.status.set_text(_('Ordner wird geladen …'))
        self.view.set_sensitive(False)
        directory = Gtk.DirectoryList.new(ATTRS, None)
        def loaded(model, *args):
            nonlocal index
            if self.pending is not token or model.is_loading():
                return
            model.disconnect(handler)
            error = model.get_error()
            if error and not mounted and error_is(error, Gio.IOErrorEnum.NOT_MOUNTED):
                def done(obj, result):
                    if self.pending is not token:
                        return
                    try:
                        obj.mount_enclosing_volume_finish(result)
                    except GLib.Error as exc:
                        if not error_is(exc, Gio.IOErrorEnum.ALREADY_MOUNTED):
                            self.failed(file, exc)
                            return
                    self.go(file, index, True, reveal)
                file.mount_enclosing_volume(FLAGS, Gtk.MountOperation.new(self.win), token, done)
                return
            if error:
                self.failed(file, error)
                return
            self.pending = None
            self.view.set_sensitive(True)
            if self.is_admin() and file.get_uri_scheme() != 'admin':
                self.history.clear()
                self.position = -1
                index = None
            if index is None:
                if not self.place or not self.place.equal(file):
                    self.history[self.position+1:] = [file]
                    self.position += 1
            else:
                self.position = index
            if self.restoring:
                self.search.set_text(self.restoring.query)
                self.restoring = None
            elif not self.place or not self.place.equal(file):
                self.search.set_text('')
            self.place = file
            self.style(file)
            self.win.mark_place()
            self.space = ''
            def available(free, total):
                if self.place == file:
                    self.space = '    │    ' + GLib.format_size(free) + ' ' + _('frei')
                    self.summary()
            panels.capacity(file, available)
            filt = self.filter = Gtk.CustomFilter.new(lambda info:
                (self.win.hidden or not info.get_is_hidden() or info.get_name()==reveal) and
                self.matches(info.get_display_name()))
            filtered = Gtk.FilterListModel(model=model, filter=filt)
            ordered = Gtk.SortListModel(model=filtered, sorter=self.sorter, incremental=reveal is None)
            self.folder_model = ordered
            self.selection.set_model(ordered)
            def count(items, *args):
                n = items.get_n_items()
                if self.selection.get_model() == items and not self.pending:
                    self.summary()
            ordered.connect('items-changed', count)
            count(ordered)
            if reveal:
                for pos, item in enumerate(ordered):
                    if item.get_name() == reveal:
                        self.selection.select_item(pos, True)
                        self.view.scroll_to(pos, Gtk.ListScrollFlags.SELECT, None)
                        break
        handler = directory.connect('notify::loading', loaded)
        self.directory = directory
        directory.set_file(file)

    def failed(self, file, error):
        self.pending = None
        if self.restoring:
            self.restoring = None
            self.history.clear()
            if self.book.get_n_pages() > 1:
                self.close()
            else:
                self.go(HOME)
            self.win.message(error.message)
            return
        self.view.set_sensitive(True)
        self.win.preview.update()
        self.status.set_text(error.message)
        if self.place:
            self.style(self.place)
        if file.is_native() and error_is(error, Gio.IOErrorEnum.PERMISSION_DENIED):
            self.ask_admin(file)
        elif not error_is(error, Gio.IOErrorEnum.CANCELLED):
            self.win.message(error.message)

    def single_info(self):
        chosen = self.selection.get_selection()
        if chosen.get_size() == 1:
            return self.selection.get_item(chosen.get_minimum())

    def selected_files(self):
        if self.pending or not self.place:
            return []
        chosen = self.selection.get_selection()
        return [self.file_for(self.selection.get_item(chosen.get_nth(i)))
                for i in range(chosen.get_size())]

    def quick_view(self, controller, key, code, mods):
        if key != Gdk.KEY_space or mods & Gtk.accelerator_get_default_mod_mask():
            return False
        pair = self.selected()
        if not pair or pair[1] != Gio.FileType.REGULAR or self.is_admin():
            return False
        preview = Preview(self.win, _)
        preview.name.set_max_width_chars(80)
        dialog = Gtk.Window(title=self.single_info().get_display_name(), transient_for=self.win,
                            modal=True, destroy_with_parent=True, child=preview,
                            default_width=min(1080, max(480, self.win.get_width()-80)),
                            default_height=min(800, max(360, self.win.get_height()-80)))
        def dismiss(controller, key, code, mods):
            if key in (Gdk.KEY_space, Gdk.KEY_Escape):
                dialog.close()
                return True
            return False

        keys = Gtk.EventControllerKey(propagation_phase=Gtk.PropagationPhase.CAPTURE)
        keys.connect('key-pressed', dismiss)
        dialog.add_controller(keys)
        dialog.connect('unrealize', lambda *_: preview.shutdown())
        preview.load(self)
        dialog.present()
        return True

    def selected(self):
        info = self.single_info()
        if info and self.place and not self.pending:
            return self.file_for(info), info.get_file_type()

    def properties(self):
        pair = self.selected()
        if pair:
            dialog = properties.Properties(self.win, pair[0], self.single_info(), _)
            dialog.size_changed = lambda: self.sorter.changed(Gtk.SorterChange.DIFFERENT) if self.sort_key == 'size' else None
            dialog.present()
            return dialog

    def admin_selected(self):
        pair = self.selected()
        if pair and pair[1] == DIR:
            self.ask_admin(pair[0])

    def new_selected(self):
        pair = self.selected()
        if pair and pair[1] == DIR:
            self.win.add_tab(self.book, pair[0])

    def activate_file(self, view, pos):
        self.selection.select_item(pos, True)
        self.open_selected()

    def open_selected(self):
        pair = self.selected()
        if not pair:
            return
        file, kind = pair
        if kind == DIR:
            self.go(file)
        elif self.is_admin() or kind != Gio.FileType.REGULAR:
            self.win.message(_('Hier können nur Ordner geöffnet werden.'))
        else:
            def done(obj, result):
                try:
                    obj.launch_finish(result)
                except GLib.Error as exc:
                    self.win.message(exc.message)
            Gtk.FileLauncher.new(file).launch(self.win, None, done)


class Window(Gtk.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title='Aphenaris Voyager', default_width=1540, default_height=880)
        self.marks = bookmarks.Bookmarks()
        self.image_tiles = weakref.WeakSet()
        self.zoom_path = columns.path().with_name('thumbnail-percent')
        try:
            percent = max(50, min(180, int(self.zoom_path.read_text())))
        except (ValueError, OSError):
            percent = 100
        self.zoom = Gtk.Adjustment(value=percent, lower=50, upper=180, step_increment=5, page_increment=20)
        self.zoom_timer = None
        self.zoom.connect('value-changed', self.zoom_changed)
        self.column_layout = columns.Layout()
        self.visible_fields = self.column_layout.visible
        self.hidden = False
        self.busy = False
        self.connect('close-request', lambda *_: self.busy)
        title = Gtk.HeaderBar(decoration_layout='close,minimize,maximize:')
        self.thumbs = ThreadPoolExecutor(max_workers=2)
        brand = box(spacing=10)
        brand.append(Gtk.Image.new_from_file(str(BASE/'local.aphenaris.Voyager.svg')))
        brand.append(Gtk.Label(label='Aphenaris Voyager', css_classes=['brand']))
        title.set_title_widget(brand)
        self.options_button = button('open-menu-symbolic', _('Optionen'), self.options)
        title.pack_end(self.options_button)
        self.set_titlebar(title)
        shell = box(True)
        self.set_child(shell)
        bar = Gtk.CenterBox()
        left, right = box(), box()
        bar.set_start_widget(left)
        bar.set_end_widget(right)
        self.search_stack = Gtk.Stack(valign=Gtk.Align.CENTER)
        bar.set_center_widget(self.search_stack)
        bar.add_css_class('tools')
        shell.append(bar)
        self.layouts = {}
        for count in (1, 2, 4):
            b = Gtk.Button(label={1:'▭',2:'◫',4:'⊞'}[count], tooltip_text=str(count)+' '+_('Dateibereiche'), css_classes=['layout','flat'])
            self.layouts[count] = b
            b.connect('clicked', lambda _, n=count: self.layout(n))
            left.append(b)
        right.append(button('emblem-synchronizing', _('Ordner synchronisieren'), self.synchronize))
        right.append(button('utilities-terminal-symbolic', 'Terminal', self.terminal))
        body = box()
        shell.append(body)
        self.side = box(True)
        self.links = {}
        self.side.add_css_class('sidebar')
        body.append(Gtk.ScrolledWindow(child=self.side, min_content_width=248, hexpand=False,
                                       hscrollbar_policy=Gtk.PolicyType.NEVER))
        body.get_first_child().set_hexpand(False)
        self.split_path = columns.path().with_name('pane-ratio')
        self.split_timer = None
        self.split_ready = False
        self.grid = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL, wide_handle=True,
                              hexpand=True, vexpand=True, css_classes=['file-split'])
        # Let the splitter shrink past a notebook's natural toolbar minimum.
        # Keep every control reachable in narrow panes by scrolling horizontally.
        stacks = [Gtk.Box(orientation=Gtk.Orientation.VERTICAL, homogeneous=True, spacing=5)
                  for _ in range(2)]
        self.pane_columns = [Gtk.ScrolledWindow(
            child=stack, min_content_width=190, vscrollbar_policy=Gtk.PolicyType.NEVER,
            hscrollbar_policy=Gtk.PolicyType.AUTOMATIC) for stack in stacks]
        self.grid.set_start_child(self.pane_columns[0])
        self.grid.set_end_child(self.pane_columns[1])
        self.grid.set_shrink_start_child(False)
        self.grid.set_shrink_end_child(False)
        self.grid.add_tick_callback(self.restore_split)
        self.grid.connect('notify::position', self.split_changed)
        self.view_path = columns.path().with_name('view.json')
        try:
            settings = json.loads(self.view_path.read_text())
        except (OSError, ValueError):
            settings = {}
        if not isinstance(settings, dict):
            settings = {}
        count = settings.get('panes')
        if type(count) is not int or count not in self.layouts:
            count = 2
        modes = settings.get('tiles')
        if not isinstance(modes, list) or len(modes) != 4 or not all(type(m) is bool for m in modes):
            modes = [True, False, False, False]
        self.tile_modes = modes
        visible = settings.get('preview') is not False
        self.preview = Preview(self, _)
        self.preview.set_visible(visible)
        self.preview_toggle = Gtk.ToggleButton(icon_name='sidebar-show-right-symbolic',
            tooltip_text=_('Vorschau')+' (F3)', active=visible)
        self.preview_toggle.connect('toggled', self.toggle_preview)
        right.append(self.preview_toggle)
        splitter = Gtk.Paned(hexpand=True, wide_handle=True)
        splitter.set_start_child(self.grid)
        splitter.set_end_child(self.preview)
        splitter.set_resize_end_child(False)
        splitter.set_shrink_end_child(False)
        splitter.set_shrink_start_child(False)
        body.append(splitter)
        self.closed_tabs = deque(maxlen=20)
        self.books = []
        for i in range(4):
            book = Gtk.Notebook(scrollable=True)
            self.books.append(book)
            stacks[i%2].append(book)
            book.set_action_widget(button('list-add-symbolic', _('Neuer Tab'),
                lambda b=book: self.add_tab(b, self.tab(b).place or HOME)), Gtk.PackType.END)
            book.connect_after('switch-page', lambda b, *_: self.choose(b))
        self.active = self.books[0]
        self.layout(count)
        self.choose(self.books[0])
        self.monitor = Gio.VolumeMonitor.get()
        self.signals = []
        self.connect('unrealize', self.cleanup)
        for signal in ('mount-added','mount-removed','volume-added','volume-removed','volume-changed','mount-changed'):
            self.signals.append(self.monitor.connect(signal, self.sidebar))
        self.sidebar()
        self.progress = Gtk.Label(xalign=0, visible=False)
        shell.append(self.progress)
        self.queue = transfers.Queue(self, _)
        shell.append(self.queue)
        footer = box(spacing=0)
        footer.add_css_class('footer')
        self.help_button = Gtk.Button(label='F1   '+_('Hilfe'), hexpand=True, css_classes=['flat'])
        self.help_button.connect('clicked', lambda *_: self.shortcuts())
        footer.append(self.help_button)
        for n, (text, fn) in enumerate([(_('Umbenennen'), self.rename), (_('Vorschau'), lambda: self.preview_toggle.set_active(not self.preview_toggle.get_active())),
                (_('Bearbeiten'), self.edit), (_('Kopieren'), lambda: self.transfer(False)),
                (_('Verschieben'), lambda: self.transfer(True)), (_('Neuer Ordner'), self.mkdir),
                (_('Löschen'), self.trash)], 2):
            key = Gtk.Button(label=f'F{n}   {text}', hexpand=True, css_classes=['flat'])
            key.connect('clicked', lambda widget, action=fn: action())
            footer.append(key)
        shell.append(footer)
        keys = Gtk.EventControllerKey()
        keys.connect('key-pressed', self.key)
        self.add_controller(keys)

    def restore_split(self, pane, clock):
        width = sum(col.get_width() for col in self.pane_columns)
        if width <= 0 or not self.pane_columns[1].get_visible():
            return True
        try:
            ratio = float(self.split_path.read_text())
            if not 0 < ratio < 1:
                ratio = 0.5
        except (OSError, ValueError):
            ratio = 0.5
        pane.set_position(round(width * ratio))
        self.split_ready = True
        return False

    def split_changed(self, pane, prop):
        if not self.split_ready or not self.pane_columns[1].get_visible():
            return
        if self.split_timer:
            GLib.source_remove(self.split_timer)
        self.split_timer = GLib.timeout_add(300, self.save_split)

    def save_split(self):
        self.split_timer = None
        left = self.grid.get_position()
        right = sum(col.get_width() for col in self.pane_columns) - left
        if left > 0 and right > 0 and self.pane_columns[1].get_visible():
            try:
                self.split_path.parent.mkdir(parents=True, exist_ok=True)
                GLib.file_set_contents(str(self.split_path), str(left/(left+right)).encode())
            except (OSError, GLib.Error) as exc:
                print(exc, file=sys.stderr)
        return False

    def zoom_changed(self, adjustment):
        percent = round(adjustment.get_value())
        for tile in list(self.image_tiles):
            panels.resize_image(tile, percent)
        if self.zoom_timer:
            GLib.source_remove(self.zoom_timer)
        self.zoom_timer = GLib.timeout_add(300, self.save_zoom)

    def save_zoom(self):
        self.zoom_timer = None
        try:
            self.zoom_path.parent.mkdir(parents=True, exist_ok=True)
            GLib.file_set_contents(str(self.zoom_path), str(round(self.zoom.get_value())).encode())
        except (OSError, GLib.Error) as exc:
            print(exc, file=sys.stderr)
        return False

    def set_columns(self, keys):
        self.visible_fields = self.column_layout.visible = keys
        for book in self.books:
            for i in range(book.get_n_pages()):
                page = book.get_nth_page(i)
                if page.sort_key != 'name' and page.sort_key not in keys:
                    page.sort_by('name')
                page.columns.refresh()
                page.listing.set_factory(details_factory(self.column_layout, page))
        self.save_columns()

    def save_columns(self):
        try:
            self.column_layout.save()
        except (OSError, GLib.Error) as exc:
            self.message(str(exc))

    def options(self):
        menu = Gtk.Popover()
        parent = self.options_button
        menu.set_parent(parent)
        choices = box(True)
        menu.set_child(choices)
        for text, action in [(_('Versteckte Dateien'), self.toggle), (_('Aktualisieren'), self.tab().refresh),
                             (_('Ansicht wechseln'), self.tab().flip), (_('Eigenschaften'), self.tab().properties),
                             (_('Geschlossenen Tab wieder öffnen'), self.reopen_tab),
                             (_('Ordner synchronisieren'), self.synchronize),
                             (_('Doppelte Dateien finden'), self.duplicates),
                             (_('Speicherplatzanalyse'), self.usage),
                             (_('Über Voyager und Lizenz'), self.about)]:
            b = Gtk.Button(label=text, css_classes=['flat'])
            if action == self.reopen_tab:
                b.set_sensitive(bool(self.closed_tabs))
            b.connect('clicked', lambda widget, fn=action: (menu.popdown(), fn()))
            choices.append(b)
        menu.connect('closed', lambda widget: widget.unparent())
        menu.popup()

    def about(self):
        dialog = Gtk.AboutDialog(transient_for=self, modal=True,
            program_name="Aphenaris Voyager", version="0.4.19",
            logo_icon_name="local.aphenaris.Voyager",
            copyright="© 2026 N. Jander",
            comments=_("Programmcode und Bediengrafiken unter GPL-2.0-or-later. Handbuch unter CC BY 4.0."),
            license_type=Gtk.License.GPL_2_0)
        dialog.present()
        return dialog

    def external(self, args):
        try:
            subprocess.Popen(args)
        except OSError as exc:
            self.message(str(exc))

    def terminal(self):
        tab = self.tab()
        if self.writable(tab):
            self.external(['gnome-terminal', '--working-directory='+tab.place.get_path()])

    def shortcuts(self):
        dialog = Gtk.Dialog(title=_('Tastenkombinationen'), transient_for=self, modal=True,
                            destroy_with_parent=True, default_width=590, default_height=620)
        dialog.add_button(_('Schließen'), Gtk.ResponseType.CLOSE)
        dialog.connect('response', lambda widget, *_: widget.destroy())
        content = box(True, spacing=8)
        for edge in ('start', 'end', 'top', 'bottom'):
            getattr(content, 'set_margin_'+edge)(18)
        scroll = Gtk.ScrolledWindow(child=content, vexpand=True, hscrollbar_policy=Gtk.PolicyType.NEVER)
        dialog.get_content_area().append(scroll)

        def heading(title):
            content.append(Gtk.Label(label=title, xalign=0, margin_top=8, css_classes=['heading']))

        def row(keys, description):
            line = box(spacing=16)
            line.append(Gtk.Label(label=keys, xalign=0, width_chars=17, css_classes=['shortcut-key']))
            line.append(Gtk.Label(label=description, xalign=0, wrap=True, hexpand=True))
            content.append(line)

        row(_('Strg+F'), _('Namen im aktiven Tab filtern. * steht für beliebig viele Zeichen, ? für eines, [a-z] für einen Bereich.'))
        row('Enter / Esc', _('Unterordner durchsuchen / Suche zurücksetzen'))
        heading(_('Funktionstasten'))
        row('F1', _('Tastenkombinationen anzeigen'))
        row('F2', _('Auswahl umbenennen · bei mehreren Einträgen mit Vorschau'))
        row(_('Leertaste'), _('Schnellansicht öffnen oder schließen (Esc)'))
        row('F3', _('Vorschau ein- oder ausblenden'))
        row('F4', _('Ausgewählte lokale Datei im Texteditor öffnen'))
        row('F5', _('In den Nachbarbereich kopieren'))
        row('F6', _('In den Nachbarbereich verschieben'))
        row('F7', _('Neuen Ordner erstellen'))
        row(_('F8 / Entf'), _('Auswahl nach Bestätigung in den Papierkorb verschieben'))
        row('', _('Bei nur einem Bereich kopiert F5 in die Zwischenablage und F6 schneidet aus. Mit Strg+V einfügen.'))
        heading(_('Dateien und Auswahl'))
        row(_('Warteschlange'), _('Aufträge unten aufklappen, pausieren oder fortsetzen. Wartende Aufträge lassen sich entfernen.'))
        row(_('Speicherplatzanalyse'), _('Aktuellen Ordner über Optionen oder ein Laufwerk über das Diagrammsymbol analysieren.'))
        row(_('Prüfsummen'), _('Rechtsklick auf eine oder zwei lokale Dateien zum Berechnen und Vergleichen.'))
        row(_('Rechtsklick'), _('Komprimieren oder ein Archiv in einen neuen Unterordner entpacken.'))
        row(_('Strg+C'), _('Auswahl kopieren'))
        row(_('Strg+X'), _('Auswahl ausschneiden'))
        row(_('Strg+V'), _('Im aktuellen Ordner einfügen'))
        row(_('Strg+A'), _('Alle sichtbaren Einträge auswählen'))
        row(_('Alt+Eingabe'), _('Eigenschaften eines Eintrags anzeigen'))
        heading(_('Ordner und Tabs'))
        row(_('Strg+L'), _('Ordnerpfad bearbeiten'))
        row(_('Strg+T'), _('Aktuellen Ordner in einem neuen Tab öffnen'))
        row(_('Strg+Umschalt+T'), _('Geschlossenen Tab wieder öffnen'))
        row(_('Strg+W'), _('Aktiven Tab schließen, wenn weitere Tabs offen sind'))
        row(_('Strg+H'), _('Versteckte Dateien ein- oder ausblenden'))
        heading(_('Maus und Tastatur'))
        row(_('Strg+Klick'), _('Eintrag zur Auswahl hinzufügen oder daraus entfernen'))
        row(_('Umschalt+Klick'), _('Zusammenhängenden Bereich auswählen'))
        row(_('Strg+Ziehen'), _('Beim Ablegen kopieren'))
        row(_('Umschalt+Ziehen'), _('Beim Ablegen verschieben'))
        dialog.present()

    def edit(self):
        tab = self.tab()
        pair = tab.selected()
        if pair and self.writable(tab) and pair[1] == Gio.FileType.REGULAR:
            self.external(['gnome-text-editor', '--', pair[0].get_path()])

    def save_view(self):
        for i, book in enumerate(self.books):
            page = self.tab(book)
            if page:
                self.tile_modes[i] = page.view is page.tiles
        settings = dict(preview=self.preview_toggle.get_active(),
                        panes=sum(book.get_visible() for book in self.books),
                        tiles=self.tile_modes)
        try:
            self.view_path.parent.mkdir(parents=True, exist_ok=True)
            GLib.file_set_contents(str(self.view_path), json.dumps(settings).encode())
        except (OSError, GLib.Error) as exc:
            print(exc, file=sys.stderr)

    def toggle_preview(self, button):
        self.preview.set_visible(button.get_active())
        self.save_view()
        self.preview.update()

    def cleanup(self, *args):
        self.save_view()
        if self.split_timer:
            GLib.source_remove(self.split_timer)
            self.save_split()
        if self.zoom_timer:
            GLib.source_remove(self.zoom_timer)
            self.save_zoom()
        self.preview.shutdown()
        self.thumbs.shutdown(wait=False, cancel_futures=True)
        for handler in self.signals:
            self.monitor.disconnect(handler)
        self.signals.clear()
        for book in self.books:
            for i in range(book.get_n_pages()):
                page = book.get_nth_page(i)
                page.cancel()
                if page.columns.menu.get_parent():
                    page.columns.menu.unparent()
                if page.popup.get_parent():
                    page.popup.unparent()

    def key(self, controller, key, code, mods):
        if key in (Gdk.KEY_Delete, Gdk.KEY_KP_Delete) and not (mods & Gtk.accelerator_get_default_mod_mask()):
            if isinstance(self.get_focus(), (Gtk.Editable, Gtk.TextView)):
                return False
            self.trash()
            return True
        if mods & Gdk.ModifierType.ALT_MASK and key in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            self.tab().properties()
            return True
        if (key in (Gdk.KEY_T, Gdk.KEY_t) and
                (mods & Gtk.accelerator_get_default_mod_mask()) ==
                (Gdk.ModifierType.CONTROL_MASK | Gdk.ModifierType.SHIFT_MASK)):
            self.reopen_tab()
            return True
        if mods & Gdk.ModifierType.CONTROL_MASK:
            if key == Gdk.KEY_f:
                self.tab().search.grab_focus()
                self.tab().search.select_region(0, -1)
                return True
            if key in (Gdk.KEY_c, Gdk.KEY_x, Gdk.KEY_v) and not isinstance(self.get_focus(), (Gtk.Editable, Gtk.TextView)):
                page = self.tab()
                if key in (Gdk.KEY_c, Gdk.KEY_x):
                    page.copy_files(key == Gdk.KEY_x)
                else:
                    page.paste_files(page.place)
                return True
            if key == Gdk.KEY_a and not isinstance(self.get_focus(), (Gtk.Editable, Gtk.TextView)):
                self.tab().selection.select_all()
            elif key == Gdk.KEY_l:
                self.tab().edit_path()
            elif key == Gdk.KEY_t:
                self.add_tab(self.active, self.tab().place or HOME)
            elif key == Gdk.KEY_w:
                self.tab().close()
            elif key == Gdk.KEY_h:
                self.toggle()
            else:
                return False
            return True
        if key == Gdk.KEY_F1:
            self.shortcuts()
            return True
        if key == Gdk.KEY_F3:
            self.preview_toggle.set_active(not self.preview_toggle.get_active())
            return True
        actions = {Gdk.KEY_F2: self.rename, Gdk.KEY_F4: self.edit, Gdk.KEY_F5: lambda: self.transfer(False), Gdk.KEY_F6: lambda: self.transfer(True),
                   Gdk.KEY_F7: self.mkdir, Gdk.KEY_F8: self.trash}
        if key in actions:
            actions[key]()
            return True
        return False

    def toggle(self):
        self.hidden = not self.hidden
        for book in self.books:
            for i in range(book.get_n_pages()):
                book.get_nth_page(i).refresh()

    def layout(self, count):
        if count == 1 and self.split_timer:
            GLib.source_remove(self.split_timer)
            self.save_split()
        self.pane_columns[1].set_visible(count > 1)
        for size, b in self.layouts.items():
            (b.add_css_class if size == count else b.remove_css_class)('chosen')
        for i, book in enumerate(self.books):
            book.set_visible(i < count)
            if i < count and not book.get_n_pages():
                self.add_tab(book, HOME)
        if not self.active.get_visible():
            self.choose(self.books[0])

    def choose(self, book):
        self.active.remove_css_class('active')
        self.active = book
        book.add_css_class('active')
        if self.tab():
            self.search_stack.set_visible_child(self.tab().search)
        self.preview.update()
        GLib.idle_add(self.mark_place)

    def tab(self, book=None):
        book = book or self.active
        return book.get_nth_page(book.get_current_page())

    def reopen_tab(self):
        if not self.closed_tabs:
            return
        saved = self.closed_tabs.pop()
        book = self.books[saved.pane]
        if not book.get_visible():
            book = self.active
        page = self.add_tab(book, None)
        book.reorder_child(page, min(saved.index, book.get_n_pages() - 1))
        self.choose(book)
        if saved.tiles != (page.view is page.tiles):
            page.flip()
        if saved.sort_key in self.visible_fields or saved.sort_key == 'name':
            page.sort_key, page.descending = saved.sort_key, saved.descending
            page.columns.indicate(page.sort_key, page.descending)
        page.history = list(saved.history)
        page.restoring = saved
        page.go(page.history[saved.position], saved.position)
        return page

    def add_tab(self, book, file):
        page = Tab(self, book)
        index = book.append_page(page, page.header)
        book.set_tab_reorderable(page, True)
        book.set_current_page(index)
        if file:
            page.go(file)
        return page

    def message(self, text, action=None, confirm=None, entry=None):
        dialog = Gtk.Dialog(transient_for=self, modal=True, title='Aphenaris Voyager')
        area = dialog.get_content_area()
        for edge in ('start','end','top','bottom'):
            getattr(area, 'set_margin_'+edge)(20)
        area.append(Gtk.Label(label=text, wrap=True, max_width_chars=58, selectable=True))
        if entry:
            area.append(entry)
        if action:
            dialog.add_button(_('Abbrechen'), Gtk.ResponseType.CANCEL)
        dialog.add_button(confirm or _('Schließen'), Gtk.ResponseType.OK)
        def response(d, result):
            args = ()
            if entry is not None:
                args = (entry.get_text(),)
                # GTK 4.18 may still be binding the Wayland text-input manager
                # on the first focus. Complete that round trip while the entry
                # is alive so focus-out can clear the current IM context.
                display = d.get_display()
                if display.__gtype__.name == 'GdkWaylandDisplay':
                    display.sync()
            d.destroy()
            if result == Gtk.ResponseType.OK and action:
                action(*args)
        dialog.connect('response', response)
        dialog.present()
        return dialog

    def mark_place(self):
        tab = self.tab()
        if not tab:
            return False
        for path, widget in self.links.items():
            parent = Gio.File.new_for_path(path)
            match = tab.place and (tab.place.equal(parent) or (path != HOME.get_path() and tab.place.has_prefix(parent)))
            (widget.add_css_class if match else widget.remove_css_class)('current')
        return False

    def sidebar(self, *args):
        self.links.clear()
        while self.side.get_first_child():
            self.side.remove(self.side.get_first_child())
        def heading(name):
            self.side.append(Gtk.Label(label=name, xalign=0, margin_top=12, margin_start=10, css_classes=['heading']))
        def link(name, icon, fn, eject=None):
            row = box()
            b = button(icon, name, fn, True)
            b.set_hexpand(True)
            label = b.get_child().get_last_child()
            label.set_ellipsize(Pango.EllipsizeMode.END)
            label.set_max_width_chars(17)
            row.append(b)
            if eject:
                row.append(button('media-eject-symbolic', _('Aushängen'), eject))
            self.side.append(row)
            return b
        if self.marks.favorites:
            heading(_('Favoriten'))
            for path in self.marks.favorites:
                fav = link(os.path.basename(path) or '/', 'starred-symbolic',
                           lambda p=path: self.tab().go(Gio.File.new_for_path(p)))
                fav.set_tooltip_text(path)
                color = self.marks.colors.get(path)
                if color:
                    fav.get_child().get_first_child().set_from_gicon(bookmarks.ICONS[color])
                fav.get_parent().append(button('window-close-symbolic', _('Aus Favoriten entfernen'),
                                               lambda p=path: self.marks.toggle(self, p)))
                self.links[path] = fav
        heading(_('Orte'))
        link(_('Dateisystem /'), 'drive-harddisk-symbolic', lambda: self.tab().go(Gio.File.new_for_path('/')))
        self.links[HOME.get_path()] = link(_('Persönlicher Ordner'), 'user-home-symbolic', lambda: self.tab().go(HOME))
        for kind in ('DESKTOP','DOCUMENTS','DOWNLOAD','PICTURES','MUSIC','VIDEOS'):
            path = GLib.get_user_special_dir(getattr(GLib.UserDirectory, 'DIRECTORY_'+kind))
            if path and path != HOME.get_path():
                icon = 'user-desktop-symbolic' if kind == 'DESKTOP' else 'folder-'+kind.lower()+'-symbolic'
                self.links[path] = link(os.path.basename(path), icon, lambda p=path: self.tab().go(Gio.File.new_for_path(p)))
        link(_('Papierkorb'), 'user-trash-symbolic', lambda: self.tab().go(Gio.File.new_for_uri('trash:///')))
        def meter(file, drive):
            if file.is_native():
                chart = Gtk.Button(tooltip_text=_('Speicherplatzanalyse'), css_classes=['flat'],
                                   child=Gtk.Image.new_from_file(str(BASE/'usage.svg')))
                chart.connect('clicked', lambda *_: self.usage(file))
                drive.get_parent().append(chart)
            size = Gtk.Label(xalign=0, css_classes=['capacity'], ellipsize=Pango.EllipsizeMode.END)
            bar = Gtk.ProgressBar()
            for widget in (size, bar):
                widget.set_margin_start(34)
                widget.set_margin_end(12)
                widget.set_visible(False)
                self.side.append(widget)
            def loaded(free, total):
                size.set_text(GLib.format_size(free)+' '+_('von')+' '+GLib.format_size(total)+' '+_('frei'))
                bar.set_fraction(max(0, 1-free/total))
                size.set_visible(True)
                bar.set_visible(True)
            panels.capacity(file, loaded)
        heading(_('Laufwerke'))
        root = Gio.File.new_for_path('/')
        drive = link('System', 'drive-harddisk-symbolic', lambda: self.tab().go(root))
        meter(root, drive)
        for m in self.monitor.get_mounts():
            if not m.is_shadowed():
                drive = link(m.get_name(), 'drive-harddisk-symbolic', lambda mount=m: self.tab().go(mount.get_root()),
                     (lambda mount=m: self.volume(mount, False)) if m.can_unmount() else None)
                meter(m.get_root(), drive)
        for v in self.monitor.get_volumes():
            if not v.get_mount() and v.can_mount():
                link(v.get_name(), 'drive-removable-media-symbolic', lambda vol=v: self.volume(vol, True))
        heading(_('Netzwerk'))
        link(_('Netzwerk'), 'network-workgroup-symbolic', lambda: self.tab().go(Gio.File.new_for_uri('network:///')))

    def volume(self, device, mount):
        page = self.tab()
        def done(obj, result):
            try:
                if mount:
                    obj.mount_finish(result)
                    if obj.get_mount() and page.get_parent():
                        page.go(obj.get_mount().get_root())
                else:
                    obj.unmount_with_operation_finish(result)
            except GLib.Error as exc:
                self.message(exc.message)
        op = Gtk.MountOperation.new(self)
        if mount:
            device.mount(FLAGS, op, None, done)
        else:
            device.unmount_with_operation(Gio.MountUnmountFlags.NONE, op, None, done)

    def work(self, job, reveal=None):
        if self.busy:
            return
        self.busy = True
        self.progress.set_visible(True)
        self.progress.set_text(_('Dateioperation läuft …'))
        def finish(error, callback=None):
            self.busy = False
            self.progress.set_visible(False)
            if error:
                self.message(error)
            elif callable(callback):
                callback()
                if getattr(callback, "skip_refresh", False):
                    return
            for book in self.books:
                if book.get_visible():
                    tab = self.tab(book)
                    if not error and reveal and tab is reveal[0] and tab.place.equal(reveal[1]):
                        tab.go(tab.place, tab.position, reveal=reveal[2])
                    else:
                        tab.refresh()
        def run():
            try:
                callback = job()
            except Exception as exc:
                GLib.idle_add(finish, str(exc))
            else:
                GLib.idle_add(finish, None, callback)
        threading.Thread(target=run).start()

    def can_transfer(self):
        return not self.busy or bool(self.queue.jobs)

    def writable(self, page, transfer=False):
        if (self.busy and not (transfer and self.can_transfer())) or page.pending or not page.place:
            return False
        if not page.place.is_native():
            self.message(_('Dateiänderungen sind nur im normalen lokalen Modus verfügbar.'))
            return False
        return True

    def rename(self, page=None):
        page = page if page is not None else self.tab()
        if not self.writable(page):
            return
        import batchrename
        files = page.selected_files()
        if len(files) > 1:
            if any(not f.is_native() or not f.get_parent().equal(files[0].get_parent()) for f in files):
                self.message(_('Bitte Dateien aus demselben Ordner auswählen.'))
                return
            return batchrename.show(self, [Path(f.get_path()) for f in files], _)
        selected = page.selected()
        if not selected:
            self.message(_('Bitte genau eine Datei oder einen Ordner auswählen.'))
            return
        source, kind = selected
        old = source.get_basename()
        entry = Gtk.Entry(text=old, width_chars=36, activates_default=True)
        def apply(name):
            if not name.strip() or '/' in name or name in ('.', '..', old):
                return
            parent = source.get_parent()
            target = parent.get_child(name)
            def change():
                batchrename.move(source.get_path(), target.get_path())
                return lambda: self.marks.moved(self, [(Path(source.get_path()), Path(target.get_path()))])
            self.work(change, (page, parent, name))
        self.message(_('Umbenennen'), apply, _('Umbenennen'), entry)
        dialog = entry.get_root()
        dialog.set_default_response(Gtk.ResponseType.OK)
        ok = dialog.get_widget_for_response(Gtk.ResponseType.OK)
        def validate(*_):
            name = entry.get_text()
            ok.set_sensitive(bool(name.strip()) and name not in ('.', '..', old) and '/' not in name)
        entry.connect('changed', validate)
        validate()
        entry.grab_focus()
        end = len(old) if kind == DIR else len(os.path.splitext(old)[0])
        entry.select_region(0, end)

    def mkdir(self, page=None, parent=None):
        page = page if page is not None else self.tab()
        if not self.writable(page):
            return
        parent = parent if parent is not None else page.place
        entry = Gtk.Entry()
        def create(name):
            if not name or '/' in name or name in ('.','..'):
                self.message(_('Ungültiger Ordnername'))
                return
            self.work(lambda: parent.get_child(name).make_directory(None))
        self.message(parent.get_parse_name(), create, _('Neuer Ordner'), entry)

    def usage(self, folder=None):
        import diskusage
        folder = folder or self.tab().place
        if not folder or not folder.is_native():
            self.message(_('Bitte einen lokalen Ordner auswählen.'))
            return
        return diskusage.show(self, Path(folder.get_path()), _)

    def duplicates(self):
        import duplicates
        page = self.tab()
        if not page.place or page.pending or not page.place.is_native() or page.is_admin():
            self.message(_('Bitte einen lokalen Zielordner auswählen.'))
            return
        return duplicates.show(self, Path(page.place.get_path()), _)

    def synchronize(self):
        from syncdialog import SyncDialog
        index = self.books.index(self.active) // 2 * 2
        pair = self.books[index:index+2]
        if not pair[1].get_visible():
            self.message(_('Bitte zwei Dateibereiche öffnen.'))
            return
        tabs = [self.tab(book) for book in pair]
        if all(self.writable(tab) for tab in tabs):
            SyncDialog(self, [tab.place.get_path() for tab in tabs], _)

    def transfer(self, move):
        page = self.tab()
        files = page.selected_files()
        if not files or not self.writable(page, transfer=True):
            return
        other = self.books[self.books.index(self.active)^1]
        if not other.get_visible():
            page.copy_files(move)
            return
        dest = self.tab(other)
        if not self.writable(dest, transfer=True):
            return
        self.transfer_files(files, dest.place, move)

    def transfer_files(self, files, destination, move, done=None):
        if not self.can_transfer() or not files or not destination or not destination.is_native():
            return False
        if any(not f.is_native() or not f.get_parent() for f in files):
            self.message(_('Bitte lokale Dateien oder Ordner kopieren.'))
            return False

        self.queue.add(transfers.Job(files, destination, move, done))
        return True

    def perform_transfer(self, job):
        files, destination, move = job.files, job.destination, job.move
        pairs, reserved = [], set()
        folder = Path(destination.get_path()).resolve(strict=True)
        for source in files:
            src = Path(source.get_path())
            same = src.parent.resolve() == folder
            if move and same:
                continue
            if not src.is_symlink() and src.is_dir() and folder.is_relative_to(src.resolve()):
                raise ValueError(_('Ziel liegt im Quellordner.'))
            target = folder / src.name
            if os.path.lexists(target) or target in reserved:
                if not same and not job.keep_both:
                    raise transfers.Conflict(target.name)
                suffix = '' if src.is_dir() else src.suffix
                stem = src.name.removesuffix(suffix)
                n = 2
                while os.path.lexists(target) or target in reserved:
                    target = folder / f'{stem} ({n}){suffix}'
                    n += 1
            reserved.add(target)
            pairs.append((source, Gio.File.new_for_path(str(target))))
        for source, target in pairs:
            job.step(source.get_path())
            if move:
                move_entry(source, target, job)
                job.moved.append((Path(source.get_path()), Path(target.get_path())))
            else:
                copy_entry(source, target, job=job)

    def trash(self):
        page = self.tab()
        files = page.selected_files()
        if files and self.writable(page):
            def perform():
                for file in files:
                    file.trash(None)
            self.message(selection_text(files), lambda: self.work(perform),
                         _('In den Papierkorb verschieben'))


def from_desktop(files):
    desktop = GLib.get_user_special_dir(GLib.UserDirectory.DIRECTORY_DESKTOP)
    if not desktop:
        return False
    root = Gio.File.new_for_path(desktop)
    return bool(files) and all(f.is_native() and f.get_parent() and f.get_parent().equal(root)
                               for f in files)


def drag_action(files, destination, mods):
    if mods & Gdk.ModifierType.CONTROL_MASK:
        return Gdk.DragAction.COPY
    if mods & Gdk.ModifierType.SHIFT_MASK:
        return Gdk.DragAction.MOVE
    try:
        device = os.stat(destination.get_path()).st_dev
        if files and all(f.is_native() and os.lstat(f.get_path()).st_dev == device for f in files):
            return Gdk.DragAction.MOVE
    except OSError:
        pass
    return Gdk.DragAction.COPY


def selection_text(files):
    names = [f.get_parse_name() for f in files[:8]]
    if len(files)>8:
        names.append('…')
    return (_('%d ausgewählt') % len(files))+'\n'+'\n'.join(names)


def move_entry(source, target, job=None):
    import batchrename
    import errno
    try:
        batchrename.move(source.get_path(), target.get_path())
        return
    except OSError as exc:
        if exc.errno != errno.EXDEV:
            raise
    # Across filesystems, finish the entire copy before removing originals.
    copied = []
    copy_entry(source, target, copied, job)
    def unchanged(path, before):
        now = path.lstat()
        return (now.st_dev, now.st_ino, now.st_size, now.st_mtime_ns, now.st_ctime_ns) == (
            before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    for path, before, dest, after in copied:
        if job:
            job.step(str(path))
        if not unchanged(path, before) or not unchanged(dest, after):
            raise OSError(_('Quelle wurde während des Kopierens geändert.') + ' ' + str(path))
    for path, before, dest, after in copied:
        if job:
            job.step(str(path))
        if not unchanged(dest, after):
            raise OSError(_('Ziel wurde während des Kopierens geändert.') + ' ' + str(dest))
        if stat.S_ISDIR(before.st_mode):
            path.rmdir()  # Never remove new files added while copying.
        elif unchanged(path, before):
            path.unlink()
        else:
            raise OSError(_('Quelle wurde während des Kopierens geändert.') + ' ' + str(path))


def copy_entry(source, target, copied=None, job=None):
    flags = Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS
    if job is None and source.query_file_type(flags, None) != DIR:
        return _copy_entry(source, target, copied)
    final = Path(target.get_path())
    # Publish only complete trees. The private parent keeps partial data hidden.
    with tempfile.TemporaryDirectory(prefix='.voyager-', dir=final.parent) as tmp:
        stage = Path(tmp) / 'tree'
        staged = Gio.File.new_for_path(str(stage))
        _copy_entry(source, staged, copied, job)
        staged.move(target, Gio.FileCopyFlags.NOFOLLOW_SYMLINKS |
                    Gio.FileCopyFlags.NO_FALLBACK_FOR_MOVE, None, None)
        if copied is not None:
            for i, (path, before, dest, after) in enumerate(copied):
                new = final / dest.relative_to(stage)
                if dest == stage:
                    # Renaming the root changes its ctime, never its identity.
                    current = new.lstat()
                    if not os.path.samestat(after, current):
                        raise OSError(_('Ziel wurde während des Kopierens geändert.') + ' ' + str(new))
                    after = current
                copied[i] = path, before, new, after


def _copy_entry(source, target, copied, job=None):
    if job:
        job.step(source.get_path())
    if copied is not None:
        path = Path(source.get_path())
        before = path.lstat()
    flags = Gio.FileQueryInfoFlags.NOFOLLOW_SYMLINKS
    kind = source.query_file_type(flags, None)
    if kind == DIR:
        os.mkdir(target.get_path(), 0o700)
        children = source.enumerate_children('standard::name', flags, None)
        try:
            while (child := children.next_file(None)):
                name = child.get_name()
                _copy_entry(source.get_child(name), target.get_child(name), copied, job)
        finally:
            children.close(None)
        src = os.lstat(source.get_path())
        dst = os.lstat(target.get_path())
        mode = src.st_mode & 0o777
        # ACL group bits are a mask. Restore the ACL before opening that mask.
        acl = 'system.posix_acl_access'
        attrs = os.listxattr(source.get_path())
        if (src.st_uid, src.st_gid) == (dst.st_uid, dst.st_gid):
            for key in (acl, 'system.posix_acl_default'):
                if key in attrs:
                    os.setxattr(target.get_path(), key, os.getxattr(source.get_path(), key))
        if (src.st_gid != dst.st_gid or
                (acl in attrs and src.st_uid != dst.st_uid) or
                (acl not in attrs and acl in os.listxattr(target.get_path()))):
            mode &= 0o707
        os.chmod(target.get_path(), mode)
    elif job and kind == Gio.FileType.REGULAR:
        job.copy_file(source, target)
    elif kind in (Gio.FileType.REGULAR, Gio.FileType.SYMBOLIC_LINK):
        source.copy(target, Gio.FileCopyFlags.NOFOLLOW_SYMLINKS, None, None)
    else:
        raise ValueError(_('Nicht unterstützter Dateityp: ') + source.get_parse_name())
    if copied is not None:
        dest = Path(target.get_path())
        copied.append((path, before, dest, dest.lstat()))


def start(app):
    for win in app.get_windows():
        if isinstance(win, Window):
            win.present()
            return win
    css = Gtk.CssProvider()
    css.load_from_path(str(BASE/'style.css'))
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), css, 800)
    Gtk.Settings.get_default().set_property('gtk-application-prefer-dark-theme', True)
    win = Window(app)
    win.present()
    return win


def show_location(app, file, method='Open'):
    if file.get_uri_scheme() == 'admin':
        return
    fresh = not app.get_windows()
    win = start(app)
    book = win.active
    if fresh:
        page = win.tab(book)
    else:
        page = win.add_tab(book, None)
    if method == 'ShowFolders':
        page.go(file)
        return
    if method == 'ShowItemProperties':
        properties.Properties(win, file, Gio.FileInfo(), _).present()
    def ready(source, result):
        try:
            info = source.query_info_finish(result)
        except GLib.Error as exc:
            if page.get_parent():
                win.message(exc.message)
            return
        if not page.get_parent():
            return
        if source.get_parent() and (method != 'Open' or info.get_file_type() != DIR):
            page.go(source.get_parent(), reveal=source.get_basename())
        else:
            page.go(source)
    if method == 'ShowItems' and file.get_parent():
        page.go(file.get_parent(), reveal=file.get_basename())
    else:
        file.query_info_async('standard::type', Gio.FileQueryInfoFlags.NONE, GLib.PRIORITY_DEFAULT, None, ready)


def open_files(app, files, count, hint):
    for file in files:
        show_location(app, file, "ShowItems" if hint == "select" else "Open")


BUS = 'org.freedesktop.FileManager1'
INTERFACE = Gio.DBusNodeInfo.new_for_xml("""<node>
<interface name="org.freedesktop.FileManager1">
<method name="ShowFolders"><arg type="as" direction="in"/><arg type="s" direction="in"/></method>
<method name="ShowItems"><arg type="as" direction="in"/><arg type="s" direction="in"/></method>
<method name="ShowItemProperties"><arg type="as" direction="in"/><arg type="s" direction="in"/></method>
</interface></node>""")


def register_manager(app):
    service = Path(GLib.get_user_data_dir())/'dbus-1/services/org.freedesktop.FileManager1.service'
    if not service.is_file() or 'aphenaris-voyager' not in service.read_text():
        return
    conn = app.get_dbus_connection()
    def handle(connection, sender, path, interface, method, params, invocation):
        try:
            for uri in params.unpack()[0]:
                show_location(app, Gio.File.new_for_uri(uri), method)
            invocation.return_value(None)
        except Exception as exc:
            invocation.return_dbus_error('org.freedesktop.DBus.Error.Failed', str(exc))
    conn.register_object('/org/freedesktop/FileManager1', INTERFACE.interfaces[0], handle, None, None)
    app.owner = Gio.bus_own_name_on_connection(conn, BUS, Gio.BusNameOwnerFlags.NONE, None, None)


if __name__ == '__main__':
    if os.getuid() == 0:
        sys.exit(_('Bitte als normaler Benutzer starten.'))
    app = Gtk.Application(application_id='local.aphenaris.Voyager', flags=Gio.ApplicationFlags.HANDLES_OPEN)
    app.connect('startup', register_manager)
    app.connect('open', open_files)
    if len(sys.argv) == 3 and sys.argv[1] == '--select':
        item = Gio.File.new_for_commandline_arg(sys.argv[2])
        app.register(None)
        if app.get_is_remote():
            app.open([item], 'select')
            app.get_dbus_connection().flush_sync(None)
            sys.exit(0)
        def initial_selection(application):
            application.disconnect(first_activation)
            application.connect('activate', start)
            show_location(application, item, 'ShowItems')
        first_activation = app.connect('activate', initial_selection)
        sys.exit(app.run(sys.argv[:1]))
    app.connect('activate', start)
    sys.exit(app.run(sys.argv))
