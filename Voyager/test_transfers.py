# SPDX-License-Identifier: GPL-2.0-or-later
import tempfile
import time
from unittest.mock import patch
import voyager as v
from voyager import Gtk, Gio, GLib, Path, transfers


def wait(condition):
    limit = time.monotonic() + 8
    while not condition():
        GLib.MainContext.default().iteration(False)
        time.sleep(.002)
        assert time.monotonic() < limit, 'timeout'


def file(path):
    return Gio.File.new_for_path(str(path))


app = Gtk.Application(application_id='local.aphenaris.Voyager.QueueTest',flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register()
with tempfile.TemporaryDirectory() as tmp, tempfile.TemporaryDirectory(dir='/dev/shm') as outside:
    root = Path(tmp)
    src, dst = root/'src', root/'dst'
    src.mkdir()
    dst.mkdir()
    v.HOME = file(src)
    w = v.start(app)
    q = w.queue
    def ready():
        return not w.busy and all(not w.tab(b).pending for b in w.books[:2])
    wait(ready)
    large = src/'large'
    large.write_bytes(b'A'*4*1024**2)
    small = src/'second'
    small.write_text('2')
    removed = src/'removed'
    removed.touch()
    completed = []
    step = transfers.Job.step
    def hold(job, path, current=0, total=0):
        if current == 1024**2:
            job.gate.clear()
        step(job, path, current, total)
    with patch.object(transfers.Job, 'step', hold):
        assert w.transfer_files([file(large)],file(dst),False,lambda: completed.append(1))
        wait(lambda: q.jobs[0].progress[1] == 1024**2)
        assert w.transfer_files([file(small)],file(dst),True,lambda: completed.append(2))
        assert w.transfer_files([file(removed)],file(dst),True)
        q.jobs[-1].remove.emit('clicked')
        q.jobs[-1].button.emit('clicked')
        assert len(q.jobs) == 2 and not (dst/'large').exists()
        assert q.jobs[0].progress[1] == 1024**2 and not completed
        q.pause.emit('clicked')
        wait(lambda: len(q.jobs)==1)
        assert completed == [1] and small.exists()
        q.pause.emit('clicked')
        wait(ready)
    assert completed == [1,2] and not small.exists() and removed.exists()
    assert large.read_bytes()==(dst/'large').read_bytes() and (dst/'second').read_text()=='2'
    assert not q.get_visible()
    print('Pause, resume, waiting jobs and FIFO OK')
    assert w.transfer_files([file(large)],file(dst),False)
    assert w.transfer_files([file(removed)],file(dst),False)
    def prompt():
        return next((d for d in Gtk.Window.list_toplevels() if isinstance(d,Gtk.Dialog)),None)
    wait(prompt)
    prompt().response(Gtk.ResponseType.CANCEL)
    wait(ready)
    assert (dst/'removed').exists() and not (dst/'large (2)').exists()
    print('Conflict cancellation OK')
    tree = src/'tree'
    tree.mkdir()
    (tree/'file').write_text('data')
    assert w.transfer_files([file(tree)],file(outside),True)
    wait(ready)
    assert not tree.exists() and (Path(outside)/'tree/file').read_text()=='data'
    print('Cross-device queue OK')
    errors = []
    w.message = errors.append
    last = src/'last'
    last.write_text('ok')
    assert w.transfer_files([file(src/'missing')], file(dst), False)
    assert w.transfer_files([file(last)], file(dst), False)
    wait(ready)
    assert len(errors)==1 and (dst/'last').read_text()=='ok'
    assert not list(dst.glob('.voyager-*'))
    print('Failure cleanup and continuation OK')
    w.close()
