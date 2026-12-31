# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import hashlib
import os
import re
import stat
import threading

ALGORITHMS = ('SHA-256', 'SHA-512', 'SHA-1', 'MD5')


class Changed(Exception):
    pass


def stamp(info):
    return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns


def calculate(paths, stop, progress):
    initial = [path.lstat() for path in paths]
    if not all(stat.S_ISREG(s.st_mode) for s in initial):
        raise Changed
    total = sum(s.st_size for s in initial)
    done = 0
    results = []
    for path, before in zip(paths, initial):
        if stop.is_set():
            return
        hashes = [hashlib.new(name.lower().replace('-', ''), usedforsecurity=False)
                  for name in ALGORITHMS]
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW)
        with os.fdopen(fd, 'rb') as stream:
            if stamp(os.fstat(fd)) != stamp(before):
                raise Changed
            while chunk := stream.read(1024 * 1024):
                if stop.is_set():
                    return
                for digest in hashes:
                    digest.update(chunk)
                done += len(chunk)
                progress(done, total)
            if stamp(os.fstat(fd)) != stamp(before):
                raise Changed
        results.append([digest.hexdigest() for digest in hashes])
    if any(stamp(p.lstat()) != stamp(s) for p, s in zip(paths, initial)):
        raise Changed
    return results


def parse(text):
    # Accept a single hex value or one line in GNU *sum format.
    match = re.fullmatch(r'([a-fA-F0-9]+)(?: [ *][^\r\n]+)?', text.strip())
    if match and len(match[1]) in (32, 40, 64, 128):
        return match[1].lower()


def show(owner, paths, translate):
    from gi.repository import Gtk, Pango, GLib
    _ = translate
    win = Gtk.Window(title=_('Prüfsummen'), transient_for=owner, modal=True,
                     destroy_with_parent=True, default_width=680)
    box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
    for edge in ('start', 'end', 'top', 'bottom'):
        getattr(box, 'set_margin_' + edge)(18)
    win.set_child(box)
    algorithm = Gtk.DropDown.new_from_strings(ALGORITHMS)
    box.append(algorithm)
    outputs = []
    results = []
    for path in paths:
        name = GLib.filename_display_name(str(path))
        box.append(Gtk.Label(label=name, tooltip_text=name, xalign=0,
                             ellipsize=Pango.EllipsizeMode.MIDDLE))
        line = Gtk.Box(spacing=8)
        output = Gtk.Label(selectable=True, wrap=True, wrap_mode=Pango.WrapMode.CHAR,
                           xalign=0, hexpand=True, max_width_chars=64, css_classes=['monospace'])
        copy = Gtk.Button(icon_name='edit-copy-symbolic', tooltip_text=_('Kopieren'), sensitive=False)
        copy.connect('clicked', lambda b, label=output: b.get_clipboard().set(label.get_text()))
        line.append(output)
        line.append(copy)
        box.append(line)
        outputs.append((output, copy))
    expected = Gtk.Entry(placeholder_text=_('Erwartete Prüfsumme einfügen'))
    if len(paths) == 1:
        box.append(expected)
    bar = Gtk.ProgressBar(show_text=True)
    box.append(bar)
    status = Gtk.Label(label=_('Prüfsummen werden berechnet …'), xalign=0, wrap=True)
    box.append(status)
    close = Gtk.Button(label=_('Abbrechen'), halign=Gtk.Align.END)
    box.append(close)
    stop = threading.Event()
    win.connect('unrealize', lambda *_: stop.set())
    close.connect('clicked', lambda *_: win.close())
    progress = [0, 0]

    def render(*args):
        if not results:
            return
        index = algorithm.get_selected()
        for (output, copy), values in zip(outputs, results):
            output.set_text(values[index])
            copy.set_sensitive(True)
        status.remove_css_class('success')
        status.remove_css_class('error')
        if len(results) == 2:
            equal = results[0][index] == results[1][index]
        elif not expected.get_text().strip():
            status.set_text(_('Zum Vergleichen eine Prüfsumme einfügen.'))
            return
        else:
            value = parse(expected.get_text())
            if not value or len(value) != len(results[0][index]):
                status.set_text(_('Ungültige Prüfsumme für das gewählte Verfahren.'))
                status.add_css_class('error')
                return
            equal = value == results[0][index]
        status.set_text(_('Prüfsummen stimmen überein.') if equal else _('Prüfsummen unterscheiden sich.'))
        status.add_css_class('success' if equal else 'error')

    def detect(entry):
        value = parse(entry.get_text())
        if value:
            algorithm.set_selected({64: 0, 128: 1, 40: 2, 32: 3}[len(value)])
        render()

    expected.connect('changed', detect)
    algorithm.connect('notify::selected', render)

    def update():
        if stop.is_set():
            return False
        done, total = progress
        bar.set_fraction(min(1, done / total) if total else 0)
        return True

    def finish(values, error):
        if stop.is_set():
            return
        stop.set()
        close.set_label(_('Schließen'))
        bar.set_visible(False)
        if error:
            status.set_text(error)
            status.add_css_class('error')
            return
        results.extend(values)
        render()

    def report(done, total):
        progress[:] = done, total

    def worker():
        try:
            values = calculate(paths, stop, report)
        except Changed:
            GLib.idle_add(finish, None, _('Datei geändert oder keine reguläre Datei. Bitte erneut prüfen.'))
        except (OSError, ValueError) as exc:
            GLib.idle_add(finish, None, str(exc))
        else:
            if values:
                GLib.idle_add(finish, values, None)

    win.present()
    GLib.timeout_add(150, update)
    threading.Thread(target=worker, daemon=True).start()
    return win
