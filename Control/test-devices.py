# SPDX-License-Identifier: GPL-2.0-or-later
"""Run with the extracted shell extension in PYTHONPATH. No real eject operations."""
from unittest.mock import Mock
from gi.repository import GLib, Gio
import devices as d
ns=d.NS
disk={ns+'.Drive':{'Size':10**9,'Model':'Demo'},ns+'.Drive.Ata':{'SmartUpdated':5,'SmartFailing':True}}
objects={'/drive':disk,'/block':{ns+'.Block':{'Drive':'/drive','Device':b'/dev/test\0'},
         ns+'.Filesystem':{'MountPoints':[b'/\0']}}}
row=d.inventory(objects)[0]
assert row[5] and row[3]=={'/dev/test'} and row[4][0][2] is not None
assert row[2]==d._('Warnung')
assert d.health({})==d._('Keine Messdaten verfügbar')
drive=Mock()
drive.can_stop.return_value=False
drive.can_eject.return_value=False
assert d.operation(drive) is None
drive.can_eject.return_value=True
assert d.operation(drive)=='eject_with_operation'
drive.can_stop.return_value=True
assert d.operation(drive)=='stop'
window=Mock(busy=False,serial=0)
window.monitor.get_connected_drives.return_value=[drive]
for success in (True,False):
    d.Devices.remove_drive(window,drive)
    flags,operation,cancel,callback=drive.stop.call_args.args
    assert flags==Gio.MountUnmountFlags.NONE and operation is None and window.busy
    assert not window.refresh.called
    if not success:
        drive.stop_finish.side_effect=GLib.Error('busy')
    callback(drive,object())
    assert not window.busy and window.refresh.called
    assert (d._('Laufwerk sicher entfernt')==window.refresh.call_args.kwargs['message'])==success
    window.refresh.reset_mock()
window.monitor.get_connected_drives.return_value=[]
drive.stop.reset_mock()
d.Devices.remove_drive(window,drive)
drive.stop.assert_not_called()
print('Device inventory, protected disk, SMART, safe removal and busy/disconnected drives OK')

from drive_smart import inventory_with_smart
bus=Mock()
snap=Mock()
ctrl=ns+'.NVMe.Controller'
snap.unpack.return_value=({'/disk':{ctrl:{'State':'live','SmartUpdated':0}}},)
bus.call_sync.return_value=snap
inventory_with_smart(bus)
assert [c.args[3] for c in bus.call_sync.call_args_list]==['GetManagedObjects','SmartUpdate','GetManagedObjects']
assert bus.call_sync.call_args_list[1].args[4].unpack()[0]['auth.no_user_interaction']
monitor=Mock()
vol=Mock()
vol.get_identifier.return_value='/dev/test'
monitor.get_volumes.return_value=[vol]
point='/media/'+GLib.get_user_name()+'/test'
mount=vol.get_mount()
mount.get_root().get_path.return_value=point
assert list(d.user_mounts(monitor,{'/dev/test'},[(point,'',0)],False))==[mount]
assert not list(d.user_mounts(monitor,{'/dev/test'},[(point,'',0)],True))
monitor.get_mounts.return_value=[mount]
window.monitor=monitor
d.Devices.remove_drive(window,mount,True)
flags,op,cancel,callback=mount.unmount_with_operation.call_args.args
assert flags==Gio.MountUnmountFlags.NONE and window.busy and not window.refresh.called
mount.unmount_with_operation_finish.return_value=True
callback(mount,object())
assert not window.busy and window.refresh.call_args.kwargs['message']==d._('Volume ausgehängt')
print('NVMe refresh and per-volume unmount OK')
