# SPDX-License-Identifier: GPL-2.0-or-later
# © 2026 N. Jander
"""Resolve launchers without executing desktop file contents. GNOME Software confirms removal."""
import os
from pathlib import Path
import re
import subprocess
import sys
import xml.etree.ElementTree as ET

def output(*args):
    try:
        return subprocess.run(args,capture_output=True,check=True,timeout=8,
                              text=True,errors='replace').stdout
    except (OSError,subprocess.SubprocessError):
        return ''

def target(filename,desktop):
    path=Path(filename)
    if path.name!=desktop or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9.+_-]*\.desktop',desktop):
        return None
    app=desktop.removesuffix('.desktop')
    for base,scope in [(Path('/var/lib/flatpak'),'system'),
                       (Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')/'flatpak','user')]:
        if path.parent==base/'exports/share/applications':
            return '--uninstall='+scope+'/flatpak/*/'+app+'/*'
    if path.parent!=Path('/usr/share/applications'):
        return None
    owner=output('/usr/bin/dpkg-query','-S',filename).strip().split(': ',1)
    if len(owner)!=2 or owner[1]!=filename:
        return None
    package=owner[0].split(':')[0]
    if not re.fullmatch('[a-z0-9][a-z0-9+.-]+',package):
        return None
    for candidate in (app,desktop):
        try:
            root=ET.fromstring(output('/usr/bin/appstreamcli','dump',candidate))
        except ET.ParseError:
            continue
        if (root.findtext('id')==candidate and package in [p.text for p in root.findall('pkgname')]
                and desktop in [l.text for l in root.findall('launchable')]):
            return '--uninstall=system/package/*/'+candidate+'/*'
    return '--details-pkg='+package

if __name__=='__main__':
    option=target(*sys.argv[1:])
    if not option:
        sys.exit(1)
    os.execv('/usr/bin/gnome-software',['gnome-software',option])
