import tempfile,subprocess
from pathlib import Path
from unittest.mock import patch
import update_core as u

for fail in ('','install','restore','backup'):
    with tempfile.TemporaryDirectory() as tmp:
        backup=Path(tmp)
        state=['1']
        calls=[]
        def run(args,**kw):
            calls.append(args[0])
            if args[0]=='/usr/bin/dpkg-repack':
                if fail=='backup':raise subprocess.CalledProcessError(1,args)
                (backup/'old.deb').touch()
            elif args[0]=='/usr/bin/dpkg':
                if fail=='restore':raise subprocess.CalledProcessError(1,args)
                state[0]='1'
            elif '-s' not in args:
                state[0]='2'
                if fail:raise subprocess.CalledProcessError(1,args)
        with patch.object(u.subprocess,'run',run),patch.object(u,'installed',lambda k:state[0]),patch.object(u,'metadata',lambda p:dict(name='aphenaris-installer',version='1' if str(p).endswith('old.deb') else '2')):
            try:
                u.package_transaction(['new.deb'],['aphenaris-installer'],backup)
                assert not fail
            except subprocess.CalledProcessError:
                assert fail
            assert state[0]==('1' if fail in ('backup','install') else '2')
            if fail=='backup': assert len(calls)==2
print('Simulated package recovery OK')
