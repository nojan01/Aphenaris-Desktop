# © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
import os
import platform
import subprocess
import threading
from pathlib import Path
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gio, GLib, Gtk, Gdk, Pango
from vel_text import tr as _

def text(path):
    try:
        return Path(path).read_text(errors='replace').strip()
    except OSError:
        return ''

def system():
    cpu = next((line.partition(':')[2].strip() for line in text('/proc/cpuinfo').splitlines()
                if line.startswith('model name')), platform.machine())
    mem = {s.split(':')[0]:int(s.split()[1])*1024 for s in text('/proc/meminfo').splitlines()
           if s.startswith(('MemTotal:', 'MemAvailable:'))}
    uptime = int(float(text('/proc/uptime').split()[0])//60)
    yield _('Betriebssystem'), GLib.get_os_info('PRETTY_NAME') or 'Linux'
    yield 'Kernel', platform.release()
    yield _('Laufzeit'), f'{uptime//60} h {uptime%60} min'
    yield 'CPU', cpu
    yield _('Logische Prozessoren'),str(os.cpu_count())
    if mem:
        yield 'RAM',GLib.format_size(mem.get('MemTotal',0))
        yield _('Verfügbarer Speicher'),GLib.format_size(mem.get('MemAvailable',0))
    for key,label in [('product_name','Modell'),('board_name','Hauptplatine'),('bios_version','BIOS')]:
        yield _(label),text('/sys/class/dmi/id/'+key) or '—'
    for card in sorted(Path('/sys/class/drm').glob('card[0-9]*')):
        if '-' not in card.name and (card/'device/driver').exists():
            yield 'GPU · '+card.name,(card/'device/driver').resolve().name

def sensors():
    for path in sorted(Path('/sys/class/hwmon').glob('hwmon*/temp*_input')):
        value=text(path)
        if value.lstrip('-').isdigit() and -50000<int(value)<200000:
            label=text(path.with_name(path.name.replace('input','label'))) or path.stem.split('_')[0]
            yield text(path.parent/'name')+' · '+label, f'{int(value)/1000:.1f} °C'

def drives():
    ns='org.freedesktop.UDisks2'
    bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    objects=bus.call_sync(ns,'/org/freedesktop/UDisks2','org.freedesktop.DBus.ObjectManager',
                          'GetManagedObjects',None,None,0,5000,None).unpack()[0]
    for obj in objects.values():
        drive=obj.get(ns+'.Drive')
        if not drive or not drive.get('Size'):
            continue
        yield drive.get('Model') or _('Laufwerk'),GLib.format_size(drive['Size'])
        ata=obj.get(ns+'.Drive.Ata',{})
        nvme=obj.get(ns+'.NVMe.Controller',{})
        smart=nvme or ata
        if not smart.get('SmartUpdated'):
            yield 'SMART',_('Keine Messdaten verfügbar')
            continue
        warning=nvme.get('SmartCriticalWarning') if nvme else ata.get('SmartFailing')
        if warning is not None:
            yield 'SMART',_('Warnung') if warning else _('Keine kritische Warnung')
        hours=nvme.get('SmartPowerOnHours') if nvme else ata.get('SmartPowerOnSeconds')
        if hours is not None:
            yield _('Betriebsstunden'),str(hours if nvme else hours//3600)+' h'
        temp=smart.get('SmartTemperature',0)
        if temp:
            yield _('Temperatur'),f'{temp-273.15:.1f} °C'
        yield _('Messzeit'),GLib.DateTime.new_from_unix_local(smart['SmartUpdated']).format('%x %X')

def log():
    result=subprocess.run(['/usr/bin/journalctl','-k','-b','-p','warning','-n','100','--no-pager','-o','short-monotonic'],
                          capture_output=True,timeout=8,text=True,errors='replace')
    data=result.stdout.strip()
    if not data or data=='-- No entries --' or result.returncode:
        return _('Keine sichtbaren Warnungen oder keine Leseberechtigung.')
    return data

CSS=b"""
window.atlas {background:linear-gradient(130deg,#081623,#101931 56%,#201738);color:#e5f3ff;}
.atlas headerbar {background:linear-gradient(100deg,#073944,#132d59,#382061);color:white;}
.atlas .metric {background:#16233b;border:1px solid #293d5d;border-radius:10px;padding:12px;}
.atlas .value {color:#81efff;font-weight:bold;}
.atlas .metric:hover {background:#1b3050;}
.atlas .heading {color:#8be8ff;font-size:16px;}
"""

def activate(app):
    if app.get_active_window():
        app.get_active_window().present()
        return
    css=Gtk.CssProvider()
    css.load_from_data(CSS)
    Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),css,700)
    win=Gtk.ApplicationWindow(application=app,title='Aphenaris Atlas',default_width=850,default_height=620)
    win.add_css_class('atlas')
    title=Gtk.HeaderBar()
    win.set_titlebar(title)
    refresh=Gtk.Button(icon_name='view-refresh-symbolic',tooltip_text=_('Aktualisieren'))
    title.pack_end(refresh)
    main=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=14,margin_start=20,margin_end=20,margin_top=18,margin_bottom=18)
    win.set_child(main)
    stack=Gtk.Stack(vexpand=True)
    main.append(Gtk.StackSwitcher(stack=stack,halign=Gtk.Align.CENTER))
    main.append(stack)
    views=[]
    for i,label in enumerate(['System','Laufwerke','Temperaturen','Kernelstartprotokoll']):
        view=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        stack.add_titled(view,str(i),_(label))
        views.append(view)
    status=Gtk.Label(xalign=0,css_classes=['dim-label'])
    main.append(status)
    def finish(index,rows):
        if not win.get_visible():
            return
        box=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=6)
        for key,value in rows:
            row=Gtk.Box(spacing=14,css_classes=['metric'])
            if key:
                row.append(Gtk.Label(label=key,wrap=True,xalign=0,hexpand=True))
            row.append(Gtk.Label(label=value,wrap=True,wrap_mode=Pango.WrapMode.WORD_CHAR,
                                 xalign=0,selectable=True,hexpand=not key,
                                 css_classes=['value' if key else 'monospace']))
            box.append(row)
        views[index].set_child(box)
        if index==3:
            refresh.set_sensitive(True)
            status.set_text(_('Letzte Aktualisierung')+'   '+GLib.DateTime.new_now_local().format('%X'))
    def collect():
        for i,func in enumerate([system,drives,sensors,lambda:[('',log())]]):
            try:
                rows=list(func()) or [('',_('Keine Messdaten verfügbar'))]
            except Exception as exc:
                rows=[('',str(exc))]
            GLib.idle_add(finish,i,rows)
    def reload(*args):
        refresh.set_sensitive(False)
        status.set_text(_('Messwerte werden geladen …'))
        threading.Thread(target=collect,daemon=True).start()
    refresh.connect('clicked',reload)
    win.present()
    reload()

if __name__=='__main__':
    if os.access('/usr/bin/aphenaris-atlas',os.X_OK):
        os.execl('/usr/bin/aphenaris-atlas','aphenaris-atlas','--overview')
    if Path('/usr/lib/aphenaris-monitor/inventory.py').is_file() and os.access('/usr/bin/aphenaris-monitor',os.X_OK):
        os.execl('/usr/bin/aphenaris-monitor','aphenaris-monitor','--overview')
    app=Gtk.Application(application_id='local.aphenaris.Atlas')
    app.connect('activate',activate)
    app.run(None)
