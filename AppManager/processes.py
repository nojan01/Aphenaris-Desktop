# SPDX-License-Identifier: MIT
# Copyright (c) 2026 N. Jander — see MIT-Process-Manager.txt
"""Aphenaris. Grouping helpers adapted from the local Ubuntu Process Manager 0.2.1."""
from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
import os, re, signal, time, json
from gi.repository import Gio, GLib

_APPLICATION_SCOPE = re.compile(r"/app\.slice/(app-[^/]+\.scope)(?:/|$)")
HZ=os.sysconf('SC_CLK_TCK')
PAGE=os.sysconf('SC_PAGE_SIZE')
BLOCK={'gnome-shell','systemd','gnome-session-b','Xwayland','Xorg','dbus-daemon','dbus-broker','pipewire','wireplumber','pulseaudio','gdm-wayland-ses'}

@dataclass(frozen=True)
class ProcessInfo:
    pid:int
    ppid:int
    command:str
    start:int
    state:str
    cgroup:str
    ticks:int
    rss:int
    elapsed_seconds:int
    cpu:float=0

@dataclass
class ApplicationGroup:
    key:str
    name:str
    desktop:str
    hung:bool=False
    processes:list[ProcessInfo]=field(default_factory=list)

def format_runtime(elapsed_seconds: int) -> str:
    hours, remainder = divmod(max(0, elapsed_seconds), 3_600)
    minutes, seconds = divmod(remainder, 60)
    if hours:
        return f"{hours:d}:{minutes:02d}:{seconds:02d}"
    return f"{minutes:d}:{seconds:02d}"


def _read_cgroup(pid: int) -> str:
    try:
        lines = Path(f"/proc/{pid}/cgroup").read_text(encoding="utf-8").splitlines()
    except OSError:
        return ""
    paths = [line.split(":", maxsplit=2)[-1] for line in lines if ":" in line]
    return next((path for path in paths if path), "")


def _application_scope(cgroup: str) -> str | None:
    match = _APPLICATION_SCOPE.search(cgroup)
    return match.group(1) if match else None


def _ancestor_distance(
    process: ProcessInfo, seed_pids: set[int], by_pid: dict[int, ProcessInfo],
) -> tuple[int, int] | None:
    """Liefert Abstand und Fenster-PID des nächsten sichtbaren Vorfahren."""
    current = process
    visited: set[int] = set()
    for distance in range(1, 256):
        parent_pid = current.ppid
        if parent_pid in seed_pids:
            return distance, parent_pid
        if parent_pid <= 1 or parent_pid in visited or parent_pid not in by_pid:
            return None
        visited.add(parent_pid)
        current = by_pid[parent_pid]
    return None


def termination_order(processes: list[ProcessInfo]) -> list[int]:
    """Ordnet Kinder vor Eltern, damit eine ganze Gruppe kontrolliert endet."""
    by_pid = {process.pid: process for process in processes}

    def depth(process: ProcessInfo) -> int:
        current = process
        seen: set[int] = set()
        value = 0
        while current.ppid in by_pid and current.ppid not in seen:
            seen.add(current.ppid)
            current = by_pid[current.ppid]
            value += 1
        return value

    return [process.pid for process in sorted(processes, key=lambda item: (-depth(item), item.pid))]


def read_process(pid,now):
    if pid in (0,1,os.getpid()): return None
    try:
        root=Path('/proc')/str(pid)
        if root.stat().st_uid!=os.getuid(): return None
        raw=(root/'stat').read_text(errors='replace')
        command,fields=raw[raw.index('(')+1:].rsplit(') ',1)
        f=fields.split()
        group=_read_cgroup(pid)
        if command in BLOCK or not group or '/system.slice/' in group or '/session.slice/' in group:
            return None
        if '@autostart.service' in group or 'org.gnome.Shell@' in group:
            return None
        start=int(f[19])
        return ProcessInfo(pid,int(f[1]),command,start,f[0],group,int(f[11])+int(f[12]),
                           max(0,int(f[21]))*PAGE,int(now-start/HZ))
    except (OSError,ValueError,IndexError,UnicodeError):
        return None

