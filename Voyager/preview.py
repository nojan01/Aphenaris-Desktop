# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import os
import stat
import subprocess
from concurrent.futures import ThreadPoolExecutor

import gi
gi.require_version('Gtk', '4.0')
gi.require_version('GdkPixbuf', '2.0')
from gi.repository import Gtk, Gdk, Gio, GLib, GdkPixbuf, Pango

LIMIT = 65536


def render(path, mime, edge=1200):
    """Read only a local regular file. Run outside the GTK main loop."""
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
    with os.fdopen(fd, 'rb') as stream:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            return None
        if mime == 'application/pdf':
            data = subprocess.run(
                ['/usr/bin/pdftoppm', '-singlefile', '-scale-to', '1200', '-png', '-'],
                stdin=stream, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=6, check=True).stdout
            source = Gio.MemoryInputStream.new_from_bytes(GLib.Bytes.new(data))
        elif mime.startswith('image/'):
            if info.st_size > 64 * 1024**2:
                return None
            source = Gio.UnixInputStream.new(fd, False)
        else:
            data = stream.read(LIMIT+1)
            if b'\0' in data:
                return None
            return data[:LIMIT].decode('utf-8', 'replace') + ('\n…' if len(data)>LIMIT else '')
        return GdkPixbuf.Pixbuf.new_from_stream_at_scale(source, edge, edge, True, None).apply_embedded_orientation()


class Preview(Gtk.Box):
    def __init__(self, win, translate):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=10, width_request=270)
        self.add_css_class('preview')
        self.win = win
        self.translate = translate
        self.pool = ThreadPoolExecutor(max_workers=2)
        self.timer = self.task = None
        self.serial = 0
        self.closed = False
        self.append(Gtk.Label(label=translate('Vorschau'), css_classes=['heading']))
        self.picture = Gtk.Picture(can_shrink=True, content_fit=Gtk.ContentFit.CONTAIN)
        self.text = Gtk.TextView(editable=False, cursor_visible=False, monospace=True,
                                 wrap_mode=Gtk.WrapMode.WORD_CHAR)
        self.stack = Gtk.Stack(vexpand=True)
        self.hint = Gtk.Label(wrap=True, max_width_chars=24, justify=Gtk.Justification.CENTER)
        self.stack.add_child(self.hint)
        self.stack.add_child(self.picture)
        self.scroll = Gtk.ScrolledWindow(child=self.text)
        self.stack.add_child(self.scroll)
        self.append(self.stack)
        self.name = Gtk.Label(ellipsize=Pango.EllipsizeMode.MIDDLE, max_width_chars=22)
        self.details = Gtk.Label(ellipsize=Pango.EllipsizeMode.END, max_width_chars=22,
                                 css_classes=['dim-label'])
        self.append(self.name)
        self.append(self.details)

    def shutdown(self):
        self.closed = True
        self.reset()
        self.pool.shutdown(wait=False, cancel_futures=True)

    def reset(self):
        self.serial += 1
        if self.timer:
            GLib.source_remove(self.timer)
            self.timer = None
        if self.task:
            self.task.cancel()
            self.task = None
        self.picture.set_paintable(None)
        self.text.get_buffer().set_text('')
        self.name.set_text('')
        self.details.set_text('')
        self.stack.set_visible_child(self.hint)
        self.hint.set_text(self.translate('Datei auswählen'))

    def update(self, *args):
        if self.closed:
            return
        self.reset()
        if self.get_visible():
            self.timer = GLib.timeout_add(125, self.load)

    def load(self, page=None):
        self.timer = None
        if page is None:
            page = self.win.tab()
        if not page or page.pending:
            return False
        if page.is_admin():
            self.hint.set_text(self.translate('Im Administratormodus deaktiviert'))
            return False
        pair = page.selected()
        if not pair:
            return False
        file, kind = pair
        info = page.single_info()
        mime = info.get_content_type() or ''
        self.name.set_text(info.get_display_name())
        self.details.set_text(GLib.format_size(info.get_size()) if kind == Gio.FileType.REGULAR else '')
        self.hint.set_text(self.translate('Keine Vorschau verfügbar'))
        if (not file.is_native() or info.get_is_symlink() or kind != Gio.FileType.REGULAR
                or not (mime.startswith(('image/', 'text/')) or mime == 'application/pdf'
                        or Gio.content_type_is_a(mime, 'text/plain'))):
            return False
        serial = self.serial
        self.hint.set_text('…')
        self.task = self.pool.submit(render, file.get_path(), mime)
        self.task.add_done_callback(lambda f: GLib.idle_add(self.show_result, serial, f))
        return False

    def show_result(self, serial, task):
        if serial != self.serial or self.closed:
            return False
        self.task = None
        try:
            value = task.result()
        except (OSError, GLib.Error, subprocess.SubprocessError, ValueError):
            value = None
        if isinstance(value, str):
            self.text.get_buffer().set_text(value, -1)
            self.scroll.get_vadjustment().set_value(0)
            self.stack.set_visible_child(self.scroll)
        elif value is not None:
            self.picture.set_paintable(Gdk.Texture.new_for_pixbuf(value))
            self.stack.set_visible_child(self.picture)
        else:
            self.hint.set_text(self.translate('Keine Vorschau verfügbar'))
        return False
