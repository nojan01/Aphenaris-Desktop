from pathlib import Path
import tempfile, subprocess
from modes import NORMAL, DEBUG
from width import titles

with tempfile.TemporaryDirectory() as tmp:
    cfg=Path(tmp)/'grub.cfg.new'
    script=Path(tmp)/'modes.py'
    script.write_text(Path('modes.py').read_text().replace('/boot/grub/grub.cfg.new',str(cfg)))
    for version in ('6.12.122','6.12.123'):
        kernel=f'/@rootfs/boot/vmlinuz-{version}'
        init=f'/@rootfs/boot/initrd.img-{version}'
        old="""submenu 'Advanced options for Debian GNU/Linux' $menuentry_id_option 'gnulinux-advanced-id' {
 menuentry 'Previous' {
  linux /vmlinuz-old quiet splash
 }
 menuentry 'Recovery' {
  linux /vmlinuz-old single
 }
}
### END /etc/grub.d/10_linux ###
menuentry 'UEFI Firmware Settings' $menuentry_id_option 'uefi-firmware' {
 fwsetup
}
"""
        data="""set theme=/usr/share/aphenaris-boot/grub/theme.txt
### BEGIN /etc/grub.d/10_linux ###
menuentry 'Debian GNU/Linux' --class debian $menuentry_id_option 'gnulinux-simple-id' {
 load_video
 echo 'Loading Linux'
 linux KERNEL root=UUID=abc ro rootflags=subvol=@rootfs test="a quiet b" quiet splash loglevel=4
 initrd INIT
}
""".replace('KERNEL',kernel).replace('INIT',init)+old
        with cfg.open('wb',buffering=0) as out:
            out.write(data.encode())
            subprocess.run(['python3','-I',script],stdout=out,check=True)
            out.write(b'# END\n')
        subprocess.run(['grub-script-check',cfg],check=True)
        result=cfg.read_text()
        assert result.endswith(old.replace('Advanced options for Debian GNU/Linux','Erweiterte Optionen für Debian').replace('UEFI Firmware Settings','UEFI-Firmware-Einstellungen')+'# END\n')
        assert list(titles(result))==['Debian GNU/Linux – Normalstart','Debian GNU/Linux – Diagnosemodus','Erweiterte Optionen für Debian','UEFI-Firmware-Einstellungen']
        assert result.count(init)==2 and result.count(kernel)==2
        lines=[l for l in result.splitlines() if kernel in l]
        assert all('rootflags=subvol=@rootfs test="a quiet b"' in l and 'loglevel=4' not in l for l in lines)
        assert lines[0].endswith(NORMAL) and lines[1].endswith(DEBUG)
        assert 'quiet splash' not in lines[1] and result.count('Loading Linux')==1
        print(version,'OK')
