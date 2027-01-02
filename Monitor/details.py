# SPDX-License-Identifier: GPL-2.0-or-later
# © 2026 N. Jander
from pathlib import Path
import threading, json, subprocess
from ipaddress import ip_interface
from gi.repository import Gtk, GLib, Gio
from inventory import inventory, pci_cards, pci_rows, dev as devices, run
import hardware_inventory as hw
from readings import read, sensors, speed

def query(*args):
    try:
        return subprocess.run(args,capture_output=True,timeout=3,text=True,errors='replace',
                              check=True,env={'LC_ALL':'C'}).stdout
    except (OSError,subprocess.SubprocessError):
        return ''

def addresses():
    try:
        interfaces=json.loads(query('/usr/bin/ip','-j','address','show'))
    except ValueError:
        return {}
    return {i['ifname']:[a for a in i.get('addr_info',[]) if 'local' in a] for i in interfaces}

def address_rows(records,tr):
    if records is None:
        return [('IP',tr('Nicht verfügbar','Unavailable'))]
    rows=[]
    for version in (4,6):
        label=f'IPv{version}'
        family='inet' if version==4 else 'inet6'
        entries=[a for a in records if a.get('family')==family]
        if not entries:
            rows.append((label,tr('Nicht zugewiesen','Not assigned')))
        for index,a in enumerate(entries,1):
            suffix=f' {index}' if len(entries)>1 else ''
            rows.append((label+tr('-Adresse',' address')+suffix,a['local']))
            mask=tr('Subnetzmaske','Subnet mask') if version==4 else tr('IPv6-Präfixlänge','IPv6 prefix length')
            try:
                net=ip_interface(f"{a['local']}/{a['prefixlen']}").network
                value=f'{net.netmask} (/{net.prefixlen})' if version==4 else f'/{net.prefixlen}'
            except (KeyError,ValueError):
                value='—'
            rows.append((mask+suffix,value))
    return rows

def network_groups(add,field,tr,network):
    ips=addresses()
    cards={c.address:c for c in pci_cards()}
    adapters={n.name:n for n in devices.read_network(Path('/sys'),cards,run)}
    for addr,card in cards.items():
        if card.class_code>>8==2 and all(n.pci!=addr for n in adapters.values()):
            add('PCI · '+addr,*pci_rows(card,tr),('Status',tr('Keine Schnittstelle gemeldet','No interface reported')))
    nodes=sorted(Path('/sys/class/net').iterdir(),key=lambda n:(not (n/'device').exists(),n.name))
    for node in nodes:
        if node.name=='lo':
            continue
        rx,tx=(network or {}).get(node.name,(None,None))
        driver=node/'device/driver'
        link=read(node/'speed')
        dec=tr(',','.')
        data=query('/usr/bin/udevadm','info','--query=property','--path='+str(node))
        props=dict(line.split('=',1) for line in data.splitlines() if '=' in line)
        dev=node/'device'
        physical=dev.exists()
        wifi=(node/'wireless').exists() or (node/'phy80211').exists()
        bus=(dev/'subsystem').resolve().name.upper() if (dev/'subsystem').exists() else ''
        model=props.get('ID_MODEL_FROM_DATABASE') or props.get('ID_MODEL')
        vendor=props.get('ID_VENDOR_FROM_DATABASE') or props.get('ID_VENDOR')
        hwid=' / '.join(props[k] for k in ('ID_VENDOR_ID','ID_MODEL_ID') if k in props)
        kind=tr('WLAN','Wi-Fi') if wifi else ('Ethernet' if read(node/'type')=='1' else bus)
        if not physical:
            kind=tr('Virtuell','Virtual')
        state=read(node/'operstate')
        state={'up':tr('Verbunden','Connected'),'down':tr('Inaktiv','Down'),
               'unknown':tr('Unbekannt','Unknown')}.get(state,state)
        def stats(key):
            return ' / '.join(read(node/'statistics'/(prefix+key),'—') for prefix in ('rx_','tx_'))
        adapter=adapters.get(node.name)
        card=cards.get(adapter.pci) if adapter else None
        extra=pci_rows(card,tr)[4:] if card else []
        if adapter:
            model=model or adapter.model
            extra.append(('Firmware',adapter.firmware))
        if driver.exists():
            extra.append((tr('Treiberversion','Driver version'),read(driver/'module/version')))
        add(node.name+'  ·  '+kind,*extra,field('Modell','Model',model),field('Hersteller','Manufacturer',vendor),
            (bus,dev.resolve().name if bus else None),('Hardware-ID',hwid),
            field('Treiber','Driver',driver.resolve().name if driver.exists() else props.get('ID_NET_DRIVER')),
            ('Status',state),field('Verbindung','Link',link+' Mbit/s' if link.isdigit() else None),
            ('Duplex',read(node/'duplex')),('MAC',read(node/'address')),
            *address_rows(ips.get(node.name),tr),
            ('MTU',read(node/'mtu')),('↓ Download',speed(rx,dec)),('↑ Upload',speed(tx,dec)),
            ('Bytes ↓ / ↑',stats('bytes')),field('Pakete ↓ / ↑','Packets ↓ / ↑',stats('packets')),
            field('Fehler ↓ / ↑','Errors ↓ / ↑',stats('errors')),field('Verworfen ↓ / ↑','Dropped ↓ / ↑',stats('dropped')))

