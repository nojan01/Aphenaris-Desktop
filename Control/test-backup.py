# SPDX-License-Identifier: GPL-2.0-or-later
"""Test the packaged backup module in an isolated settings backend."""
import os, sys, tempfile, zipfile, subprocess, json, io, contextlib
from pathlib import Path
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    os.environ.update(HOME=tmp, XDG_CONFIG_HOME=tmp+'/config', XDG_DATA_HOME=tmp+'/data',
                      XDG_STATE_HOME=tmp+'/state', XDG_CACHE_HOME=tmp+'/cache', GSETTINGS_BACKEND='memory')
    with zipfile.ZipFile(Path(__file__).with_name('control@aphenaris.local.shell-extension.zip')) as z:
        for name in z.namelist():
            if name=='profiles.py' or name.startswith('schemas/'):
                z.extract(name,root)
    subprocess.run(['glib-compile-schemas',str(root/'schemas')],check=True)
    sys.path.insert(0,tmp)
    import profiles as p
    p.schemas()
    control='org.gnome.shell.extensions.aphenaris-control'
    wm='org.gnome.desktop.wm.preferences'
    values=[(control,'workspace-edge-drag','false'),(control,'monitor-independent','true'),(control,'monitor-pages',"{'DP-1': [0, 1]}"),(control,'monitor-selected',"{'DP-1': 1}"),('org.gnome.mutter','workspaces-only-on-primary','false'),(control,'night-enabled','true'),(control,'night-start','1234'),(control,'widget-system','true'),(control,'widget-text',"'Demo'"),(control,'aphenaris-mission',"['<Super>j']"),(control,'panel-notifications','false'),
            (control,'panel-interval','7'),(wm,'num-workspaces','2'),('org.gnome.mutter','dynamic-workspaces','false')]
    for sid,k,text in values:
        obj,schema,_=p.settings[sid]
        assert obj.set_value(k,p.GLib.Variant.parse(schema.get_key(k).get_value_type(),text,None,None))
    for k in p.optional_files:
        p.write(p.config/k,k.encode())
    before=p.snapshot()
    sys.argv=['profiles.py','--backup']
    with contextlib.redirect_stdout(io.StringIO()) as capture:
        p.main()
    for sid,k,_ in values:
        p.settings[sid][0].reset(k)
    for k in p.optional_files:
        p.write(p.config/k,b'changed')
    sys.argv=['profiles.py','--restore',capture.getvalue().strip()]
    p.main()
    assert p.snapshot()==before
    legacy=json.loads(json.dumps(before))
    del legacy['values']['org.gnome.mutter'],legacy['values'][wm]['num-workspaces']
    for k in list(legacy['values'][control]):
        if not k.startswith(('workspace-edge-drag','monitor-','widget-','night-')) and k not in ('aphenaris-mission','panel-notifications'): continue
        del legacy['values'][control][k]
    for k in p.optional_files:
        del legacy['files'][k]
        p.write(p.config/k,b'keep')
    p.apply(p.prepare(legacy))
    assert all((p.config/k).read_bytes()==b'keep' for k in p.optional_files)
    assert p.snapshot()['values']==before['values']
    print('Backup, restore and compatibility OK')
