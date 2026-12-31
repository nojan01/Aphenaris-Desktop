# SPDX-License-Identifier: GPL-2.0-or-later
"""Open the installed wizard at the requested page. Never advance or confirm."""
from pathlib import Path
import runpy
import sys

base=Path('/usr/share/aphenaris-installer/Installer')
sys.path.insert(0,str(base))
wizard=runpy.run_path(str(base/'aphenaris-install.py'),run_name='aphenaris_setup')
mode=sys.argv[1]
if mode=='restore' and not wizard['remove'].snapshots():
    sys.exit(3)

def activate(app):
    window=app.get_active_window()
    if not window:
        window=wizard['Wizard'](app)
        index={'desktop':0,'system':1,'restore':2 if window.backups else 0,
               'remove':window.remove_index}[mode]
        window.action.set_selected(index)
    window.present()

if __name__=='__main__':
    app=wizard['Adw'].Application(application_id='local.aphenaris.Installer')
    app.connect('activate',activate)
    app.run([sys.argv[0]])
