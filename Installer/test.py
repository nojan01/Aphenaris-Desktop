import runpy
from pathlib import Path
from unittest.mock import patch
m=runpy.run_path(str(Path(__file__).with_name('aphenaris-install.py')),run_name='installer')
app=m['Adw'].Application(application_id='local.aphenaris.TestInstaller')
app.register()
for style in (True,False):
    w=m['Wizard'](app)
    if w.stage==-1:w.advance()
    assert not m['check'](),m['check']()
    w.advance()
    w.cancel()
    assert w.stage==0
    w.style.set_active(style)
    with patch('threading.Thread') as t:
        w.advance()
        t.assert_not_called()
        w.advance()
        assert ('--windows' in t.call_args.kwargs['args'][0])==style
    w.finish(0,'')
    w.close()
print('OK')
from pathlib import Path
import system_parts as parts
with patch.object(parts,'status',return_value=('Test',True)):
    w=m['Wizard'](app)
    if w.stage==-1:w.advance()
    w.action.set_selected(1)
    assert not w.next.get_sensitive()
    w.packages['boot'].set_active(True)
    with patch.object(parts,'command',side_effect=ValueError('selection changed')):
        w.advance()
        assert w.stage==0 and w.action.get_sensitive() and w.command is None
    w.advance()
    assert w.command==['/usr/bin/pkexec','/usr/bin/apt-get','-y','--no-remove','-o','DPkg::Lock::Timeout=90','install',str(parts.archive('boot'))]
    assert 'initramfs' in w.details.get_text() or 'initial RAM disk' in w.details.get_text()
    w.cancel()
    w.packages['boot'].set_active(False)
    assert not w.packages['pulsar'].get_active()
    w.packages['pulsar'].set_active(True)
    w.advance()
    assert w.command[7:]==[str(parts.archive('pulsar'))] and w.command[7].endswith('_amd64.deb')
    w.cancel()
    w.packages['pulsar'].set_active(False)
    assert not w.packages['monitor'].get_active()
    w.packages['monitor'].set_active(True)
    w.packages['voyager'].set_active(True)
    w.packages['gdm'].set_active(True)
    w.advance()
    assert str(parts.archive('voyager')) in w.command
    assert str(parts.archive('monitor')) in w.command
    assert str(parts.archive('gdm')) in w.command
    w.finish(126,'')
    assert 'freigabe' in w.details.get_text().lower() or 'authorization' in w.details.get_text()
    w.close()
print('Systemauswahl OK')
from vel_text import language
with patch.object(m['Gio'].AppInfo,'launch_default_for_uri') as launch:
    w=m['Wizard'](app)
    if w.stage==-1:w.advance()
    assert w.next.get_label()==('Weiter' if language=='de' else 'Next')
    w.open_help()
    assert launch.call_args.args[0].endswith('help-'+language+'.html')
    w.close()

w=m['Wizard'](app)
if w.stage==-1:w.advance()
with patch('threading.Thread') as thread:
    w.action.set_selected(w.remove_index)
    w.advance()
    assert '--remove' in w.command
    w.cancel()
    thread.assert_not_called()
    assert w.stage==0
w.close()

with patch.object(m['setup'],'EXT',Path('/nonexistent/aphenaris')), patch.object(m['remove'],'snapshots',return_value=[]):
    w=m['Wizard'](app)
    assert w.stage==-1
    w.minimal.set_active(True)
    w.advance()
    assert w.stage==0 and w.switches['panel'].get_active() and not w.switches['orbit'].get_active()
    w.close()
with patch('subprocess.check_output',return_value='GNOME Shell 49.0'):
    assert '49' in m['setup'].compatibility()
print('Welcome and compatibility OK')