def windows():
    try:
        reply=Gio.bus_get_sync(Gio.BusType.SESSION,None).call_sync(
            'org.gnome.Shell','/local/aphenaris/Windows','local.aphenaris.Windows','List',
            None,GLib.VariantType.new('(s)'),Gio.DBusCallFlags.NO_AUTO_START,1200,None)
        return json.loads(reply.unpack()[0])
    except GLib.Error:
        return None

def group_apps(by_pid,entries):
    groups={}
    seeds={}
    for pid,desktop,name,hung in entries:
        if pid not in by_pid or not desktop or '/' in desktop: continue
        if desktop in ('local.aphenaris.AppManager.desktop','org.gnome.Shell.desktop'): continue
        key=desktop
        group=groups.setdefault(key,ApplicationGroup(key,name,desktop))
        group.hung |= hung
        seeds[pid]=key
    # Never infer membership just from a name, a launch time or a parent shell.
    for proc in by_pid.values():
        key=seeds.get(proc.pid)
        if not key:
            ancestor=_ancestor_distance(proc,seeds,by_pid)
            if ancestor and by_pid[ancestor[1]].cgroup==proc.cgroup:
                key=seeds[ancestor[1]]
        if key: groups[key].processes.append(proc)
    for group in groups.values():
        group.processes.sort(key=lambda p:(p.pid not in seeds,p.start,p.pid))
    return sorted(groups.values(),key=lambda g:g.name.casefold())

def fallback(by_pid):
    result=[]
    apps={a.get_id().removesuffix('.desktop'):a for a in Gio.AppInfo.get_all() if a.should_show() and a.get_id()}
    for p in by_pid.values():
        scope=_application_scope(p.cgroup)
        if not scope: continue
        key=re.sub(r'-[0-9]+\.scope$','',scope.removeprefix('app-').removeprefix('gnome-'))
        key=re.sub(r'\\x([0-9a-fA-F]{2})',lambda m:chr(int(m[1],16)),key)
        app=apps.get(key)
        if app and key!='local.aphenaris.AppManager':
            result.append((p.pid,app.get_id(),app.get_display_name(),False))
    return result

class Sampler:
    def __init__(self):
        self.last={}
        self.when=0

    def snapshot(self):
        now=time.clock_gettime(time.CLOCK_BOOTTIME)
        entries=windows()
        processes={}
        ticks={}
        for pid in os.listdir('/proc'):
            if not pid.isdecimal(): continue
            p=read_process(int(pid),now)
            if not p: continue
            k=(p.pid,p.start)
            ticks[k]=p.ticks
            if k in self.last and now>self.when:
                from dataclasses import replace
                p=replace(p,cpu=max(0,(p.ticks-self.last[k])*100/HZ/(now-self.when)))
            processes[p.pid]=p
        self.last=ticks
        self.when=now
        return group_apps(processes,fallback(processes) if entries is None else entries),entries is None

def same(p,q):
    return q is not None and (p.pid,p.start,p.command,p.cgroup)==(q.pid,q.start,q.command,q.cgroup)

def deliver(targets,force=False):
    """Pin and recheck all selected identities before sending any signals."""
    handles={}
    try:
        for p in targets:
            fd=os.pidfd_open(p.pid)
            handles[p.pid]=fd
            if not same(p,read_process(p.pid,time.clock_gettime(time.CLOCK_BOOTTIME))):
                raise RuntimeError('Die Prozessliste hat sich geändert. Bitte erneut auswählen.')
        for pid in termination_order(targets):
            try: signal.pidfd_send_signal(handles[pid],signal.SIGKILL if force else signal.SIGTERM)
            except ProcessLookupError: pass
    finally:
        for fd in handles.values(): os.close(fd)
