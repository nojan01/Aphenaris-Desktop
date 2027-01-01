#!/usr/bin/python3
# SPDX-License-Identifier: GPL-2.0-or-later
# © 2026 N. Jander
import gi
gi.require_version('Gtk','4.0')
from gi.repository import Gtk, Gdk, GLib, Gio
import json, os, subprocess, sys, threading, time
from collections import deque
from pathlib import Path
from readings import Host, gpu_frames, speed
from details import Details, SystemPage
from panels import Panel, panel_settings
from language import read_language

BASE = Path(__file__).resolve().parent
HELPER = '/usr/lib/aphenaris-monitor/gpu-access'
lang, custom = read_language({'en'})

def tr(de,en):
    return custom.get(de) or (en if lang=='en' else de)

def box(vertical=False, spacing=10):
    return Gtk.Box(orientation=Gtk.Orientation.VERTICAL if vertical else Gtk.Orientation.HORIZONTAL, spacing=spacing)

def number(value,unit):
    if value is None:
        return '—'
    s = f'{value:.1f}'
    return (s.replace('.',',') if lang=='de' else s)+' '+unit

def rate(value):
    return speed(value,',' if lang=='de' else '.')

class Chart(Gtk.Box):
    def __init__(self,color):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=5,hexpand=True,vexpand=True)
        self.add_css_class('card')
        self.history=deque(maxlen=60)
        self.color=color
        self.title=Gtk.Label(xalign=0,ellipsize=3)
        self.value=Gtk.Label(xalign=0,css_classes=['metric'])
        self.plot=Gtk.DrawingArea(content_height=48,vexpand=True)
        self.plot.set_draw_func(self.draw)
        for w in self.title,self.value,self.plot:
            self.append(w)

    def update(self,title,value,unit):
        self.title.set_label(title)
        self.title.set_tooltip_text(title)
        self.value.set_label(rate(value) if unit=='B/s' else number(value,unit))
        self.history.append(value)
        self.plot.queue_draw()

    def draw(self,area,c,w,h):
        c.set_source_rgba(0.65,0.8,1,0.13)
        for i in range(1,5):
            c.rectangle(0,(h-3)*i/4,w,1)
        c.fill()
        scale=max([1]+[x for x in self.history if x is not None])*1.15
        if self.value.get_label().endswith('%'):
            scale=100
        c.set_source_rgb(*self.color)
        c.set_line_width(2)
        start=True
        for i,x in enumerate(reversed(self.history)):
            if x is None:
                start=True
                continue
            px,py=w-i*w/59, h-2-(h-4)*x/scale
            if start:
                c.move_to(px,py)
                start=False
            c.line_to(px,py)
        c.stroke()