def missing(reason,tr):
    if reason=='permission':
        return tr('Keine Berechtigung','Permission denied')
    if reason=='unsupported':
        return tr('Nicht unterstützt','Unsupported')
    return tr('Kein Messwert','No reading')


def reading(device,key,tr):
    if device.get(key) is None:
        return missing(device.get('reasons',{}).get(key),tr)
    unit=device.get(key+'_unit','')
    if key=='temp' or unit=='C':
        unit='°C'
    return f'{device[key]:.1f} {unit}'


def collect(kind,tr,dmi,device,pci,network,ipmi=None):
    groups=[]
    def add(title,*rows):
        def display(v):
            if isinstance(v,bool):
                return tr('Ja','Yes') if v else tr('Nein','No')
            return str(v)
        groups.append((title,[(key,display(v)) for key,v in rows if v is not None and v!='']))
    def field(de,en,v):
        return tr(de,en),v
    def mib(v):
        return f'{v/1024:.2f} GiB'
    if kind in ('cpu','ram'):
        inv=hw.parse_dmidecode(dmi or '')
        if not (inv.devices if kind=='ram' else inv.processors):
            note=tr('Weitere Messwerte freischalten und neu einlesen.','Unlock more metrics and refresh.') if dmi is None else tr('Keine DMI-Daten verfügbar.','No DMI records available.')
            add('DMI',('CPU · RAM',note))
    if kind=='cpu':
        packages=hw.read_cpu_packages()
        clocks=hw.read_cpu_clocks(packages)
        processors=hw.dmi_processor_map(packages,inv)
        for cpu in packages:
            local=[c for c in clocks if c.cpu in cpu.cpus]
            low=min((c.min_mhz for c in local if c.min_mhz),default=None)
            high=max((c.max_mhz for c in local if c.max_mhz),default=None)
            rows=[field('Modell','Model',cpu.model_name),field('Hersteller','Vendor',cpu.vendor),
                  field('Familie / Modell / Stepping','Family / model / stepping',f'{cpu.family} / {cpu.model} / {cpu.stepping}'),
                  ('Microcode',cpu.microcode),field('Kerne','Cores',cpu.core_text),('Threads',cpu.threads),
                  field('Takt min / max','Clock min / max',f'{low:g} – {high:g} MHz' if low and high else None),
                  field('Befehlssätze','Instruction sets',', '.join(cpu.notable_flags))]
            p=processors.get(cpu.socket)
            if p:
                rows.extend([field('Steckplatz','Slot',p.designation),field('Seriennummer','Serial number',p.serial),field('Sockeltyp','Socket type',p.upgrade),
                    field('Basistakt (DMI)','Base clock (DMI)',p.current_speed),field('Max. Takt (DMI)','Max clock (DMI)',p.max_speed),
                    field('Externer Takt','External clock',p.external_clock),field('Spannung','Voltage',p.voltage),
                    field('Aktive Kerne','Enabled cores',p.core_enabled),('Status',p.status)])
            add(tr('Prozessor · Sockel ','Processor · Socket ')+str(cpu.socket),*rows)
        caches=hw.read_caches()
        if caches:
            add('Cache',*((c.name+' · '+c.kind,f'{c.one_size}   /   {c.all_size} '+tr('gesamt','total')) for c in caches))
        for cpu in packages:
            add(tr('Sockel ','Socket ')+str(cpu.socket),('CPU flags',' '.join(cpu.flags)),field('CPU-Bugs laut Kernel','Kernel CPU bugs',' '.join(cpu.bugs)))
    elif kind=='ram':
        mem={x[0][:-1]:int(x[1]) for x in map(str.split,Path('/proc/meminfo').read_text().splitlines())}
        add(tr('Arbeitsspeicher','Memory'),field('Nutzbar','Usable',mib(mem['MemTotal'])),
            field('Belegt','Used',mib(mem['MemTotal']-mem['MemAvailable'])),field('Verfügbar','Available',mib(mem['MemAvailable'])),
            ('Cache',mib(mem['Cached'])),('Swap',mib(mem['SwapTotal']-mem['SwapFree'])+' / '+mib(mem['SwapTotal'])))
        if inv.slot_count:
            add('DMI',field('Steckplätze belegt','Occupied slots',f'{len(inv.installed)} / {inv.slot_count}'),
                field('Installiert','Installed',mib(inv.total_mib) if inv.total_mib else None),
                field('Max. Kapazität','Maximum capacity',', '.join(inv.max_capacity)),('ECC',', '.join(inv.error_correction)))
        for i,m in enumerate(inv.devices,1):
            add(m.locator or f'DIMM {i}',field('Bank','Bank',m.bank),field('Größe','Size',m.size),
                field('Typ','Type',m.kind),field('Typdetails','Type details',m.type_detail),
                field('Gesamtbreite','Total width',m.total_width),('ECC',m.ecc),
                field('Seriennummer','Serial number',m.serial),field('Bauform','Form factor',m.form_factor),
                field('Hersteller','Manufacturer',m.manufacturer),field('Teilenummer','Part number',m.part_number),
                field('Geschwindigkeit','Speed',m.speed),field('Konfiguriert','Configured',m.configured_speed),
                field('Spannung','Voltage',m.voltage),('Rank',m.rank),field('Datenbreite','Data width',m.data_width))
    elif kind=='gpu' and pci and device:
        path=Path('/sys/bus/pci/devices')/pci
        add(device['name'].replace('Intel Intel ','Intel '),('PCI',pci),field('Treiber','Driver',(path/'driver').resolve().name if (path/'driver').exists() else device.get('driver_model')),
            ('Vendor / Device ID',read(path/'vendor')+' / '+read(path/'device')),
            field('Datenquelle','Source',device['source']),('PCIe',read(path/'current_link_speed')),
            field('Max. Takt','Maximum clock',device.get('sm_clock_max','—')+' MHz' if device.get('sm_clock_max') not in (None,'n/a') else None))
        metrics=[]
        for k,title in [('util_gpu','GPU'),('vram',tr('Grafikspeicher','Graphics memory')),('sm_clock',tr('Takt','Clock')),
                        ('temp',device.get('temp_kind') or tr('Temperatur','Temperature')),('power_w',tr('Leistung','Power')),
                        ('video','Video'),('enc','Encoder'),('dec','Decoder'),('util_mem',tr('Speicherlast','Memory load')),
                        ('mem_used',tr('Speicher belegt','Memory used')),('mem_total',tr('Speicher gesamt','Total memory')),
                        ('mem_clock',tr('Speichertakt','Memory clock')),('fan',tr('Lüfter','Fan')),
                        ('power_limit_w',tr('Leistungsgrenze','Power limit')),('pcie_rx_kbs','PCIe RX'),('pcie_tx_kbs','PCIe TX')]:
            metrics.append((title,reading(device,k,tr)))
        if device.get('source')=='Intel sysfs':
            metrics.append((tr('Hinweis','Note'),tr('Speicherschätzung aus sichtbaren DRM-Clients. Video fasst die Engines zusammen.',
                'Memory estimate from visible DRM clients. Video combines the engines.')))
        add(tr('Messwerte','Readings'),*metrics)
    elif kind=='network':
        network_groups(add,field,tr,network)
    elif kind=='sensors':
        chips={}
        errors={}
        for name,value in sorted(sensors(errors).items(),key=lambda x:-x[1]):
            chip,_,label=name.partition(' · ')
            chips.setdefault(chip,[]).append((label,f'{value:.1f} °C'))
        for name,reason in errors.items():
            chip,_,label=name.partition(' · ')
            chips.setdefault(chip,[]).append((label,missing(reason,tr)))
        for chip,rows in chips.items():
            add(chip,*rows)
    elif kind=='journal':
        result=subprocess.run(['/usr/bin/journalctl','-k','-b','-p','warning','-n','100','--no-pager','-o','short-monotonic'],
                              capture_output=True,text=True,errors='replace',env={'LC_ALL':'C'},timeout=8)
        text=result.stdout.strip()
        if result.returncode or 'not seeing' in result.stderr or 'permission' in result.stderr.lower():
            add('Journal',('Status',tr('Kein vollständiger Lesezugriff. Im Kernelstartprotokoll freischalten.',
                                       'Full access unavailable. Request access in the kernel log.')))
        elif not text or text=='-- No entries --':
            if query('/usr/bin/journalctl','-k','-b','--quiet','-n','1','--no-pager').strip():
                add('Journal',('Status',tr('Keine Warnungen oder Fehler für diesen Start.','No warnings or errors for this boot.')))
            else:
                add('Journal',('Status',tr('Keine lesbaren Kernelmeldungen.','No readable kernel messages.')))
        if text and text!='-- No entries --':
            add('Kernel',*((line.partition(']')[0]+']',line.partition(']')[2] or line) for line in text.splitlines()))
    else:
        inventory(kind,add,field,tr,dmi,ipmi)
        if kind in ('power','fans') and not groups:
            add('Status',(tr('Erkennung','Detection'),
                tr('Keine Lüfterwerte gemeldet.','No fan readings reported.') if kind=='fans' else
                tr('Keine Stromversorgungsdaten gemeldet.','No power supply data reported.')))
        if kind in ('system','power','fans','firmware') and dmi is None:
            add('DMI / IPMI',('Status',tr('Für weitere Daten bitte Messwerte freischalten.',
                                          'Unlock metrics for additional details.')))
        elif not groups:
            add('Status',(tr('Erkennung','Detection'),tr('Keine Gerätedaten gemeldet.','No device data reported.')))
    if len(groups)>1 and groups[0][0]=='DMI':
        groups.append(groups.pop(0))
    return groups

