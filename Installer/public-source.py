#!/usr/bin/env python3
"""Stage a reviewed release tree. No git history, local previews or credentials."""
from pathlib import Path
import subprocess, shutil, sys, tarfile
root=Path(__file__).resolve().parents[1]
output=Path(sys.argv[1]).resolve()
output.mkdir(parents=True,exist_ok=False)
target=output/'Aphenaris-1.0.4'
allowed=set((root/'Installer/public-icons.txt').read_text().splitlines())
for entry in (root/'Installer/public-files.txt').read_text().splitlines():
    p=Path(entry)
    if p.is_absolute() or '..' in p.parts or '.git' in p.parts:
        raise ValueError(entry)
    if p.parts[:2]==('assets','icons') and p.name not in allowed:
        raise ValueError(entry)
    if p.suffix=='.deb' and entry not in ('Control/gnome-shell-extension-dashtodock_100-2_all.deb','Pulsar/weckpilot-qt6_0.5.4_amd64.deb'):
        raise ValueError(entry)
    if p.suffix in ('.key','.pem') and entry!='Installer/release.pem':
        raise ValueError(entry)
    src=root/p
    if not src.resolve().is_relative_to(root) or (src.is_symlink() and src.readlink().is_absolute()):
        raise ValueError(entry)
    (target/p).parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,target/p,follow_symlinks=False)
if set(p.name for p in (target/'assets/icons').iterdir())!=allowed:
    raise ValueError('icon inventory mismatch')
subprocess.run([sys.executable, target/"i18n/check.py", "--update"], check=True, stdout=sys.stderr)
def public_metadata(member):
    member.uid = member.gid = 0
    member.uname = member.gname = 'root'
    return member

with tarfile.open(output/(target.name+'.tar.gz'),'x:gz') as archive:
    archive.add(target,arcname=target.name,filter=public_metadata)
print(target)
