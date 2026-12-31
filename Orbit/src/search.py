"""Orbit file search. Run outside GNOME Shell with the user's permissions."""
from vel_text import tr
import os
import queue
import sys
import threading
import unicodedata


def fold(text):
    return unicodedata.normalize("NFC", text).casefold()


def matches(root, query, stop):
    words = fold(query).split()
    pending = [root]
    seen = set()
    while pending and not stop.is_set():
        folder = pending.pop()
        try:
            info = os.stat(folder, follow_symlinks=False)
            key = info.st_dev, info.st_ino
            if key in seen:
                continue
            seen.add(key)
            with os.scandir(folder) as entries:
                for entry in entries:
                    if stop.is_set():
                        return
                    name = fold(entry.name)
                    if all(word in name for word in words):
                        yield entry.path
                    if entry.path in ('/proc', '/sys', '/dev'):
                        continue
                    try:
                        if entry.is_dir(follow_symlinks=False):
                            pending.append(entry.path)
                    except OSError:
                        continue
        except OSError:
            continue


def reveal_uri(uri):
    from gi.repository import Gio, GLib
    item = Gio.File.new_for_uri(uri)
    handler = Gio.AppInfo.get_default_for_type('inode/directory', False)
    program = {'local.aphenaris.Voyager.desktop': '/usr/bin/aphenaris-voyager',
               'org.gnome.Nautilus.desktop': '/usr/bin/nautilus'}.get(handler.get_id() if handler else None)
    if program:
        try:
            Gio.Subprocess.new([program, '--select', uri], Gio.SubprocessFlags.NONE)
            return
        except GLib.Error:
            pass
    folder = item.get_parent() or item
    if handler:
        handler.launch([folder], None)
    else:
        Gio.AppInfo.launch_default_for_uri(folder.get_uri(), None)


def main(scope, query):
    import gi
    gi.require_version('Gtk', '4.0')
    gi.require_version('Adw', '1')
    from gi.repository import Adw, Gio, GLib, Gtk
    root = '/' if scope == 'filesystem' else os.path.expanduser('~')
    stop = threading.Event()
    results = queue.Queue(128)

    def scan():
        os.nice(10)
        for path in matches(root, query, stop):
            results.put(path)
        results.put(None)

    def activate(app):
        window = Adw.ApplicationWindow(application=app, default_width=690,
                                       default_height=510, title=tr('Orbit · Dateisuche'))
        # The independent Orbit package can also run without Control.
        folder = os.path.dirname(os.path.abspath(__file__))
        css = os.path.join(folder, 'aphenaris.css')
        if os.path.isfile(css):
            provider = Gtk.CssProvider()
            provider.load_from_path(css)
            Gtk.StyleContext.add_provider_for_display(window.get_display(), provider,
                                                       Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            source = Gio.SettingsSchemaSource.new_from_directory(
                os.path.join(folder, 'schemas'), Gio.SettingsSchemaSource.get_default(), False)
            control = Gio.Settings.new_full(source.lookup('org.gnome.shell.extensions.aphenaris-control', False), None, None)
            style = Adw.StyleManager.get_default()

            def update_style(*_):
                window.remove_css_class('vel-night')
                window.remove_css_class('vel-day')
                if control.get_boolean('appearance') and not style.get_high_contrast():
                    window.add_css_class('vel-night' if style.get_dark() else 'vel-day')

            style.connect('notify::dark', update_style)
            style.connect('notify::high-contrast', update_style)
            control.connect('changed::appearance', update_style)
            update_style()
        layout = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        window.set_content(layout)
        header = Adw.HeaderBar()
        header.set_title_widget(Adw.WindowTitle(title=tr('Orbit · Dateisuche'), subtitle=root))
        layout.append(header)
        title = Gtk.Label(label='„' + query + '“', ellipsize=3, margin_top=12, margin_bottom=12)
        layout.append(title)
        scroller = Gtk.ScrolledWindow(vexpand=True)
        layout.append(scroller)
        rows = Gtk.ListBox(selection_mode=Gtk.SelectionMode.NONE)
        rows.add_css_class('boxed-list')
        rows.set_margin_start(14)
        rows.set_margin_end(14)
        scroller.set_child(rows)
        controls = Gtk.Box(spacing=10, margin_top=12, margin_bottom=12,
                           margin_start=14, margin_end=14)
        layout.append(controls)
        status = Gtk.Label(label=tr('Suche läuft …'), hexpand=True, xalign=0)
        more = Gtk.Button(label=tr('Weitere Treffer'), visible=False)
        cancel = Gtk.Button(label=tr('Abbrechen'))
        for widget in (status, more, cancel):
            controls.append(widget)
        count = 0

        def reveal(row):
            try:
                reveal_uri(row.uri)
            except GLib.Error as error:
                status.set_text(error.message)

        def finish(message):
            status.set_text(str(count)+' '+tr('Treffer')+' · '+message)
            cancel.set_visible(False)
            more.set_visible(False)
            return False

        def drain():
            nonlocal count
            if stop.is_set():
                return False
            for _ in range(12):
                if results.empty():
                    break
                path = results.get_nowait()
                if path is None:
                    return finish(tr('Suche beendet'))
                if count and count % 100 == 0 and rows.get_first_child():
                    more.set_visible(True)
                    status.set_text(str(count)+' '+tr('Treffer')+' · '+tr('Weitere verfügbar'))
                    # Keep the first item of the next page until requested.
                    more.next_path = path
                    return False
                append(path)
                count += 1
            status.set_text(str(count)+' '+tr('Treffer')+' · '+tr('Suche läuft …'))
            return True

        def append(path):
            display = os.fsencode(path).decode('utf-8', 'replace')
            row = Adw.ActionRow(title=os.path.basename(display), subtitle=os.path.dirname(display),
                                use_markup=False, activatable=True)
            row.uri = Gio.File.new_for_path(path).get_uri()
            row.add_suffix(Gtk.Image.new_from_icon_name('folder-open-symbolic'))
            row.set_tooltip_text(tr('In Dateien anzeigen'))
            row.connect('activated', reveal)
            rows.append(row)

        def advance(button):
            nonlocal count
            rows.remove_all()
            button.set_visible(False)
            append(button.next_path)
            count += 1
            scroller.get_vadjustment().set_value(0)
            GLib.timeout_add(45, drain)

        def abort(button):
            stop.set()
            finish(tr('Abgebrochen'))

        more.connect('clicked', advance)
        cancel.connect('clicked', abort)
        window.connect('close-request', lambda *_: stop.set())
        window.present()
        threading.Thread(target=scan, daemon=True).start()
        GLib.timeout_add(45, drain)

    app = Adw.Application(application_id='local.aphenaris.OrbitSearch',
                          flags=Gio.ApplicationFlags.NON_UNIQUE)
    app.connect('activate', activate)
    app.run([sys.argv[0]])


if __name__ == '__main__':
    main(*sys.argv[1:])
