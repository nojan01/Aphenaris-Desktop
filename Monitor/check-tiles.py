# SPDX-License-Identifier: GPL-2.0-or-later
import sys
sys.path.insert(0,sys.argv[1])
import main
from details import collect,address_rows
records=[dict(family='inet',local='192.0.2.3',prefixlen=24),
         dict(family='inet',local='198.51.100.7',prefixlen=20),
         dict(family='inet6',local='2001:db8::1',prefixlen=64)]
assert [v for k,v in address_rows(records,main.tr)]==[
    '192.0.2.3','255.255.255.0 (/24)','198.51.100.7','255.255.240.0 (/20)','2001:db8::1','/64']
assert len(address_rows([],main.tr))==2
from gi.repository import Gtk,GLib
demo='Memory Device\n\tSize: 16 GB\n\tLocator: DIMM A\n\tType: DDR5\n\tManufacturer: Example\n'
assert 'DDR5' in str(collect('ram',main.tr,demo,{},None,None))
app=Gtk.Application()
done=[]
def test(app):
    main.activate(app)
    win=app.get_active_window()
    def click(i):
        win.stack.set_visible_child_name('overview' if i<6 else 'gpu')
        win.charts[i].get_parent().emit('clicked')
    def check(i):
        d=win.details
        body=d.scroll.get_child().get_child()
        assert isinstance(body,Gtk.Box) and isinstance(body.get_first_child(),Gtk.Grid)
        print(i,d.kind,body.get_first_child().get_first_child().get_label())
        done.append(i)
        d.close()
    for i in range(12):
        GLib.timeout_add(1800+i*550,click,i)
        GLib.timeout_add(2260+i*550,check,i)
    GLib.timeout_add(8600,win.close)
app.connect('activate',test)
app.run([])
assert done==list(range(12))
