"""Debian 13 update-grub: transform only the pending configuration."""
import os
from pathlib import Path
import re
import subprocess

NORMAL = 'quiet splash loglevel=3 systemd.show_status=false rd.systemd.show_status=false'
DEBUG = 'loglevel=8 ignore_loglevel systemd.show_status=yes rd.systemd.show_status=yes plymouth.enable=0 rd.plymouth=0'
KEYS = {item.split('=')[0] for item in (NORMAL+' '+DEBUG).split()}

def transform(cfg):
    start = cfg.index('### BEGIN /etc/grub.d/10_linux ###\n')
    end = cfg.index('### END /etc/grub.d/10_linux ###', start)
    section = cfg[start:end]
    match = re.search(r"^menuentry 'Debian GNU/Linux' ([^\n]*'gnulinux-simple-[^'\n]+' \{)\n(.*?)^\}$",
                      section, re.M | re.S)
    if not match:
        raise ValueError('Kein eindeutiger Debian-Standardeintrag')
    header, body = match.groups()
    if len(re.findall(r'^\s*linux\s+',body,re.M)) != 1 or not re.search(r'^\s*initrd\s+',body,re.M):
        raise ValueError('Kernel oder initrd fehlt')
    def entry(label, flags):
        lines = []
        for line in body.splitlines():
            if line.lstrip().startswith('linux\t') or line.lstrip().startswith('linux '):
                # Preserve quoted values and GRUB variables verbatim.
                line = re.sub(r'''(?:"[^"]*"|'[^']*'|\\.|[^\s"'\\])+''',
                              lambda m: '' if m[0].split('=')[0] in KEYS else m[0], line)
                line = line.rstrip()+' '+flags
            if flags == NORMAL and re.match(r'^\s*echo\s',line):
                continue
            if flags == DEBUG and line.strip() == 'savedefault':
                continue
            lines.append(line)
        tail = header if flags == NORMAL else header.replace('gnulinux-simple-', 'aphenaris-debug-')
        return "menuentry 'Debian GNU/Linux – "+label+"' "+tail+'\n'+'\n'.join(lines)+'\n}'
    pair = entry('Normalstart',NORMAL)+'\n'+entry('Diagnosemodus',DEBUG)
    result = section[:match.start()]+pair+section[match.end():]
    result = result.replace("submenu 'Advanced options for Debian GNU/Linux' ",
                            "submenu 'Erweiterte Optionen für Debian' ",1)
    rest = cfg[end:].replace("menuentry 'UEFI Firmware Settings' $menuentry_id_option 'uefi-firmware'",
                             "menuentry 'UEFI-Firmware-Einstellungen' $menuentry_id_option 'uefi-firmware'",1)
    return cfg[:start]+result+rest

def main():
    pending = Path('/boot/grub/grub.cfg.new')
    if not pending.is_file() or not os.path.samestat(pending.stat(),os.fstat(1)):
        return
    original = pending.read_bytes()
    if b'/usr/share/aphenaris-boot/grub/theme.txt' not in original:
        return
    try:
        updated = transform(original.decode()).encode()
    except ValueError as exc:
        print('Aphenaris: Debian-Menü beibehalten:',exc,file=os.sys.stderr)
        return
    subprocess.run(['/usr/bin/grub-script-check'],input=updated,check=True)
    # grub-mkconfig shares its output descriptor with the hooks. Leave it at EOF.
    if os.lseek(1,0,os.SEEK_CUR) != len(original):
        raise RuntimeError('Unexpected grub-mkconfig output position')
    os.lseek(1,0,os.SEEK_SET)
    with os.fdopen(1,'wb',closefd=False) as out:
        out.write(updated)
        out.flush()
        out.truncate()

if __name__ == '__main__':
    main()
