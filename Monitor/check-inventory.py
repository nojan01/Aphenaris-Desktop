# SPDX-License-Identifier: GPL-2.0-or-later
import sys,tempfile
from pathlib import Path
sys.path.insert(0,sys.argv[1])
import main,details,inventory
from gi.repository import Gtk,GLib
tr=lambda a,b:b
dmi="""Memory Device
	Locator: DIMM A
	Size: 16 GB
	Type: DDR5
	Total Width: 72 bits
	Data Width: 64 bits
	Serial Number: TEST-A

Memory Device
	Locator: DIMM B
	Size: No Module Installed

System Power Supply
	Name: Example
	Max Power Capacity: 750 W
	Status: Present, OK
	Hot Replaceable: Yes

Cooling Device
	Type: Fan
	Nominal Speed: 2000 rpm
"""
ram=str(details.collect('ram',tr,dmi,{},None,None))
assert all(x in ram for x in ('DIMM A','DIMM B','TEST-A','DDR5','ECC'))
with tempfile.TemporaryDirectory() as t:
    root=Path(t)
    for path,value in {'class/fc_host/host1/port_name':'0x1234','class/fc_host/host2/port_state':'Offline',
                       'class/fc_host/host1/statistics/invalid_crc_count':'0x12',
                       'class/hwmon/hwmon0/fan1_input':'0','class/hwmon/hwmon0/fan2_input':'1320'}.items():
        f=root/path
        f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(value)
    for kind,values in [('fc',['0x1234','Offline','18']),('fans',['0 RPM','1320 RPM','2000 rpm','4250 RPM']),
                        ('power',['750 W','Redundancy','OK'])]:
        items=[]
        inventory.inventory(kind,lambda *a:items.append(a),lambda a,b,c:(b,c),tr,dmi,
          'Fan 1 | 11h | ok | 1 | 4250 RPM\nPower Redundancy | 12h | ok | 2 | OK',root)
        assert all(x in str(items) for x in values),items
    from unittest.mock import patch
    dev=inventory.dev
    ids=['0000:01:00.0','0000:02:00.0']
    controllers=[dev.StorageController(a,'Identical',firmware='v1',kind='NVMe') for a in ids]
    controllers.append(dev.StorageController('0000:03:00.0','External',kind='RAID'))
    disks=[dev.Disk('nvme0n1','SSD'),dev.Disk('nvme1n1','SSD')]
    (root/'block').mkdir()
    for d,addr in zip(disks,reversed(ids)):
        node=root/'devices'/addr/'nvme'/d.name
        node.mkdir(parents=True)
        (root/'block'/d.name).symlink_to(node)
    with patch.object(dev,'read_controllers',return_value=controllers),patch.object(dev,'read_disks',return_value=disks):
        separate,pairs=inventory.storage(root,[])
        assert separate==controllers[2:] and [c.pci for d,c in pairs]==ids[::-1]
        (root/'block/nvme0n1').unlink()
        separate,pairs=inventory.storage(root,[])
        assert controllers[1] in separate and pairs[0][1] is None
print('Inventory fixtures OK')
app=Gtk.Application()
done=[]
def test(app):
    main.activate(app)
    w=app.get_active_window()
    page=w.system_page
    w.stack.set_visible_child_name('system')
    def advance():
        child=page.scroll.get_child()
        if not child or not isinstance(child.get_child(),Gtk.Box):return True
        if page.kind=='journal':
            assert child.get_child().get_first_child().get_first_child().get_label() in ('Journal','Kernel')
        done.append(page.kind)
        if len(done)==page.select.get_model().get_n_items():
            w.close()
            app.quit()
            return False
        page.select.set_selected(len(done))
        return True
    GLib.timeout_add(200,advance)
app.connect('activate',test)
app.run([])
assert len(done)==14,done
print('Atlas UI OK',done)
