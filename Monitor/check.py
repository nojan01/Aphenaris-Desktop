# SPDX-License-Identifier: GPL-2.0-or-later
import sys
sys.path.insert(0,sys.argv[1])
from main import Monitor,Gtk,GLib
from readings import percent,gpu_frames
assert percent((100,50),(140,60))==75
assert percent((100,50),(100,50)) is None
sample=next(gpu_frames('T\t1\nG\tid\tIntel\tsysfs\nM\tutil_gpu\t?\tpermission\t%\nM\tvideo\t0\t\t%\nE\nZ\n'.splitlines()))
assert 'util_gpu' not in sample['id'] and sample['id']['video']==0
from readings import Traffic,speed
t=Traffic()
assert t.update(0,{'eth0':(100,200),'wifi':(20,30)},2) is None
assert t.update(1,{'eth0':(1100,300)},2) is None
r=t.update(2,{'eth0':(2100,4000200),'wifi':(0,0),'usb0':(999,999)},2)
assert r=={'eth0':(1000,2000000),'wifi':(0,0)}
assert speed(2000000)=='2,0 MB/s' and speed(999.5)=='1,0 kB/s'
app=Gtk.Application()
ok=False
def test(app):
    win=Monitor(app)
    win.present()
    def finish():
        global ok
        try:
            print('GPU:',win.selected,'charts:',[c.value.get_label() for c in win.charts], 'detail:',win.network.heading.get_label())
            assert win.charts[0].history[-1] is not None
            assert 'CPU0' in win.cores.rows and win.network.rows
            assert win.charts[4].history[-1] is not None
            assert win.collector.poll() is None
            win.pause.set_active(True)
            win.refresh({}, {}, {}, {})
            win.pause.set_active(False)
            win.receive(win.collector,False,sample)
            assert win.selected=='id'
            import main
            main.HELPER="/nonexistent/aphenaris-test"
            win.authorize(win.unlock)
            assert win.admin is None and "pkexec" in win.status.get_label()
            import io, types
            proc=types.SimpleNamespace(stdin=io.BytesIO())
            win.admin=proc
            win.receive(proc,True,{"id":{"util_gpu":42}})
            assert win.extra["id"]["util_gpu"]==42
            win.authorize(win.unlock)
            assert proc.stdin.closed and win.admin is None and not win.extra
            win.admin=types.SimpleNamespace(stdin=io.BytesIO())
            win.finished(win.admin,True,126)
            assert win.admin is None
            ok=True
        finally:
            win.close()
            app.quit()
    GLib.timeout_add(1200,lambda:win.stack.set_visible_child_name('gpu'))
    GLib.timeout_add(2000,lambda:win.stack.set_visible_child_name('cpu'))
    GLib.timeout_add(2700,lambda:win.stack.set_visible_child_name('network'))
    GLib.timeout_add(3400,lambda:win.stack.set_visible_child_name('sensors'))
    GLib.timeout_add(4100,finish)
app.connect('activate',test)
app.run([])
assert ok
