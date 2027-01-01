# SPDX-License-Identifier: GPL-2.0-or-later
"""Read-only Atlas inventory. Run on demand off the GTK thread."""
from pathlib import Path
import json
import os
import platform
import re
import subprocess
from gi.repository import GLib, Gio
import hardware_inventory as hw
import device_inventory as dev
from readings import read

def run(args, **opts):
    opts.update(timeout=4, errors='replace', env={'LC_ALL':'C','PATH':'/usr/sbin:/usr/bin:/sbin:/bin'})
    return subprocess.run(args, **opts)

def pci_cards(sysfs=dev.SYSFS):
    names=dev.parse_lspci(dev._run(run,['/usr/bin/lspci','-vmm','-D']))
    return dev.read_pci_devices(sysfs,names)

def pci_rows(card,tr):
    return [('PCI',card.address),('ID',f'{card.vendor_id:04x}:{card.device_id:04x}'),
            (tr('Modell','Model'),card.model),(tr('Treiber','Driver'),card.driver),
            ('PCIe',dev.link_text(card.current_speed,card.current_width)),
            ('PCIe · Max.',dev.link_text(card.max_speed,card.max_width)),
            ('PCIe · Port',dev.link_text(card.port_max_speed,card.port_max_width))]

def environment(add,field,tr,kind,inv,ipmi,sysfs):
    fan=kind=='fans'
    if not fan:
        for i,p in enumerate(inv.power_supplies,1):
            if p.placeholder:
                continue
            add(f'PSU {i} · '+(p.name or p.location or 'DMI'),
                field('Position','Location',p.location),field('Hersteller','Manufacturer',p.manufacturer),
                field('Modell','Model',p.model),('Revision',p.revision),('Status',p.status),
                field('Typ','Type',p.kind),field('Nennleistung','Rated power',p.max_power),
                field('Seriennummer','Serial number',p.serial),
                ('Hot-Plug',p.hot_replaceable),field('Angeschlossen','Plugged in',
                not p.unplugged if p.unplugged is not None else p.plugged))
        for node in sorted((sysfs/'class/power_supply').glob('*')):
            rows=[]
            for key in ('type','manufacturer','model_name','serial_number','status','health','present','online',
                        'capacity','voltage_now','current_now','power_now','energy_now','energy_full','cycle_count'):
                raw=read(node/key)
                if not raw: continue
                unit={'voltage':'V','current':'A','power':'W','energy':'Wh'}.get(key.split('_')[0])
                if unit and raw.lstrip('-').isdigit(): raw=f'{int(raw)/1e6:g} {unit}'
                if key=='capacity': raw+='%'
                rows.append((key.replace('_',' '),raw))
            if rows:add(node.name,*rows)
    for chip in sorted((sysfs/'class/hwmon').glob('hwmon*')):
        for node in sorted(chip.glob('*_input'))+sorted(chip.glob('power*_average')):
            m=re.fullmatch(r'(fan|power|in|curr)(\d+)_(input|average)',node.name)
            if not m or (m[1]=='fan')!=fan: continue
            key=m[1]+m[2]
            scale,unit={'fan':(1,'RPM'),'power':(1e6,'W'),'curr':(1e3,'A'),'in':(1e3,'V')}[m[1]]
            rows=[]
            for attr in [m[3],'min','max','target','crit','cap','alarm','fault']:
                path=chip/(key+'_'+attr)
                try: value=path.read_text().strip()
                except PermissionError:
                    rows.append((attr,tr('Keine Leseberechtigung','Permission denied')))
                    continue
                except OSError: continue
                if not value.lstrip('-').isdigit():continue
                if attr not in ('alarm','fault'):value=f'{int(value)/scale:g} {unit}'
                rows.append((attr,value))
            if fan:
                pwm=read(chip/('pwm'+m[2]))
                if pwm.isdigit(): rows.append(('PWM',f'{int(pwm)*100/255:.1f} %'))
            if rows:add(' · '.join([read(chip/'name') or chip.name,chip.name,read(chip/(key+'_label')) or key]),*rows)
    if ipmi:
        if ipmi in ('failed','missing'):
            add('IPMI',('Status',tr('ipmitool fehlt','ipmitool missing') if ipmi=='missing' else
                         tr('Lokaler IPMI-Abruf fehlgeschlagen','Local IPMI query failed')))
        else:
            for line in ipmi.splitlines():
                parts=[s.strip() for s in line.split('|')]
                if len(parts)<5:continue
                isfan=bool(re.search(r'fan|rpm|blower',line,re.I))
                if fan!=isfan or (not fan and not re.search(r'power|supply|psu|redund|volts|watts|amps|pwr',line,re.I)):continue
                add('IPMI · '+parts[0],('Status',parts[2]),('ID',parts[1]),('Entity',parts[3]),
                    field('Messwert','Reading',' · '.join(parts[4:])))

