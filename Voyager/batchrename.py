# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import ctypes
import os
import re
import stat
from collections import Counter


def move(old, new):
    # RENAME_NOREPLACE protects existing files, including dangling links.
    rename = ctypes.CDLL(None, use_errno=True).renameat2
    if rename(-100, os.fsencode(old), -100, os.fsencode(new), 1):
        err = ctypes.get_errno()
        raise OSError(err, os.strerror(err), str(new))


def snapshot(paths):
    return [(p, p.lstat()) for p in paths]


def plan(items, pattern, find='', replacement='', start=1, digits=3, keep=True):
    names = []
    for i, (path, info) in enumerate(items, start):
        stem, ext = (os.path.splitext(path.name) if keep and not stat.S_ISDIR(info.st_mode)
                     else (path.name, ''))
        if find:
            stem = stem.replace(find, replacement)
        tokens = {'{name}': stem, '{n}': str(i).zfill(digits)}
        base = re.sub(r'{name}|{n}', lambda m: tokens[m[0]], pattern)
        names.append(base + ext if base.strip() else '')
    counts = Counter(names)
    rows = []
    for (path, info), name in zip(items, names):
        error = ''
        if not name.strip() or '/' in name or name in ('.', '..') or len(os.fsencode(name)) > 255:
            error = 'Ungültiger Name'
        elif counts[name] > 1:
            error = 'Name mehrfach vergeben'
        elif name != path.name and os.path.lexists(path.with_name(name)):
            error = 'Ziel existiert bereits.'
        rows.append((path, info, name, error))
    return rows


def apply(rows, translate):
    if any(row[3] for row in rows):
        raise ValueError(translate('Ungültiger Name'))
    done = []
    try:
        for path, info, name, _ in rows:
            if path.name == name:
                continue
            if not os.path.samestat(info, path.lstat()):
                raise OSError(translate('Quelle wurde seit der Vorschau geändert.') + ' ' + str(path))
            target = path.with_name(name)
            move(path, target)
            done.append((path, target, info))
    except OSError as exc:
        failed = []
        for path, target, info in reversed(done):
            try:
                if not os.path.samestat(info, target.lstat()):
                    failed.append(str(target))
                else:
                    move(target, path)
            except OSError:
                failed.append(str(target))
        if failed:
            raise OSError(str(exc) + '\n' + translate('Bitte manuell prüfen') + '\n' + '\n'.join(failed)) from exc
        raise


def show(owner, paths, translate):
    from gi.repository import Gtk, Pango
    _ = translate
    try:
        items = snapshot(paths)
    except OSError as exc:
        owner.message(str(exc))
        return
    dialog = Gtk.Dialog(title=_('Mehrere Einträge umbenennen'), modal=True, transient_for=owner,
                        default_width=820, default_height=550)
    area = dialog.get_content_area()
    area.set_spacing(10)
    for edge in ('start', 'end', 'top', 'bottom'):
        getattr(area, 'set_margin_' + edge)(16)
    dialog.add_button(_('Abbrechen'), Gtk.ResponseType.CANCEL)
    ok = dialog.add_button(_('Umbenennen'), Gtk.ResponseType.OK)
    pattern = Gtk.Entry(text='{name}', hexpand=True)
    find = Gtk.Entry(hexpand=True)
    replacement = Gtk.Entry(hexpand=True)
    start = Gtk.SpinButton.new_with_range(0, 99999999, 1)
    start.set_value(1)
    digits = Gtk.SpinButton.new_with_range(1, 10, 1)
    digits.set_value(3)
    keep = Gtk.CheckButton(label=_('Dateiendungen beibehalten'), active=True)

    def line(*children):
        box = Gtk.Box(spacing=8)
        for child in children:
            box.append(Gtk.Label(label=child) if isinstance(child, str) else child)
        area.append(box)

    line(_('Namensmuster'), pattern, _('Startwert'), start, _('Stellen'), digits)
    line(_('{name} = bisheriger Name · {n} = Nummer · Beispiel: Urlaub_{n}'))
    line(_('Suchen nach'), find, _('Ersetzen durch'), replacement)
    line(keep)
    scroll = Gtk.ScrolledWindow(vexpand=True)
    area.append(scroll)
    previous = Gtk.Button(label='‹')
    counter = Gtk.Label()
    following = Gtk.Button(label='›')
    status = Gtk.Label(hexpand=True, xalign=1)
    line(previous, counter, following, status)
    page = 0
    rows = []

    def render(index):
        nonlocal page
        page = index
        previous.set_sensitive(index > 0)
        following.set_sensitive((index+1)*50 < len(rows))
        counter.set_text(f'{index+1} / {(len(rows)+49)//50}')
        grid = Gtk.Grid(column_spacing=12, row_spacing=6)
        def cell(text, col, row):
            label = Gtk.Label(label=text, xalign=0, tooltip_text=text, hexpand=col != 2,
                              ellipsize=Pango.EllipsizeMode.MIDDLE, max_width_chars=36)
            if not row:
                label.add_css_class('heading')
            elif col == 2:
                label.add_css_class('error')
            grid.attach(label, col, row, 1, 1)
        cell(_('Bisheriger Name'), 0, 0)
        cell(_('Neuer Name'), 1, 0)
        for i, (path, info, name, error) in enumerate(rows[index*50:index*50+50], 1):
            cell(path.name, 0, i)
            cell(name, 1, i)
            if error:
                cell(_(error), 2, i)
        scroll.set_child(grid)
        scroll.get_vadjustment().set_value(0)

    def update(*args):
        rows[:] = plan(items, pattern.get_text(), find.get_text(), replacement.get_text(),
                       start.get_value_as_int(), digits.get_value_as_int(), keep.get_active())
        errors = sum(bool(r[3]) for r in rows)
        changes = sum(r[0].name != r[2] for r in rows)
        ok.set_sensitive(bool(changes) and not errors)
        status.set_text(f"{_('Änderungen')} {changes}   ·   {_('Konflikte')} {errors}")
        render(0)

    def respond(d, result):
        accept = result == Gtk.ResponseType.OK and ok.get_sensitive()
        selected = rows.copy()
        d.get_display().sync()
        d.destroy()
        if accept:
            def job():
                apply(selected, _)
                return lambda: owner.marks.moved(owner, [(p, p.with_name(name)) for p, _, name, err in selected])
            owner.work(job)

    for entry in (pattern, find, replacement):
        entry.connect('changed', update)
    for spin in (start, digits):
        spin.connect('value-changed', update)
    keep.connect('toggled', update)
    previous.connect('clicked', lambda *_: render(page-1))
    following.connect('clicked', lambda *_: render(page+1))
    dialog.connect('response', respond)
    update()
    dialog.present()
    pattern.grab_focus()
    return dialog
