# SPDX-License-Identifier: GPL-2.0-or-later
# © 2026 N. Jander
from pathlib import Path
import math
import time


def cpu_ticks(data):
    result = {}
    for line in data.splitlines():
        if line.startswith('cpu'):
            name, *fields = line.split()
            v = list(map(int, fields[:8]))
            result[name] = sum(v), v[3]+v[4]
    return result


def percent(prev, now):
    if prev is None or now[0] <= prev[0] or now[1] < prev[1]:
        return None
    return max(0., 100*(1-(now[1]-prev[1])/(now[0]-prev[0])))


def network(data):
    result = {}
    for line in data.splitlines()[2:]:
        name, fields = line.strip().rsplit(':',1)
        if name != 'lo':
            f = fields.split()
            result[name] = int(f[0]), int(f[8])
    return result


def read(path, fallback=''):
    try:
        return path.read_text().strip()
    except (OSError, UnicodeError):
        return fallback


def sensors():
    out = {}
    for dev in sorted(Path('/sys/class/hwmon').glob('hwmon*')):
        chip = read(dev/'name',dev.name)
        for node in sorted(dev.glob('temp*_input')):
            name = read(node.with_name(node.name.replace('_input','_label')), node.stem.split('_')[0])
            try:
                value = int(node.read_text())/1000
                if -50 < value < 180:
                    out[f'{chip} · {name} ({dev.name})'] = value
            except (OSError, ValueError):
                continue
    return out


class Host:
    def __init__(self):
        self.cpu={}
        self.traffic=Traffic()
        self.interval=2

    def sample(self):
        ticks = cpu_ticks(Path('/proc/stat').read_text())
        loads = {k:percent(self.cpu.get(k),v) for k,v in ticks.items()}
        mem = {f[0].rstrip(':'):int(f[1])*1024 for f in map(str.split,Path('/proc/meminfo').read_text().splitlines())}
        net = network(Path('/proc/net/dev').read_text())
        rates=self.traffic.update(time.monotonic(),net,self.interval)
        self.cpu=ticks
        return loads,mem,rates,sensors()


def gpu_frames(stream):
    devices = {}
    device = None
    for line in stream:
        fields = line.rstrip('\n').split('\t')
        if fields[0]=='T':
            devices = {}
        elif fields[0]=='G' and len(fields)>=4:
            device = devices[fields[1]] = dict(name=fields[2],source=fields[3],denied=set())
        elif fields[0]=='M' and len(fields)==5 and device is not None:
            _,metric,raw,reason,unit = fields
            try:
                value = float(raw)
                if math.isfinite(value):
                    device[metric] = value
            except ValueError:
                if reason=='permission':
                    device['denied'].add(metric)
            device[metric+'_unit'] = unit
        elif fields[0]=='I' and device is not None and fields[1] in ('driver_model','sm_clock_max','mem_total','temp_kind','power_kind'):
            device[fields[1]] = fields[2]
        elif fields[0]=='E':
            device = None
        elif fields[0]=='Z':
            yield devices

def speed(value, decimal=','):
    """Same decimal thresholds and rounding as Control/src/metrics.js."""
    from decimal import Decimal, ROUND_HALF_UP
    if value is None:
        return '–'
    for unit in ('B/s','kB/s','MB/s','GB/s','TB/s'):
        if value < 999.5 or unit=='TB/s':
            step=Decimal('0.1' if unit!='B/s' and value<10 else '1')
            rounded=Decimal(float(value)).quantize(step,rounding=ROUND_HALF_UP)
            return str(rounded).replace('.',decimal)+' '+unit
        value/=1000

class Traffic:
    def __init__(self):
        self.previous=None
        self.rates=None

    def update(self,now,net,interval):
        if self.previous is not None:
            start,old=self.previous
            elapsed=now-start
            if elapsed < interval-0.05:
                return self.rates
            self.rates={name:tuple(max(0,x-y)/elapsed for x,y in zip(pair,old[name]))
                        for name,pair in net.items() if name in old}
        self.previous=now,net
        return self.rates