class Details(Gtk.Window):
    def __init__(self,parent,kind,title,tr):
        super().__init__(transient_for=parent,destroy_with_parent=True,title=title,default_width=720,default_height=580)
        self.request=0
        self.parent_window=parent
        self.kind=kind
        self.tr=tr
        self.pci=parent.selected
        bar=Gtk.HeaderBar()
        self.set_titlebar(bar)
        refresh=Gtk.Button(icon_name='view-refresh-symbolic',tooltip_text=tr('Neu einlesen','Refresh'))
        refresh.connect('clicked',lambda *_:self.reload())
        bar.pack_start(refresh)
        if kind in ('cpu','ram','gpu'):
            unlock=Gtk.Button()
            parent.unlock.bind_property('label',unlock,'label',2)
            unlock.connect('clicked',lambda *_:parent.authorize(parent.unlock))
            bar.pack_end(unlock)
        self.scroll=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER)
        self.set_child(self.scroll)
        self.connect('close-request',self.closed)
        self.reload()

    def closed(self,*args):
        self.request+=1
        self.parent_window.details=None

    def reload(self):
        self.request+=1
        token=self.request
        p=self.parent_window
        args=(self.kind,self.tr,p.dmi,p.devices.get(self.pci,{})|p.extra.get(self.pci,{}),self.pci,p.last_net,getattr(p,"ipmi",None))
        self.scroll.set_child(Gtk.Label(label=self.tr('Lese Hardwaredaten …','Reading hardware …')))
        def work():
            try:
                groups=collect(*args)
            except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
                groups=[('Status',[(self.tr('Lesefehler','Read error'),str(exc))])]
            GLib.idle_add(self.render,token,groups)
        threading.Thread(target=work,daemon=True).start()

    def render(self,token,groups):
        if token!=self.request:
            return
        body=Gtk.Box(orientation=Gtk.Orientation.VERTICAL,spacing=12,margin_top=14,margin_bottom=14,margin_start=14,margin_end=14)
        if not groups:
            body.append(Gtk.Label(label=self.tr('Keine Daten verfügbar','No data available')))
        for title,rows in groups:
            grid=Gtk.Grid(column_spacing=16,row_spacing=9,css_classes=['tile'])
            grid.attach(Gtk.Label(label=title,xalign=0,css_classes=['reading'],wrap=True),0,0,2,1)
            for i,(label,value) in enumerate(rows,1):
                grid.attach(Gtk.Label(label=label,xalign=0,yalign=0,width_chars=19,max_width_chars=24,wrap=True,wrap_mode=2),0,i,1,1)
                grid.attach(Gtk.Label(label=value,xalign=0,selectable=True,wrap=True,wrap_mode=2,hexpand=True,css_classes=['datum']),1,i,1,1)
            body.append(grid)
        self.scroll.set_child(body)
        self.scroll.get_vadjustment().set_value(0)


