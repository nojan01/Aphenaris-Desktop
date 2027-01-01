# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile, os
config=tempfile.TemporaryDirectory()
os.environ["XDG_CONFIG_HOME"]=config.name
import time
from pathlib import Path
import voyager as v
from voyager import Gtk, Gio, GLib
from syncdialog import SyncDialog


def wait(fn):
    limit = time.monotonic()+8
    while not fn():
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
        assert time.monotonic()<limit


app=Gtk.Application(application_id='local.aphenaris.Voyager.SyncTest',flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register()
with tempfile.TemporaryDirectory() as tmp:
    a,b = (Path(tmp)/i for i in ('a','b'))
    a.mkdir()
    b.mkdir()
    (a/'conflict').write_text('left')
    (b/'conflict').write_text('right')
    (b/'new').write_text('hello')
    (a/'sub').mkdir()
    (a/'sub/nested').touch()
    v.HOME=Gio.File.new_for_path(str(a))
    v.start(app)
    w=app.get_active_window()
    tabs=[w.tab(book) for book in w.books[:2]]
    wait(lambda: all(t.place and not t.pending for t in tabs))
    tabs[1].go(Gio.File.new_for_path(str(b)))
    wait(lambda: not tabs[1].pending)
    wait(lambda: w.split_ready and w.grid.get_mapped() and w.pane_columns[1].get_width()>0)
    left,right=w.pane_columns
    wait(lambda: w.split_timer is None)
    width=left.get_width()+right.get_width()
    w.grid.set_position(round(width*.62))
    wait(lambda: left.get_width()>width*.58 and w.split_timer is None)
    saved=float(w.split_path.read_text())
    assert abs(saved-.62)<.03, (saved,width,left.get_width(),right.get_width())
    w.layout(1)
    wait(lambda: left.get_width()>width*.9)
    w.layout(4)
    wait(lambda: right.get_width()>0 and left.get_width()<width*.9)
    assert w.books[0].get_width()==w.books[2].get_width()
    w.layout(2)
    print('Split OK',saved,left.get_width(),right.get_width())
    w.synchronize()
    d=next(x for x in Gtk.Window.list_toplevels() if isinstance(x,SyncDialog))
    assert not d.get_modal() and d.get_transient_for()==w
    assert isinstance(d.get_titlebar(),Gtk.HeaderBar) and not w.get_sensitive()
    assert not d.running and d.method.get_selected()==0 and d.mode.get_sensitive()
    assert not d.start.get_visible() and d.plan is None
    d.profile_name.set_text('Test / Ä')
    d.mode.set_selected(2)
    d.method.set_selected(1)
    d.profile_action(None,'save')
    assert d.profile_file.stat().st_mode & 0o777 == 0o600
    d.close()
    wait(lambda:w.get_sensitive())
    d=SyncDialog(w,[str(b),str(a)],v._)
    d.profile.set_selected(d.names.index('Test / Ä')+1)
    d.profile_action(None,'load')
    assert d.paths==[str(a),str(b)] and d.method.get_selected()==1 and d.mode.get_selected()==2
    assert not d.running and d.plan is None
    d.profile_action(None,'delete')
    next(x for x in Gtk.Window.list_toplevels() if x.get_transient_for()==d).response(Gtk.ResponseType.OK)
    assert 'Test / Ä' not in d.profiles
    d.method.set_selected(0)
    d.mode.set_selected(1)
    d.compare_button.emit('clicked')
    assert d.progress.get_visible() and d.cancel.get_sensitive()
    wait(lambda: not d.running)
    assert d.quick and [e.direction for e in d.entries]==[0,0,1,1]
    denied = b/"lost+found"
    denied.mkdir(mode=0o700)
    try:
        denied.chmod(0)
        d.compare_button.emit("clicked")
        wait(lambda: not d.running)
        assert d.entries[-1].denied and not d.entries[-1].direction
        assert d.start.get_sensitive() and d.skipped_notice() in d.status.get_text()
    finally:
        denied.chmod(0o700)
        denied.rmdir()
    d.method.set_selected(1)
    assert not d.start.get_visible() and not d.entries
    d.compare_button.emit('clicked')
    d.cancel.emit('clicked')
    wait(lambda: not d.running)
    assert d.method.get_sensitive() and d.compare_button.get_sensitive()
    d.compare_button.emit('clicked')
    wait(lambda: not d.running)
    assert not d.quick and not (a/'new').exists()
    assert len(d.entries)==4, d.status.get_text()
    d.mode.set_selected(1)
    assert [e.direction for e in d.entries]==[0,0,1,1]
    d.mode.set_selected(0)
    d.rows.get_first_child().get_last_child().set_selected(1)
    assert d.entries[0].direction==1
    d.start.emit('clicked')
    prompt=next(x for x in Gtk.Window.list_toplevels() if x.get_transient_for()==d)
    prompt.response(Gtk.ResponseType.CANCEL)
    assert (b/'conflict').read_text()=='right'
    d.start.emit('clicked')
    prompt=next(x for x in Gtk.Window.list_toplevels() if x.get_transient_for()==d)
    prompt.response(Gtk.ResponseType.OK)
    wait(lambda: not d.running and all(not t.pending for t in tabs))
    assert d.done==4, d.status.get_text()
    assert (b/'conflict').read_text()=='left'
    assert (a/'new').read_text()=='hello'
    assert (b/'sub/nested').is_file()
    d.close()
    assert w.get_sensitive()
    w.close()
    print('GTK sync OK')
    restarted=v.Window(app)
    restarted.present()
    wait(lambda: restarted.split_ready and restarted.grid.get_mapped())
    a1,b1=restarted.pane_columns
    wait(lambda: a1.get_width()>b1.get_width()*1.4)
    print('Restored',a1.get_width(),b1.get_width())
    restarted.close()
