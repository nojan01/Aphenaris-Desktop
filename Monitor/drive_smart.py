# SPDX-License-Identifier: GPL-2.0-or-later
"""Read UDisks inventory on a worker thread. Never request elevation."""
import time
from gi.repository import Gio, GLib

NS='org.freedesktop.UDisks2'
NVME=NS+'.NVMe.Controller'


def inventory_with_smart(bus):
    def get():
        return bus.call_sync(NS,'/org/freedesktop/UDisks2','org.freedesktop.DBus.ObjectManager',
                             'GetManagedObjects',None,None,0,5000,None).unpack()[0]
    objects=get()
    refreshed=False
    for path,obj in objects.items():
        ctrl=obj.get(NVME)
        if not ctrl or ctrl.get('State')!='live' or time.time()-ctrl.get('SmartUpdated',0)<300:
            continue
        try:
            options={'auth.no_user_interaction':GLib.Variant('b',True)}
            bus.call_sync(NS,path,NVME,'SmartUpdate',GLib.Variant('(a{sv})',(options,)),
                          None,Gio.DBusCallFlags.NONE,6000,None)
            refreshed=True
        except GLib.Error:
            # Missing rights or driver support must not hide other drives.
            continue
    return get() if refreshed else objects
