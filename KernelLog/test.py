import json
import kernel_log as k
from unittest.mock import patch
rows=k.parse('\n'.join(json.dumps(dict(PRIORITY=str(n),MESSAGE=m,__MONOTONIC_TIMESTAMP='4326844')) for n,m in [(3,'nvme error -25'),(4,'NVMe timeout'),(2,'Critical'),(6,'Ready')]))
assert [len(k.select(rows,i,'')) for i in range(4)]==[3,2,1,4]
assert len(k.select(rows,0,'NvMe'))==2
assert not k.select(rows,2,'error')
with patch.object(k.subprocess,'run') as run:
    run.return_value.returncode=0
    run.return_value.stdout=b''
    k.read(1,True)
    args=run.call_args.args[0]
    assert '--boot=-1' in args and args[0]=='/usr/bin/pkexec'
    k.read(0,False)
    assert run.call_args.args[0][0]=='/usr/bin/journalctl'
app=k.Adw.Application(application_id='local.aphenaris.KernelLogTest')
app.register()
with patch.object(k.Viewer,'load'):
    w=k.Viewer(app)
    w.finished([],'Kein Zugriff')
    assert w.unlock.get_visible()
    w.finished(rows,'')
    w.search.set_text('nvme')
    w.mode.set_selected(2)
    assert w.status.get_text().startswith(('1 von 4','1 of 4'))
    assert not w.unlock.get_visible()
    w.close()
print('OK')