def inventory(kind,add,field,tr,dmi,ipmi,sysfs=dev.SYSFS):
    inv=hw.parse_dmidecode(dmi or '')
    if kind=='system':
        board=hw.read_board_info(sysfs/'class/dmi/id')
        mins=int(float(read(Path('/proc/uptime')).split()[0])//60)
        add('System',('OS',GLib.get_os_info('PRETTY_NAME')),('Kernel',platform.release()),
            field('Architektur','Architecture',platform.machine()),field('Laufzeit','Uptime',f'{mins//60} h {mins%60} min'),
            field('Seriennummer','Serial number',inv.system_serial))
        for prefix,title in [('product',board.get('sys_vendor') or 'System'),('board',tr('Hauptplatine','Mainboard')),('bios','BIOS')]:
            rows=[(k.replace('_',' '),v) for k,v in board.values.items() if k.startswith(prefix+'_') and not k.endswith('serial')]
            if rows:add(title,*rows)
    elif kind in ('fans','power'):
        environment(add,field,tr,kind,inv,ipmi,sysfs)
        if kind=='fans':
            for index,block in enumerate(re.split(r'\n\s*\n',dmi or ''),1):
                if 'Cooling Device' not in block.splitlines(): continue
                props=dict(re.findall(r'^\t([^:\n]+):[ \t]*(.*)$',block,re.M))
                if props:add('DMI · '+props.get('Description',str(index)),*props.items())
    elif kind=='fc':
        hosts=dev.read_fc_hosts(sysfs)
        cards={c.address:c for c in pci_cards(sysfs) if c.class_code==0x0c04}
        for h in hosts:
            card=cards.get(h.pci)
            rows=pci_rows(card,tr) if card else [('PCI',h.pci)]
            add('FC · '+h.host,*rows,('HBA',h.model),field('Beschreibung','Description',h.model_description),
                ('WWPN',h.port_name),('WWNN',h.node_name),('Fabric WWN',h.fabric_name),
                ('Port ID',read(sysfs/'class/fc_host'/h.host/'port_id')),('Status',h.port_state),
                field('Porttyp','Port type',h.port_type),field('Geschwindigkeit','Speed',h.speed),
                field('Unterstützt','Supported',h.supported_speeds),('Remote ports',h.remote_ports),
                ('Firmware',h.firmware),('Driver',h.driver),('Version',h.driver_version),
                field('Seriennummer','Serial number',h.serial),('Symbolic name',h.symbolic_name))
            if h.statistics:add(h.host+' · '+tr('Statistik','Statistics'),*sorted(h.statistics.items()))
        for addr,card in cards.items():
            if not any(h.pci==addr for h in hosts):
                add('FC · '+addr,*pci_rows(card,tr),('Status',tr('Kein FC-Port gemeldet','No FC port reported')))
    elif kind=='pci':
        for card in pci_cards(sysfs):
            add(card.model or card.address,*pci_rows(card,tr))
    elif kind=='drives':
        drives(add,field,tr,sysfs)
    elif kind=='firmware':
        firmware(add,field,tr,sysfs,dmi)
    elif kind=='usb':
        for d in dev.read_usb(sysfs):
            add('USB · '+d.port,field('Modell','Model',d.model),('ID',f'{d.vendor_id:04x}:{d.product_id:04x}'),
                ('USB',d.usb_version),('Link',f'{d.speed_mbps} Mbit/s' if d.speed_mbps else None),
                field('Seriennummer','Serial number',d.serial),field('Treiber','Driver',', '.join(d.drivers)),('PCI',d.pci))
        for d in dev.read_thunderbolt(sysfs):
            add('Thunderbolt · '+d.route,field('Modell','Model',d.model),('Generation',d.generation_text),
                ('NVM',d.nvm_version),('RX',d.rx_speed),('TX',d.tx_speed),('IOMMU',d.iommu),
                field('Autorisiert','Authorized',d.authorized),('Security',d.security))

def drive_info():
    ns='org.freedesktop.UDisks2'
    bus=Gio.bus_get_sync(Gio.BusType.SYSTEM,None)
    objects=bus.call_sync(ns,'/org/freedesktop/UDisks2','org.freedesktop.DBus.ObjectManager',
                          'GetManagedObjects',None,None,0,5000,None).unpack()[0]
    return {b['DeviceNumber']:objects[b['Drive']] for obj in objects.values()
            if (b:=obj.get(ns+'.Block')) and 'DeviceNumber' in b and b.get('Drive') in objects}

def smart(obj,tr):
    ns='org.freedesktop.UDisks2'
    ata=obj.get(ns+'.Drive.Ata',{})
    nvme=obj.get(ns+'.NVMe.Controller',{})
    smart=nvme or ata
    if not smart.get('SmartUpdated'):
        yield 'SMART',tr('Keine Messdaten verfügbar','No readings available')
        return
    warning=nvme.get('SmartCriticalWarning') if nvme else ata.get('SmartFailing')
    if warning is not None:
        yield 'SMART',tr('Warnung','Warning') if warning else tr('Keine kritische Warnung','No critical warning')
    hours=nvme.get('SmartPowerOnHours') if nvme else ata.get('SmartPowerOnSeconds')
    if hours is not None:
        yield tr('Betriebsstunden','Power-on hours'),str(hours if nvme else hours//3600)+' h'
    temp=smart.get('SmartTemperature',0)
    if temp:
        yield tr('Temperatur','Temperature'),f'{temp-273.15:.1f} °C'
    yield tr('Messzeit','Measured at'),GLib.DateTime.new_from_unix_local(smart['SmartUpdated']).format('%x %X')

def storage(sysfs,cards):
    controllers=dev.read_controllers(sysfs,cards)
    nvme={c.pci:c for c in controllers if c.kind=='NVMe'}
    pairs=[]
    for disk in dev.read_disks(run):
        node=sysfs/'block'/disk.name
        ctrl=None
        if re.fullmatch(r'nvme\d+n\d+',disk.name):
            # Match the closest PCI function, never labels, serials or firmware.
            try:
                addr=next((x.name for x in node.resolve(strict=True).parents
                           if re.fullmatch(r'[\da-f]{4}:[\da-f]{2}:[\da-f]{2}\.[0-7]',x.name)),None)
                ctrl=nvme.get(addr)
            except (OSError,RuntimeError):
                pass
        pairs.append((disk,ctrl))
    used={c.pci for _,c in pairs if c}
    return [c for c in controllers if c.pci not in used],pairs

def drives(add,field,tr,sysfs):
    cards=pci_cards(sysfs)
    standalone,pairs=storage(sysfs,cards)
    for c in standalone:
        add((c.kind or 'PCI')+' · Controller',('PCI',c.pci),field('Modell','Model',c.model),
            ('Firmware',c.firmware),field('Treiber','Driver',c.driver))
    try:
        info=drive_info()
    except GLib.Error:
        info={}
    for d,c in pairs:
        node=sysfs/'block'/d.name
        try:
            number=os.makedev(*map(int,read(node/'dev').split(':')))
            obj=info.get(number,{})
        except (ValueError,TypeError,OverflowError):
            obj={}
        revision=obj.get('org.freedesktop.UDisks2.Drive',{}).get('Revision')
        fw=(c.firmware if c else '') or d.firmware or revision
        rows=[field('Modell','Model',d.model),field('Größe','Size',GLib.format_size(d.size) if d.size else None),
              ('Firmware',fw),field('Seriennummer','Serial number',d.serial),('Bus',d.transport),
              field('Typ','Type',d.media),field('Sektoren logisch / physisch','Logical / physical sectors',dev.sector_text(d))]
        if c:
            rows.extend([('Controller',c.model),('PCI',c.pci),field('Treiber','Driver',c.driver),('Namespace ID',read(node/'nsid'))])
            card=next((x for x in cards if x.address==c.pci),None)
            if card:rows.extend(pci_rows(card,tr)[4:])
        rows.extend(smart(obj,tr))
        add(d.name+' · '+(d.model or d.media or 'Disk'),*rows)

def firmware(add,field,tr,sysfs,dmi):
    cards=pci_cards(sysfs)
    standalone,pairs=storage(sysfs,cards)
    seen=set()
    def entry(title,version,source,*extra):
        if not version or str(version).strip().lower() in ('unknown','n/a','not specified','not provided','none'):return
        seen.add((title.casefold(),str(version).casefold()))
        add(title,('Version',version),*extra,field('Quelle','Source',source))
    board=hw.read_board_info(sysfs/'class/dmi/id')
    entry('BIOS / UEFI',board.get('bios_version'),'DMI',field('Hersteller','Manufacturer',board.get('bios_vendor')),
          field('Datum','Date',board.get('bios_date')),('BIOS Release',board.get('bios_release')))
    for block in re.split(r'\n\s*\n',dmi or ''):
        props=dict(re.findall(r'^\t([^:\n]+):[ \t]*(.*)$',block,re.M))
        if 'Memory Device' in block.splitlines():
            entry('RAM · '+props.get('Locator','DIMM'),props.get('Firmware Version'),'DMI 17')
        elif 'Firmware Inventory Information' in block.splitlines():
            entry(props.get('Firmware Component Name') or 'Firmware',props.get('Firmware Version'),'DMI 45',
                  field('Hersteller','Manufacturer',props.get('Manufacturer')),
                  field('Datum','Date',props.get('Release Date')),
                  field('Mindestversion','Minimum version',props.get('Lowest Supported Firmware Version')))
    cpus=hw.read_cpu_packages()
    for cpu in cpus:
        entry('CPU · Microcode · '+str(cpu.socket),cpu.microcode,'/proc/cpuinfo',field('Modell','Model',cpu.model_name))
    for c in standalone:
        entry((c.kind or 'Controller')+' · '+c.pci,c.firmware,'sysfs',('Controller',c.model))
    for disk,c in pairs:
        version=(c.firmware if c else '') or disk.firmware
        entry(disk.name+' · '+disk.model,version,'sysfs' if c and c.firmware else 'lsblk',('PCI',c.pci if c else None))
        if version:seen.add((disk.model.casefold(),version.casefold()))
    for n in dev.read_network(sysfs,{c.address:c for c in cards},run):
        entry(n.name+' · '+n.model,n.firmware,'ethtool',('PCI',n.pci))
    for h in dev.read_fc_hosts(sysfs):
        entry('FC · '+h.host+' · '+h.model,h.firmware,'sysfs',('PCI',h.pci))
    for gpu in dev.read_graphics(sysfs,cards,run):
        entry('VBIOS · '+gpu.model,gpu.vbios,'GPU',('PCI',gpu.pci))
    for t in dev.read_thunderbolt(sysfs):
        entry('Thunderbolt · '+t.route+' · '+t.model,t.nvm_version,'sysfs')
    for p in (sysfs/'class').glob('drm/card[0-9]*/device/vbios_version'):
        if '-' not in p.parents[1].name:
            entry('VBIOS · '+p.parents[1].name,read(p),'sysfs')
    for p in (sysfs/'class').glob('tpm/tpm*/device/firmware_version'):
        entry('TPM · '+p.parents[1].name,read(p),'sysfs')
    try:
        data=json.loads(run(['/usr/bin/fwupdmgr','get-devices','--json'],capture_output=True,text=True,check=True).stdout)
        reported=seen.copy()
        for obj in data.get('Devices',[]):
            if not isinstance(obj,dict):continue
            name=obj.get('Name') or obj.get('Plugin') or 'Device'
            plugin=obj.get('Plugin','')
            version=obj.get('Version')
            if not version or plugin in ('uefi_db','uefi_dbx','uefi_kek','uefi_pk'):continue
            if (name.casefold(),str(version).casefold()) in reported and not obj.get('VersionBootloader'):continue
            if plugin=='cpu' and any(cpu.microcode and str(version).lower().lstrip('0x')==cpu.microcode.lower().lstrip('0x')
                                     for cpu in cpus):continue
            entry(name,version,'fwupd · '+plugin,field('Hersteller','Manufacturer',obj.get('Vendor')),
                  ('Bootloader',obj.get('VersionBootloader')),field('Mindestversion','Minimum version',obj.get('VersionLowest')))
    except (OSError,subprocess.SubprocessError,ValueError):
        add('fwupd',('Status',tr('Zusätzliche Firmwaredaten nicht verfügbar.','Additional firmware data unavailable.')))
