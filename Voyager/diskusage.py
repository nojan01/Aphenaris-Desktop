# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import os
import stat
import threading


def scan(root, stop, progress):
    """Count allocated blocks once, grouped by the first level below root."""
    root = root.resolve(strict=True)
    top = root.stat()
    if not stat.S_ISDIR(top.st_mode):
        raise NotADirectoryError(str(root))
    fs = os.statvfs(root)
    capacity = (fs.f_blocks * fs.f_frsize, fs.f_bavail * fs.f_frsize,
                (fs.f_blocks - fs.f_bfree) * fs.f_frsize)
    seen = {top.st_ino}
    stack = [(root, None)]
    sizes = {}
    skipped = count = total = 0
    while stack:
        if stop.is_set():
            return
        path, group = stack.pop()
        try:
            fd = os.open(path, os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                if os.fstat(fd).st_dev != top.st_dev:
                    continue
                with os.scandir(fd) as entries:
                    for entry in entries:
                        if stop.is_set():
                            return
                        try:
                            info = entry.stat(follow_symlinks=False)
                        except OSError:
                            skipped += 1
                            continue
                        directory = stat.S_ISDIR(info.st_mode)
                        if info.st_dev != top.st_dev or not (directory or stat.S_ISREG(info.st_mode)):
                            continue
                        if directory or info.st_nlink > 1:
                            if info.st_ino in seen:
                                continue
                            seen.add(info.st_ino)
                        key = group or (root / entry.name, directory)
                        amount = info.st_blocks * 512
                        sizes[key] = sizes.get(key, 0) + amount
                        total += amount
                        count += 1
                        if directory:
                            stack.append((path / entry.name, key))
                        if count % 256 == 0:
                            progress(count, total)
            finally:
                os.close(fd)
        except OSError:
            if group is None:
                raise
            skipped += 1
    rows = sorted(((amount, path, directory) for (path, directory), amount in sizes.items()),
                  key=lambda r: (-r[0], r[1].name))
    return capacity, total, count, skipped, rows


def show(owner, root, translate):
    from gi.repository import Gtk, Gio, GLib, Pango
    _ = translate
    size = GLib.format_size
    win = Gtk.Window(title=_('Speicherplatzanalyse'), transient_for=owner, modal=True,
                     destroy_with_parent=True, default_width=820, default_height=590)
    main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    win.set_child(main)
    for edge in ('start', 'end', 'top', 'bottom'):
        getattr(main, 'set_margin_' + edge)(16)

    def line(*children):
        row = Gtk.Box(spacing=8)
        for child in children:
            row.append(child)
        main.append(row)

    back = Gtk.Button(icon_name='go-previous-symbolic', tooltip_text=_('Zurück'))
    location = Gtk.Label(ellipsize=Pango.EllipsizeMode.MIDDLE, hexpand=True, xalign=0,
                         css_classes=['heading'])
    refresh = Gtk.Button(icon_name='view-refresh-symbolic', tooltip_text=_('Aktualisieren'))
    open_dir = Gtk.Button(label=_('In neuem Tab öffnen'))
    line(back, location, refresh, open_dir)
    drive = Gtk.ProgressBar(show_text=True)
    main.append(drive)
    status = Gtk.Label(xalign=0, wrap=True)
    main.append(status)
    scroll = Gtk.ScrolledWindow(vexpand=True)
    main.append(scroll)
    previous = Gtk.Button(label='‹')
    counter = Gtk.Label()
    following = Gtk.Button(label='›')
    close = Gtk.Button(label=_('Abbrechen'))
    line(previous, counter, following, Gtk.Box(hexpand=True), close)
    main.append(Gtk.Label(label=_('Belegter Platz inklusive versteckter Einträge. Keine anderen Dateisysteme oder symbolischen Links. Hardlinks zählen einmal.'),
                          wrap=True, xalign=0, css_classes=['dim-label']))
    history = [(root, 0)]
    token = None
    rows = []
    total = 0

    def reveal(path, directory):
        win.close()
        page = owner.add_tab(owner.active, None)
        page.go(Gio.File.new_for_path(str(path if directory else path.parent)),
                reveal=None if directory else path.name)

    def descend(path):
        history.append((path, 0))
        begin()

    def render(index):
        history[-1] = (history[-1][0], index)
        previous.set_sensitive(index > 0)
        following.set_sensitive((index+1)*50 < len(rows))
        counter.set_text(f'{index+1} / {(len(rows)+49)//50}' if rows else '')
        content = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=3)
        for amount, path, directory in rows[index*50:index*50+50]:
            fraction = amount / total if total else 0
            name = GLib.filename_display_name(path.name)
            row = Gtk.Box(spacing=8)
            row.append(Gtk.Image(icon_name='folder-symbolic' if directory else 'text-x-generic-symbolic'))
            row.append(Gtk.Label(label=name, ellipsize=Pango.EllipsizeMode.MIDDLE, xalign=0,
                                 width_chars=15, max_width_chars=24, hexpand=True))
            row.append(Gtk.ProgressBar(fraction=fraction, width_request=170, valign=Gtk.Align.CENTER,
                                       css_classes=['usage-folder' if directory else 'usage-file']))
            row.append(Gtk.Label(label=f'{fraction:.1%}', width_chars=8, xalign=1))
            row.append(Gtk.Label(label=size(amount), width_chars=13, xalign=1))
            row.append(Gtk.Image(icon_name='go-next-symbolic' if directory else 'folder-open-symbolic'))
            button = Gtk.Button(child=row, tooltip_text=name, css_classes=['flat'])
            if directory:
                button.connect('clicked', lambda b, p=path: descend(p))
            else:
                button.connect('clicked', lambda b, p=path: reveal(p, False))
            content.append(button)
        scroll.set_child(content)
        scroll.get_vadjustment().set_value(0)

    def begin():
        nonlocal token
        if token:
            token.set()
        token = current = threading.Event()
        path, index = history[-1]
        location.set_text(GLib.filename_display_name(str(path)))
        location.set_tooltip_text(location.get_text())
        back.set_sensitive(len(history) > 1)
        close.set_label(_('Abbrechen'))
        drive.set_visible(False)
        scroll.set_child(None)
        previous.set_sensitive(False)
        following.set_sensitive(False)
        counter.set_text('')
        counts = [0, 0]

        def progress(n, used):
            counts[:] = n, used

        def update():
            if current.is_set():
                return False
            status.set_text(f"{_('Analysiere …')}  {counts[0]}  ·  {size(counts[1])}")
            return True

        def finish(result, error):
            nonlocal total, rows
            if current.is_set():
                return
            current.set()
            close.set_label(_('Schließen'))
            if error:
                status.set_text(error)
                return
            (capacity, free, used), total, count, skipped, rows = result
            drive.set_fraction(used / capacity if capacity else 0)
            drive.set_text(f"{_('Laufwerk')}   {size(used)} / {size(capacity)}   ·   {size(free)} {_('frei')}")
            drive.set_visible(True)
            text = f"{_('Ordnerinhalt')}   {size(total)}   ·   {count} {_('Einträge')}"
            if skipped:
                text += '   ·   ' + (_('%d übersprungen') % skipped)
            status.set_text(text)
            render(min(index, max(0, (len(rows)-1)//50)))

        def worker():
            try:
                result = scan(path, current, progress)
            except Exception as exc:
                GLib.idle_add(finish, None, str(exc))
            else:
                if result:
                    GLib.idle_add(finish, result, '')

        update()
        GLib.timeout_add(200, update)
        threading.Thread(target=worker, daemon=True).start()

    def go_back(*args):
        history.pop()
        begin()

    previous.connect('clicked', lambda *_: render(history[-1][1]-1))
    following.connect('clicked', lambda *_: render(history[-1][1]+1))
    refresh.connect('clicked', lambda *_: begin())
    back.connect('clicked', go_back)
    open_dir.connect('clicked', lambda *_: reveal(history[-1][0], True))
    close.connect('clicked', lambda *_: win.close())
    win.connect('unrealize', lambda *_: token.set())
    win.present()
    begin()
    return win
