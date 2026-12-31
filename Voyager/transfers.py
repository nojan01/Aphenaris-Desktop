# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import os
import stat
import shutil
import threading
from collections import deque
from gi.repository import GLib, Gtk, Pango


class Conflict(Exception):
    pass


class Job:
    def __init__(self, files, destination, move, done):
        self.files = tuple(files)
        self.destination = destination
        self.move = move
        self.done = done
        self.keep_both = False
        self.gate = threading.Event()
        self.gate.set()
        self.progress = ('', 0, 0)
        self.moved = []

    def step(self, path, current=0, total=0):
        self.progress = (path, current, total)
        self.gate.wait()

    def copy_file(self, source, target):
        path = source.get_path()
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, 'rb') as src:
            before = os.fstat(fd)
            if not stat.S_ISREG(before.st_mode):
                raise OSError(path)
            with open(target.get_path(), 'xb') as dst:
                self.step(path, 0, before.st_size)
                while block := src.read(1024 * 1024):
                    dst.write(block)
                    self.step(path, dst.tell(), before.st_size)
            now = os.fstat(fd)
            if (before.st_size, before.st_mtime_ns, before.st_ctime_ns) != (
                    now.st_size, now.st_mtime_ns, now.st_ctime_ns):
                raise Changed(path)
        shutil.copystat(path, target.get_path(), follow_symlinks=False)
        mode = before.st_mode & 0o777
        if os.stat(target.get_path()).st_gid != before.st_gid:
            mode &= 0o707
        os.chmod(target.get_path(), mode)


class Changed(Exception):
    pass


class Queue(Gtk.Box):
    def __init__(self, owner, translate):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, visible=False)
        self.owner = owner
        self.tr = translate
        self.jobs = deque()
        self.timer = None
        self.details = Gtk.Expander(label=translate('Warteschlange'))
        self.append(self.details)
        self.scroll = Gtk.ScrolledWindow(max_content_height=170, propagate_natural_height=True)
        self.details.set_child(self.scroll)
        self.listing = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.scroll.set_child(self.listing)
        self.line = Gtk.Box(spacing=10, margin_start=10, margin_end=10)
        self.append(self.line)
        self.label = Gtk.Label(hexpand=True, xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE)
        self.bar = Gtk.ProgressBar(width_request=210, show_text=True, valign=Gtk.Align.CENTER)
        self.pause = Gtk.Button()
        self.pause.connect('clicked', lambda *_: self.toggle(self.jobs[0]))
        for widget in (self.label, self.bar, self.pause):
            self.line.append(widget)

    def toggle(self, job):
        if job.gate.is_set():
            job.gate.clear()
        else:
            job.gate.set()
        self.update()

    def update(self):
        if not self.jobs:
            return False
        _ = self.tr
        self.details.set_label(f"{_('Warteschlange')} ({len(self.jobs)})")
        for i, job in enumerate(self.jobs):
            active = job.gate.is_set()
            job.button.set_label(_('Pause') if active else _('Fortsetzen'))
            job.remove.set_visible(i > 0)
            job.button.set_visible(i > 0)
            title = _('Verschieben') if job.move else _('Kopieren')
            source = job.files[0].get_parse_name()
            if len(job.files) > 1:
                source += f' (+{len(job.files)-1})'
            text = f'{i+1}. {title}   {source} → {job.destination.get_parse_name()}'
            if job.title.get_text() != text:
                job.title.set_text(text)
                job.title.set_tooltip_text(text)
        return self.tick()

    def tick(self):
        if not self.jobs:
            return False
        _ = self.tr
        job = self.jobs[0]
        path, current, total = job.progress
        self.pause.set_label(job.button.get_label())
        self.label.set_text(job.title.get_text() if not path else
                            GLib.filename_display_name(path) + ' → ' + job.destination.get_parse_name())
        self.bar.set_fraction(min(1, current/total) if total else 0)
        self.bar.set_text(_('Pausiert') if not job.gate.is_set() else
                          (f'{current/total:.0%}' if total else _('In Bearbeitung …')))
        return True

    def discard(self, job):
        if job is not self.jobs[0]:
            self.jobs.remove(job)
            self.listing.remove(job.row)
            self.update()

    def add(self, job):
        job.row = Gtk.Box(spacing=8)
        job.title = Gtk.Label(hexpand=True, ellipsize=Pango.EllipsizeMode.MIDDLE, xalign=0)
        job.button = Gtk.Button()
        job.button.connect('clicked', lambda *_: self.toggle(job))
        job.remove = Gtk.Button(icon_name='window-close-symbolic', tooltip_text=self.tr('Aus Warteschlange entfernen'))
        job.remove.connect('clicked', lambda *_: self.discard(job))
        for widget in (job.title, job.button, job.remove):
            job.row.append(widget)
        self.jobs.append(job)
        self.listing.append(job.row)
        self.update()
        if len(self.jobs) == 1:
            self.owner.busy = True
            self.set_visible(True)
            self.timer = GLib.timeout_add(200, self.tick)
            self.start()

    def start(self):
        job = self.jobs[0]
        self.update()
        def worker():
            try:
                job.gate.wait()
                self.owner.perform_transfer(job)
            except Conflict as exc:
                GLib.idle_add(self.conflict, str(exc))
            except Changed as exc:
                GLib.idle_add(self.finish, self.tr('Quelle wurde während des Kopierens geändert.') + ' ' + str(exc))
            except Exception as exc:
                GLib.idle_add(self.finish, str(exc))
            else:
                GLib.idle_add(self.finish, None)
        threading.Thread(target=worker).start()

    def conflict(self, name):
        job = self.jobs[0]
        def retry():
            job.keep_both = True
            self.start()
        dialog = self.owner.message(self.tr('Ziel existiert bereits: ') + name, retry, self.tr('Beide behalten'))
        if dialog is not None:
            dialog.connect('response', lambda d, code: self.finish(None, True)
                           if code != Gtk.ResponseType.OK else None)

    def finish(self, error, cancelled=False):
        job = self.jobs.popleft()
        self.listing.remove(job.row)
        if job.moved:
            self.owner.marks.moved(self.owner, job.moved)
        if error:
            self.owner.message(job.title.get_text() + '\n' + error)
        elif not cancelled and job.done:
            job.done()
        if self.jobs:
            self.start()
        else:
            GLib.source_remove(self.timer)
            self.timer = None
            self.owner.busy = False
            self.set_visible(False)
            for book in self.owner.books:
                if book.get_visible():
                    self.owner.tab(book).refresh()
