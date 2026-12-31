# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
import time
import voyager as v
from voyager import Gtk, Gio, GLib, Path

app = Gtk.Application(application_id='local.aphenaris.Voyager.ViewTest', flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register()

def launch():
    win = v.start(app)
    limit = time.monotonic() + 8
    while not win.get_mapped() or any(win.tab(b).pending for b in win.books if b.get_visible()):
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
        assert time.monotonic() < limit
    return win

with tempfile.TemporaryDirectory() as tmp:
    v.columns.path = lambda: Path(tmp)/'config'/'columns.json'
    v.HOME = Gio.File.new_for_path(tmp)
    win = launch()
    assert win.preview.get_visible() and win.preview_toggle.get_active()
    win.key(None, v.Gdk.KEY_F3, 0, 0)
    win.tab().flip()
    win.layout(1)
    win.close()
    win = launch()
    assert not win.preview.get_visible() and not win.preview_toggle.get_active()
    assert sum(b.get_visible() for b in win.books) == 1
    assert win.tab().view is win.tab().listing
    win.preview_toggle.set_active(True)
    win.layout(4)
    win.close()
    win = launch()
    assert win.preview.get_visible() and win.preview_toggle.get_active()
    assert all(b.get_visible() for b in win.books)
    win.close()
    win.view_path.write_text('{broken')
    win = launch()
    assert win.preview.get_visible() and sum(b.get_visible() for b in win.books) == 2
    win.close()
    print('View restart OK')