class SystemPage(Gtk.Box):
    reload=Details.reload
    render=Details.render

    def __init__(self,parent,tr):
        super().__init__(orientation=Gtk.Orientation.VERTICAL,spacing=8,vexpand=True)
        self.parent_window=parent
        self.tr=tr
        self.request=0
        self.kind='system'
        self.pci=None
        choices=[('system',tr('System und BIOS','System and BIOS')),('firmware','Firmware'),('cpu','CPU'),
                 ('ram',tr('RAM-Module','RAM modules')),('gpu',tr('Grafikkarte','Graphics card')),
                 ('network',tr('Netzwerkkarten','Network adapters')),('fc','Fibre Channel'),
                 ('power',tr('Netzteile und Stromversorgung','Power supplies')),
                 ('fans',tr('Lüfter','Fans')),('sensors',tr('Temperaturen','Temperatures')),
                 ('drives',tr('Laufwerke und Controller','Drives and controllers')),
                 ('pci','PCI Express'),('usb','USB / Thunderbolt'),('journal',tr('Kernelstartprotokoll','Kernel boot log'))]
        bar=Gtk.Box(spacing=8)
        self.append(bar)
        self.select=Gtk.DropDown.new_from_strings([title for key,title in choices])
        self.select.set_hexpand(True)
        bar.append(self.select)
        log=Gtk.Button(label=tr('Protokoll öffnen','Open log'),visible=False)
        bar.append(log)
        try:
            log_app=Gio.DesktopAppInfo.new('local.aphenaris.KernelLog.desktop')
        except TypeError:
            log_app=None
        def launch(*args):
            if log_app: log_app.launch([],None)
        log.connect('clicked',launch)
        refresh=Gtk.Button(icon_name='view-refresh-symbolic',tooltip_text=tr('Neu einlesen','Refresh'))
        refresh.connect('clicked',lambda *_:self.refresh())
        bar.append(refresh)
        self.scroll=Gtk.ScrolledWindow(hscrollbar_policy=Gtk.PolicyType.NEVER,vexpand=True)
        self.append(self.scroll)
        def change(*args):
            self.kind=choices[self.select.get_selected()][0]
            log.set_visible(self.kind=='journal' and log_app is not None)
            self.refresh()
        self.select.connect('notify::selected',change)

    def refresh(self):
        self.pci=self.parent_window.selected
        self.reload()

    def clear(self):
        self.request+=1
        self.scroll.set_child(None)
