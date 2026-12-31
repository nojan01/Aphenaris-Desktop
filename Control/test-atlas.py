import atlas
from gi.repository import Gtk, Gio, GLib
import time
assert len(list(atlas.system()))>=6
print('Atlas sensors',len(list(atlas.sensors())))
disk=list(atlas.drives())
print('Atlas drives',len(disk),'SMART',sum(key=='SMART' for key,val in disk))
assert atlas.log()
app=Gtk.Application(application_id='local.aphenaris.Atlas.Test',flags=Gio.ApplicationFlags.NON_UNIQUE)
app.register()
atlas.activate(app)
win=app.get_active_window()
stack=list(win.get_child())[1]
limit=time.monotonic()+15
while not win.get_titlebar().get_last_child() or not all(stack.get_child_by_name(str(i)).get_child() for i in range(4)):
    GLib.MainContext.default().iteration(False)
    time.sleep(.005)
    assert time.monotonic()<limit
for i in range(4):
    stack.set_visible_child_name(str(i))
    assert stack.get_visible_child().get_child().get_child().get_first_child()
win.close()
print('Atlas GTK OK')
