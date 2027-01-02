# SPDX-License-Identifier: GPL-2.0-or-later
import sys
sys.path.insert(0,sys.argv[1])
from main import Monitor,Gtk,GLib
from readings import percent,gpu_frames
assert percent((100,50),(140,60))==75
assert percent((100,50),(100,50)) is None
sample=next(gpu_frames('T\t1\nG\tid\tIntel\tsysfs\nM\tutil_gpu\t?\tpermission\t%\nM\tvideo\t0\t\t%\nE\nZ\n'.splitlines()))
assert 'util_gpu' not in sample['id'] and sample['id']['video']==0
from readings import Traffic,speed,GPUHistory,sensors
from details import missing,reading
from unittest.mock import patch
from pathlib import Path
from tempfile import TemporaryDirectory
import errno
tr=lambda a,b:b
assert reading(sample['id'],'util_gpu',tr)=='Permission denied'
assert reading(sample['id'],'video',tr)=='0.0 %'
assert reading(sample['id'],'temp',tr)=='No reading'
with TemporaryDirectory() as tmp:
    chip=Path(tmp)/'hwmon0'
    chip.mkdir()
    (chip/'temp1_input').write_text('0')
    assert list(sensors(root=Path(tmp)).values())==[0]
    for code,status in [(errno.EACCES,'permission'),(errno.ENOTSUP,'unsupported'),(errno.EIO,'unavailable')]:
        errors={}
        with patch.object(Path,'read_text',side_effect=OSError(code,'test')):
            assert not sensors(errors,Path(tmp)) and list(errors.values())==[status]
from collector.gpu_collector import Nvidia,DeviceTelemetry,readings
adapter=Nvidia.__new__(Nvidia)
adapter.denied=set()
adapter.unsupported=set()
adapter.failures=set()
def fail_query(name,code):
    def query(*args):
        exc=RuntimeError()
        exc.value=code
        raise exc
    query.__name__=name
    assert adapter._read(query,None) is None
fail_query('nvmlDeviceGetFanSpeed',3)
fail_query('nvmlDeviceGetEnforcedPowerLimit',4)
fail_query('nvmlDeviceGetTemperature',999)
assert adapter.unsupported=={'fan'} and adapter.denied=={'power_limit_w'}
gpu=DeviceTelemetry(index=0,mem_used=2**30,mem_total=4*2**30,util_gpu=0,pcie_rx_kbs=250)
data={k:(v,why,u) for k,v,why,u in readings(gpu,adapter.denied,adapter.unsupported)}
assert data['fan'][1]=='unsupported' and data['power_limit_w'][1]=='permission'
assert data['temp'][1]=='unavailable' and data['util_gpu'][0]=='0'
assert data['vram']==('25.0','','%') and data['mem_used']==('1024.0','','MiB')
assert data['pcie_rx_kbs']==('250','','kB/s')
h=GPUHistory()
for i in range(65):
    h.sample({'a':{'util_gpu':i},'b':{'temp':0}}, {'b':{'util_gpu':12}})
assert list(h.series['a']['util_gpu'])==list(range(5,65))
assert h.series['b']['util_gpu'][-1]==12
h.sample({'b':{}},{})
assert 'a' not in h.series and h.series['b']['util_gpu'][-1] is None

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
            pair={'id':sample['id'],'second':dict(name='AMD',source='sysfs',util_gpu=55,util_gpu_unit='%',reasons={'video':'unsupported'})}
            win.receive(win.collector,False,pair)
            win.refresh({'cpu':1},{'MemAvailable':1,'MemTotal':2},{},{})
            win.gpu_rows['second'].emit('clicked')
            assert win.selected=='second' and win.charts[2].history[-1]==55
            from main import tr as translate
            assert win.charts[10].value.get_label()==missing('unsupported',translate)
            win.gpu_rows['id'].emit('clicked')
            assert win.charts[2].history[-1] is None
            assert win.charts[2].value.get_label()==missing('permission',translate)
            win.receive(win.collector,False,sample)
            assert not win.gpu_rows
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