class Monitor(Gtk.ApplicationWindow):
    def __init__(self,app):
        super().__init__(application=app,title='Aphenaris Atlas',
                         default_width=940,default_height=620)
        self.set_icon_name('local.aphenaris.Monitor')
        self.host=Host()
        self.settings=panel_settings()
        if self.settings:
            self.host.interval=self.settings.get_int('panel-interval')
            self.settings.connect('changed::panel-interval',self.interval_changed)
        self.stopped=threading.Event()
        self.devices={}
        self.extra={}
        self.admin=None
        self.collector=None
        self.selected=None
        self.details=None
        self.last_net=None
        self.dmi=None
        self.charts=[]
        header=Gtk.HeaderBar()
        self.set_titlebar(header)
        self.pause=Gtk.ToggleButton(icon_name='media-playback-pause-symbolic',tooltip_text=tr('Anzeige pausieren','Pause display'))
        header.pack_start(self.pause)
        self.unlock=Gtk.Button()
        self.unlock.connect('clicked',self.authorize)
        header.pack_end(self.unlock)
        root=box(True)
        self.set_child(root)
        self.stack=stack=Gtk.Stack(vexpand=True)
        root.append(Gtk.StackSwitcher(stack=stack,halign=Gtk.Align.CENTER,margin_top=12))
        row=box()
        self.keys=[]
        self.gpus=Gtk.DropDown(hexpand=True)
        self.gpus.connect('notify::selected',self.switch)
        row.append(self.gpus)
        row.append(self.pause_label())
        root.append(row)
        root.append(stack)
        for key,title in [('overview',tr('Übersicht','Overview')),('gpu',tr('Grafik','Graphics'))]:
            grid=Gtk.Grid(column_spacing=12,row_spacing=12,column_homogeneous=True,row_homogeneous=True)
            if key=='gpu':
                graphics=box(True)
                graphics.append(grid)
                self.codecs=Gtk.Label(xalign=0,css_classes=['reading'])
                graphics.append(self.codecs)
                stack.add_titled(graphics,key,title)
            else:
                stack.add_titled(grid,key,title)
            for i,color in enumerate([(0,.88,1),(.67,.53,1),(.33,.9,.7),(1,.65,.36),(.38,.69,1),(.93,.51,.86)]):
                chart=Chart(color)
                kind=('cpu','ram','gpu','sensors','network','network')[i] if key=='overview' else 'gpu'
                title={'cpu':tr('Prozessoren','Processors'),'ram':tr('Arbeitsspeicher','Memory'),
                       'gpu':tr('Grafikkarte','Graphics card'),'sensors':tr('Sensoren','Sensors'),
                       'network':tr('Netzwerk','Network')}[kind]
                tile=Gtk.Button(child=chart,css_classes=['hardware'],tooltip_text=title+' · '+tr('Hardwaredetails','Hardware details'))
                tile.set_cursor_from_name('pointer')
                tile.connect('clicked',self.open_details,kind,title)
                grid.attach(tile,i%3,i//3,1,1)
                self.charts.append(chart)
        self.cores=Panel(3)
        self.network=Panel(1)
        self.sensors=Panel(2)
        stack.add_titled(self.cores,'cpu','CPU')
        stack.add_titled(self.network,'network',tr('Netzwerk','Network'))
        stack.add_titled(self.sensors,'sensors',tr('Sensoren','Sensors'))
        self.system_page=SystemPage(self,tr)
        stack.add_titled(self.system_page,'system','System')
        def visibility(*args):
            if stack.get_visible_child_name()=='system':
                self.system_page.refresh()
            else:
                self.system_page.clear()
            row.set_visible(stack.get_visible_child_name()!='system')
            self.gpus.set_visible(stack.get_visible_child_name() in ('overview','gpu'))
        stack.connect('notify::visible-child-name',visibility)
        self.status=Gtk.Label(xalign=0,wrap=True,margin_bottom=10)
        root.append(self.status)
        self.reset_access()
        self.connect('close-request',self.stop)
        threading.Thread(target=self.worker,daemon=True).start()
        self.collector=subprocess.Popen(['/usr/bin/python3','-I',str(BASE/'collector/gpu_collector.py'),'--parent-pid',str(os.getpid())],stdout=subprocess.PIPE,text=True,errors='replace')
        threading.Thread(target=self.read,args=(self.collector,False),daemon=True).start()

    def open_details(self,button,kind,title):
        if self.details:
            self.details.close()
        self.details=Details(self,kind,title,tr)
        self.details.present()

    def interval_changed(self,settings,key):
        self.host.interval=settings.get_int(key)

    def pause_label(self):
        label=Gtk.Label(label=tr('Verlauf · 60 Sekunden','History · 60 seconds'))
        self.pause.connect('toggled',lambda b: label.set_label(tr('Anzeige pausiert','Display paused') if b.get_active() else tr('Verlauf · 60 Sekunden','History · 60 seconds')))
        return label

    def switch(self,combo,*args):
        index=combo.get_selected()
        self.selected=self.keys[index] if index<len(self.keys) else None
        for chart in self.charts[6:]+[self.charts[2]]:
            chart.history.clear()

    def reset_access(self):
        self.dmi=None
        self.ipmi=None
        if self.stack.get_visible_child_name()=='system':
            self.system_page.refresh()
        if self.details:
            self.details.reload()
        self.unlock.set_label(tr('Weitere Messwerte freischalten','Unlock more metrics'))
        self.status.set_label(tr('— Ohne Messwert. DMI-Daten und GPU-Zähler erfordern ggf. Administratorrechte.',
                                 '— No reading. DMI data and GPU counters may require administrator privileges.'))

    def authorize(self,button):
        if self.admin:
            self.admin.stdin.close()
            self.admin=None
            self.extra={}
            self.reset_access()
            return
        try:
            if not Path(HELPER).is_file():
                raise FileNotFoundError()
            self.admin=subprocess.Popen(['/usr/bin/pkexec','--disable-internal-agent',HELPER],
                stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
        except OSError:
            self.status.set_label(tr('Bitte das Systempaket aphenaris-monitor und pkexec installieren.',
                                     'Please install the aphenaris-monitor system package and pkexec.'))
            return
        button.set_label(tr('Zugriff beenden','End access'))
        self.status.set_label(tr('Warte auf Systemfreigabe …','Waiting for system authorization …'))
        threading.Thread(target=self.read,args=(self.admin,True),daemon=True).start()

    def read(self,proc,elevated):
        try:
            frames=map(json.loads,proc.stdout) if elevated else gpu_frames(proc.stdout)
            for frame in frames:
                GLib.idle_add(self.receive,proc,elevated,frame)
        finally:
            proc.stdout.close()
            GLib.idle_add(self.finished,proc,elevated,proc.wait())

    def receive(self,proc,elevated,frame):
        if elevated:
            if self.admin is proc:
                if 'ipmi' in frame:
                    self.ipmi=frame['ipmi']
                    if self.stack.get_visible_child_name()=='system' and self.system_page.kind in ('fans','power'):
                        self.system_page.refresh()
                    return
                if 'inventory' in frame:
                    self.dmi=frame['inventory']
                    if self.stack.get_visible_child_name()=='system':
                        self.system_page.refresh()
                    if self.details and self.details.kind in ('cpu','ram'):
                        self.details.reload()
                    return
                self.extra=frame
                self.status.set_label(tr('Freigabe aktiv · maximal 30 Minuten. Verfügbarkeit abhängig vom Treiber.',
                                         'Access active · up to 30 minutes. Availability depends on the driver.'))
        else:
            if list(frame)!=list(self.devices):
                old=self.selected
                self.keys=list(frame)
                names=[d['name'].replace('Intel Intel ','Intel ')+'  ·  '+key for key,d in frame.items()]
                self.gpus.set_model(Gtk.StringList.new(names))
                if old in frame:
                    self.gpus.set_selected(self.keys.index(old))
                self.switch(self.gpus)
            self.devices=frame

    def finished(self,proc,elevated,code):
        if elevated and proc is self.admin:
            proc.stdin.close()
            self.admin=None
            self.extra={}
            self.reset_access()
            if code:
                self.status.set_label(tr('Freigabe abgebrochen oder Messdienst nicht verfügbar.',
                                         'Authorization cancelled or metrics service unavailable.'))
        elif not elevated:
            self.devices={}
            self.keys=[]
            self.gpus.set_model(None)
            self.status.set_label(tr('GPU-Messdienst beendet.','GPU collector stopped.'))

    def stop(self,*args):
        self.system_page.clear()
        if self.details:
            self.details.close()
        self.stopped.set()
        if self.admin:
            self.admin.stdin.close()
        if self.collector.poll() is None:
            self.collector.terminate()

    def worker(self):
        while not self.stopped.is_set():
            try:
                GLib.idle_add(self.refresh,*self.host.sample())
            except OSError:
                GLib.idle_add(self.status.set_label,tr('Lesefehler','Read error'))
            self.stopped.wait(1)

    def refresh(self,cpu,mem,net,temps):
        if self.pause.get_active():
            return
        d=self.devices.get(self.selected,{}) | self.extra.get(self.selected,{})
        self.last_net=net
        ram=mem['MemTotal']-mem['MemAvailable']
        values=[('CPU',cpu.get('cpu'),'%'),('RAM / '+number(mem['MemTotal']/2**30,'GiB'),ram/2**30,'GiB'),
                ('GPU',d.get('util_gpu'),'%'),(tr('Wärmster Sensor','Hottest sensor'),max(temps.values(),default=None),'°C')]
        for i,name in enumerate(('Download','Upload')):
            values.append((name,sum(v[i] for v in net.values()) if net is not None else None,'B/s'))
        values.extend([(tr('Grafikspeicher','Graphics memory')+' · '+tr('Schätzung','estimate') if d.get('mem_total')=='n/a' else 'VRAM',d.get('vram'),d.get('vram_unit','MiB')),
            (tr('Takt','Clock'),d.get('sm_clock'),'MHz'),(d.get('power_kind') or tr('Leistung','Power'),d.get('power_w'),'W'),
            (d.get('temp_kind') or tr('Temperatur','Temperature'),d.get('temp'),'°C'),
            ('Video',d.get('video'),'%'),(tr('Speicherlast','Memory load'),d.get('util_mem'),'%')])
        for chart,args in zip(self.charts,values):
            chart.update(*args)
        self.cores.update(tr('Gesamtauslastung','Total load')+'   '+number(cpu.get('cpu'),'%'),
            {k.upper():(number(v,'%'),v) for k,v in cpu.items() if k!='cpu'})
        self.sensors.update(tr('Temperaturen','Temperatures')+'   ·   '+str(len(temps)),
            {k:(number(v,'°C'),v) for k,v in temps.items()})
        total=tr('Alle Schnittstellen','All interfaces')
        traffic={total:(values[4][1],values[5][1]),**(net or {})}
        self.network.update(tr('Netzwerkverkehr','Network traffic')+f'   ·   {self.host.interval} s',
            {k:('↓  Download   '+rate(rx),'↑  Upload   '+rate(tx)) for k,(rx,tx) in traffic.items()})
        self.codecs.set_label('Encoder   '+number(d.get('enc'),'%')+'      ·      Decoder   '+number(d.get('dec'),'%'))

def activate(app):
    if not app.get_active_window():
        css=Gtk.CssProvider()
        css.load_from_data(b"""
        window {background:#0b1120;color:#e3efff;}
        headerbar {background:linear-gradient(110deg,#06394c,#192857,#371762);color:white;}
        window > box {padding:0 16px;}
        .card,.tile {background:#141f34;border:1px solid #253858;border-radius:14px;padding:16px;color:#b5cbe4;}
        .metric {font-size:23pt;font-weight:bold;color:white;}
        .tile {padding:12px 14px;}
        .headline {font-size:14pt;font-weight:bold;color:#ecf5ff;margin:8px 0;}
        .reading,.upload {font-weight:bold;font-size:12pt;font-feature-settings:"tnum";}
        .reading {color:#59e5ff;}
        .upload {color:#bba2ff;}
        progressbar trough, progressbar progress {min-height:6px;border-radius:4px;border:none;}
        progressbar trough {background:#293956;}
        progressbar.load progress {background:linear-gradient(90deg,#397ef0,#36dbeb);}
        progressbar.heat progress {background:linear-gradient(90deg,#8959e1,#f397b7);}
        button {background:#213351;color:white;}
        .datum {color:#f2f6ff;}
        button.hardware {padding:0;border:none;background:transparent;box-shadow:none;}
        button.hardware:hover .card,button.hardware:focus-visible .card {border-color:#45dffa;background:#192b45;}
        button:checked {background:#13617b;}
        """)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(),css,600)
        Monitor(app).present()
    else:
        app.get_active_window().present()

if __name__=='__main__':
    def command(application,cmd):
        application.activate()
        win=next(w for w in application.get_windows() if isinstance(w,Monitor))
        for child in application.get_windows():
            if isinstance(child,Details):
                child.close()
        page='system' if '--system' in cmd.get_arguments() else 'overview'
        win.stack.set_visible_child_name(page)
        win.present()
        return 0
    app=Gtk.Application(application_id='local.aphenaris.Monitor',flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    app.connect('command-line',command)
    app.connect('activate',activate)
    app.run(sys.argv)
