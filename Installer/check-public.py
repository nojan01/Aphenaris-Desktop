"""Audit the candidate without installing any packages. Run after the builds."""
import sys, subprocess, zipfile, tempfile, hashlib, tarfile
from pathlib import Path
from update_core import metadata, validate, digest
root=Path(__file__).resolve().parents[1]
def require(ok, detail):
    if not ok: raise SystemExit('FAIL '+str(detail))
allowed=set((root/'Installer/public-icons.txt').read_text().splitlines())
expected=set((root/'Installer/public-files.txt').read_text().splitlines())
with tarfile.open(sys.argv[1]) as archive:
    entries={str(Path(*Path(m.name).parts[1:])):m for m in archive if not m.isdir()}
    require(set(entries)==expected,'source inventory')
    for name,m in entries.items():
        p=Path(name)
        if p.parts[:2]==('assets','icons'):require(p.name in allowed,p)
        if m.isfile():require(archive.extractfile(m).read()==(root/p).read_bytes(),p)
        elif m.issym():require(m.linkname==str((root/p).readlink()),p)
        else:require(False,p)
paths=['Installer/aphenaris-installer_1.0.0~rc2_all.deb','Voyager/aphenaris-voyager_0.4.19_all.deb',
       'Pulsar/weckpilot-qt6_0.5.4_amd64.deb','Boot/aphenaris-boot_1.0.10_all.deb',
       'Login/aphenaris-gdm_1.0.6_all.deb','Monitor/aphenaris-monitor_0.1.5_all.deb']
packages=[root/p for p in paths]
validate([dict(metadata(p),file=p.name,sha256=digest(p),size=p.stat().st_size) for p in packages])
with tempfile.TemporaryDirectory() as d:
    share=Path(d)/'usr/share'
    for p in packages:
        subprocess.run(['dpkg-deb','-x',p,d],check=True)
        doc=share/'doc'/metadata(p)['name']
        require((doc/'copyright').is_file(),doc)
        if p.parent.name in {'Installer','Boot','Login'}:
            for notice in ('RECHTE.md','MARKEN.md'):
                require((doc/notice).read_bytes()==(root/notice).read_bytes(),doc/notice)
            require(digest(doc/'CC-BY-4.0.txt')==digest(root/'LICENSES/CC-BY-4.0.txt'),doc)
    inside=list((share/'aphenaris-installer').rglob('*.deb'))
    require(len(inside)==5 and {digest(p) for p in inside}=={digest(p) for p in packages[1:]},inside)
    with zipfile.ZipFile(share/'aphenaris-installer/Control/control@aphenaris.local.shell-extension.zip') as z:
        names=set(z.namelist())
        require(z.read('language-template.json')==(root/'i18n/templates/Aphenaris.json').read_bytes(),'language template')
        for n in ('CC-BY-4.0.txt','copyright','GPL-2','Aphenaris-LICENSE.txt','desktopIconsIntegration.js','observatory.png','saver.js','uninstall.py','setup_panel.py','notices/MIT-Hardwaretest','notices/BSD-NVML','notices/MIT-GPUTaskman','notices/TMFMC-NOTICE','icons/local.aphenaris.Monitor.svg'):
            require(n in names,n)
        for n in allowed: require('icons/'+n in names,n)
        for n in names:
            if n.startswith('icons/') and n.endswith('.svg'):
                require(n=='icons/local.aphenaris.Monitor.svg' or Path(n).name in allowed or Path(n).name.startswith('vel-'),n)
        require(b'1-clause BSD' in z.read('desktopIconsIntegration.js'),'BSD')
    notice=(share/'doc/aphenaris-installer/copyright').read_text()
    for part in ['MIT License','GPL-3.0-only','1-clause BSD','CC BY 4.0','Dash to Dock']:
        require(part in notice,part)
print('OK',len(entries),'source entries, 6 packages, 5 embedded DEBs, icon selection and notices')
