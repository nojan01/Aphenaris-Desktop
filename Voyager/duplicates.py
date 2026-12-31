# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import hashlib
import os
import stat
import threading
from collections import defaultdict
from pathlib import Path


class Cancelled(Exception):
    pass


def identity(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def scan(root, hidden, stop, progress):
    sizes = defaultdict(list)
    seen = set()
    device = root.stat().st_dev
    pending = [root]
    skipped = 0

    def check():
        if stop.is_set():
            raise Cancelled

    while pending:
        check()
        folder = pending.pop()
        try:
            with os.scandir(folder) as entries:
                for entry in entries:
                    check()
                    if not hidden and entry.name.startswith('.'):
                        continue
                    try:
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        skipped += 1
                        continue
                    if st.st_dev != device:
                        continue
                    if stat.S_ISDIR(st.st_mode):
                        pending.append(Path(entry.path))
                    elif stat.S_ISREG(st.st_mode) and st.st_size:
                        key = identity(st)
                        if key[:2] in seen:
                            continue
                        seen.add(key[:2])
                        sizes[st.st_size].append((Path(entry.path), key))
                        progress(len(seen), 0, 0)
        except OSError:
            skipped += 1
    total = sum(len(items) for items in sizes.values() if len(items) > 1)
    groups = []
    done = 0
    for size, items in sorted(sizes.items(), reverse=True):
        check()
        if len(items) < 2:
            continue
        hashes = defaultdict(list)
        for path, key in items:
            check()
            try:
                fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
                with os.fdopen(fd, 'rb') as stream:
                    if identity(os.fstat(fd)) != key:
                        raise OSError
                    digest = hashlib.sha256()
                    while chunk := stream.read(1024 * 1024):
                        check()
                        digest.update(chunk)
                    if identity(os.fstat(fd)) != key or identity(path.lstat()) != key:
                        raise OSError
                hashes[digest.digest()].append(path)
            except OSError:
                skipped += 1
            done += 1
            progress(len(seen), done, total)
        groups.extend((size, sorted(paths)) for paths in hashes.values() if len(paths) > 1)
    return groups, skipped


def show(owner, root, translate):
    from gi.repository import Gtk, Gio, GLib, Pango
    _ = translate
    win = Gtk.Window(title=_('Doppelte Dateien finden'), transient_for=owner,
                     modal=True, destroy_with_parent=True, default_width=760, default_height=520)
    main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    for edge in ('start', 'end', 'top', 'bottom'):
        getattr(main, 'set_margin_' + edge)(16)
    win.set_child(main)
    main.append(Gtk.Label(label=GLib.filename_display_name(str(root)), xalign=0,
                          ellipsize=Pango.EllipsizeMode.MIDDLE))
    main.append(Gtk.Label(label=_('Mit Unterordnern auf diesem Dateisystem. Leere Dateien und Verknüpfungen bleiben außen vor.'),
                          wrap=True, xalign=0))
    hidden = Gtk.CheckButton(label=_('Versteckte Dateien und Ordner einbeziehen'), active=owner.hidden)
    main.append(hidden)
    status = Gtk.Label(xalign=0, wrap=True)
    main.append(status)
    scroll = Gtk.ScrolledWindow(vexpand=True)
    main.append(scroll)
    bar = Gtk.Box(spacing=8)
    main.append(bar)
    prev = Gtk.Button(label='‹')
    counter = Gtk.Label()
    nxt = Gtk.Button(label='›')
    close = Gtk.Button(label=_('Schließen'))
    start = Gtk.Button(label=_('Suche starten'), css_classes=['suggested-action'])
    for child in (prev, counter, nxt, Gtk.Box(hexpand=True), close, start):
        bar.append(child)
    state = []
    rows = []
    page = 0

    def reveal(button, path):
        win.close()
        tab = owner.add_tab(owner.active, None)
        tab.go(Gio.File.new_for_path(str(path.parent)), reveal=path.name)

    def render(index):
        nonlocal page
        page = index
        prev.set_sensitive(page > 0)
        nxt.set_sensitive((page+1)*50 < len(rows))
        counter.set_text(f'{page+1} / {(len(rows)+49)//50}' if rows else '')
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        last = None
        for number, size, path in rows[page*50:page*50+50]:
            if number != last:
                content.append(Gtk.Label(label=f'{number}   ·   {GLib.format_size(size)}',
                                         xalign=0, css_classes=['heading']))
                last = number
            text = GLib.filename_display_name(str(path))
            item = Gtk.Button(child=Gtk.Label(label=text, xalign=0, ellipsize=Pango.EllipsizeMode.MIDDLE),
                              tooltip_text=text, css_classes=['flat'])
            item.connect('clicked', reveal, path)
            content.append(item)
        scroll.set_child(content)
        scroll.get_vadjustment().set_value(0)

    def begin(button):
        token = threading.Event()
        state.append(token)
        include = hidden.get_active()
        hidden.set_sensitive(False)
        start.set_sensitive(False)
        close.set_label(_('Abbrechen'))
        rows.clear()
        render(0)
        counts = [0, 0, 0]

        def update():
            if token.is_set():
                return False
            found, done, total = counts
            status.set_text((_('Inhalte prüfen') + f'   {done} / {total}') if total
                            else _('Dateien gefunden') + f'   {found}')
            return True

        def finish(groups, skipped, error):
            if token.is_set():
                return
            token.set()
            state.clear()
            hidden.set_sensitive(True)
            start.set_sensitive(True)
            close.set_label(_('Schließen'))
            for number, (size, paths) in enumerate(groups, 1):
                rows.extend((number, size, path) for path in paths)
            summary = _('Duplikatgruppen') + f'   {len(groups)}    ·    ' + _('Lesefehler oder Änderungen') + f'   {skipped}'
            status.set_text(error or summary)
            render(0)

        def progress(*values):
            counts[:] = values

        def worker():
            try:
                groups, skipped = scan(root, include, token, progress)
            except Cancelled:
                return
            except Exception as exc:
                GLib.idle_add(finish, [], 0, str(exc))
            else:
                GLib.idle_add(finish, groups, skipped, '')

        update()
        GLib.timeout_add(200, update)
        threading.Thread(target=worker, daemon=True).start()

    prev.connect('clicked', lambda *_: render(page-1))
    nxt.connect('clicked', lambda *_: render(page+1))
    start.connect('clicked', begin)
    close.connect('clicked', lambda *_: win.close())
    win.connect('unrealize', lambda *_: state and state[0].set())
    render(0)
    win.present()
    return win
