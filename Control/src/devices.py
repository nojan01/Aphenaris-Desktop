# SPDX-License-Identifier: GPL-2.0-or-later
import os
from drive_smart import inventory_with_smart
import threading
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gio, GLib, Gtk
from vel_text import tr as _

NS='org.freedesktop.UDisks2'
def path(raw):
    return os.fsdecode(bytes(raw).rstrip(b'\0'))

def health(obj):
    disk=obj.get(NS+'.NVMe.Controller') or obj.get(NS+'.Drive.Ata',{})
    if not disk.get('SmartUpdated'):
        return _('Keine Messdaten verfügbar')
    warning=disk.get('SmartCriticalWarning',disk.get('SmartFailing'))
    parts=[_('Keine Messdaten verfügbar') if warning is None else
           _('Warnung') if warning else _('Keine kritische Warnung')]
    if disk.get('SmartTemperature',0)>0:
        parts.append(f"{disk['SmartTemperature']-273.15:.0f} °C")
    if 'SmartPowerOnHours' in disk or 'SmartPowerOnSeconds' in disk:
        parts.append(str(disk.get('SmartPowerOnHours',disk.get('SmartPowerOnSeconds',0)//3600))+' h')
    return '   ·   '.join(parts)

def inventory(objects):
    result=[]
    for key,obj in objects.items():
        d=obj.get(NS+'.Drive')
        if not d or not d.get('Size'):
            continue
        nodes=set()
        mounts=[]
        system=False
        for child in objects.values():
            block=child.get(NS+'.Block',{})
            if block.get('Drive')!=key:
                continue
            node=path(block.get('Device',[]))
            if node:
                nodes.add(node)
            if child.get(NS+'.Swapspace',{}).get('Active'):
                system=True
            for raw in child.get(NS+'.Filesystem',{}).get('MountPoints',[]):
                point=path(raw)
                if point=='/' or point.startswith(('/boot','/usr','/var','/home','/etc','/opt')):
                    system=True
                try:
                    stat=os.statvfs(point)
                    space=GLib.format_size(stat.f_bavail*stat.f_frsize)+' '+_('frei')+' / '+GLib.format_size(stat.f_blocks*stat.f_frsize)
                    ratio=1-stat.f_bavail/max(stat.f_blocks,1)
                except OSError:
                    space,ratio=_('Keine Messdaten verfügbar'),None
                mounts.append((point,space,ratio))
        title=' '.join(filter(None,[d.get('Vendor'),d.get('Model')])) or _('Laufwerk')
        result.append((title,GLib.format_size(d['Size']),health(obj),nodes,mounts,system))
    return result

def user_mounts(monitor,nodes,mounts,system):
    if system:
        return
    points={point for point,_,_ in mounts}
    user=GLib.get_user_name()
    for volume in monitor.get_volumes():
        if volume.get_identifier('unix-device') not in nodes:
            continue
        mount=volume.get_mount()
        if not mount or not mount.can_unmount():
            continue
        point=mount.get_root().get_path()
        if point and point in points and os.path.dirname(point) in ('/media/'+user,'/run/media/'+user):
            yield mount


def operation(drive):
    if drive.can_stop():
        return 'stop'
    if drive.can_eject():
        return 'eject_with_operation'
    return None

class Devices(Gtk.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title=_('Geräteverwaltung'),default_width=640,default_height=540)
        self.monitor=Gio.VolumeMonitor.get()
        self.closed=self.busy=False
        self.serial=0
        header=Gtk.HeaderBar()
        refresh=Gtk.Button(icon_name='view-refresh-symbolic',tooltip_text=_('Aktualisieren'))
        refresh.connect('clicked',self.refresh)
        header.pack_end(refresh)
        self.set_titlebar(header)
        outer=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin_top=14,margin_bottom=14,margin_start=16,margin_end=16)
        self.set_child(outer)
        self.status=Gtk.Label(xalign=0,wrap=True)
        outer.append(self.status)
        self.list=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12)
        outer.append(Gtk.ScrolledWindow(child=self.list,vexpand=True,hscrollbar_policy=Gtk.PolicyType.NEVER))
        self.ids=[self.monitor.connect(signal,self.refresh) for signal in
                  ('drive-connected','drive-disconnected','mount-added','mount-removed')]
        self.connect('close-request',self.close_request)
        self.refresh()

    def close_request(self,*args):
        if self.busy:
            return True
        self.closed=True
        for ident in self.ids:
            self.monitor.disconnect(ident)
        return False

    def refresh(self,*args,message=''):
        if self.closed or self.busy:
            return
        self.serial+=1
        serial=self.serial
        self.status.set_text(message or _('Messwerte werden geladen …'))
        self.list.set_sensitive(False)
        def collect():
            try:
                bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
                rows=inventory(inventory_with_smart(bus))
                GLib.idle_add(self.show_rows,serial,rows,message)
            except Exception as error:
                GLib.idle_add(self.show_rows,serial,[],message+' '+str(error))
        threading.Thread(target=collect,daemon=True).start()

    def show_rows(self,serial,rows,message):
        if self.closed or serial!=self.serial:
            return
        while self.list.get_first_child():
            self.list.remove(self.list.get_first_child())
        self.list.set_sensitive(True)
        self.status.set_text(message or (_('Keine Laufwerke gefunden') if not rows else _('Laufwerke und Speicherplatz')))
        drives={d.get_identifier('unix-device'):d for d in self.monitor.get_connected_drives()}
        for name,size,smart,nodes,mounts,system in rows:
            card=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=9,margin_top=14,margin_bottom=14,margin_start=14,margin_end=14)
            self.list.append(Gtk.Frame(child=card))
            head=Gtk.Box(spacing=10)
            head.append(Gtk.Image(icon_name='drive-harddisk-symbolic',pixel_size=24))
            head.append(Gtk.Label(label=name+' · '+size,wrap=True,xalign=0,hexpand=True,css_classes=['heading']))
            card.append(head)
            card.append(Gtk.Label(label='SMART   '+smart,wrap=True,xalign=0))
            if nodes:
                card.append(Gtk.Label(label='  '.join(sorted(nodes)),wrap=True,xalign=0,css_classes=['dim-label']))
            for point,space,ratio in mounts:
                card.append(Gtk.Label(label=point+'   ·   '+space,xalign=0,wrap=True,selectable=True))
                if ratio is not None:
                    card.append(Gtk.ProgressBar(fraction=max(0,min(1,ratio))))
            drive=next((drives[n] for n in nodes if n in drives),None)
            if drive and not system and operation(drive):
                button=Gtk.Button(label=_('Sicher entfernen'))
                button.connect('clicked',self.confirm,drive,name)
                head.append(button)
            elif not system:
                for mount in user_mounts(self.monitor,nodes,mounts,system):
                    button=Gtk.Button(label=_('Aushängen')+' · '+mount.get_name())
                    button.connect('clicked',self.confirm,mount,mount.get_root().get_path(),True)
                    card.append(button)
        return False

    def confirm(self,button,drive,name,unmount=False):
        dialog=Gtk.MessageDialog(transient_for=self,modal=True,text=_('Volume aushängen?') if unmount else _('Laufwerk sicher entfernen?'),
            secondary_text=name+'\n'+(_('Nur dieses Volume wird ausgehängt. Das Gerät bleibt eingeschaltet.') if unmount else _('Alle Volumes dieses Laufwerks werden ausgehängt. Speichere offene Dateien zuerst.')))
        dialog.add_button(_('Abbrechen'),Gtk.ResponseType.CANCEL)
        dialog.add_button(_('Aushängen') if unmount else _('Sicher entfernen'),Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        def response(d,code):
            d.destroy()
            if code==Gtk.ResponseType.OK and not self.closed:
                self.remove_drive(drive,unmount)
        dialog.connect('response',response)
        dialog.present()

    def remove_drive(self,drive,unmount=False):
        action='unmount_with_operation' if unmount else operation(drive)
        present=self.monitor.get_mounts() if unmount else self.monitor.get_connected_drives()
        if self.busy or not action or drive not in present or (unmount and not drive.can_unmount()):
            return
        self.busy=True
        self.serial+=1
        self.list.set_sensitive(False)
        self.status.set_text(_('Volume wird ausgehängt …') if unmount else _('Laufwerk wird entfernt …'))
        def done(device,result):
            try:
                ok=getattr(device,action+'_finish')(result)
                message=(_('Volume ausgehängt') if unmount else _('Laufwerk sicher entfernt')) if ok else _('Entfernen fehlgeschlagen')
            except GLib.Error as error:
                message=_('Entfernen fehlgeschlagen')+' · '+error.message
            self.busy=False
            self.refresh(message=message)
        getattr(drive,action)(Gio.MountUnmountFlags.NONE,None,None,done)

if __name__=='__main__':
    app=Gtk.Application(application_id='local.aphenaris.Devices')
    app.connect('activate',lambda a:(a.get_active_window() or Devices(a)).present())
    app.run(None)
