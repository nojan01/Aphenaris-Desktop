from pathlib import Path
import os, re, shlex, struct, sys, tempfile

def titles(config):
    stack=[]
    for line in config.splitlines():
        line=line.strip()
        if line.startswith('}') and stack:
            stack.pop()
        if not re.match(r'(menuentry|submenu)\s',line):
            continue
        lexer=shlex.shlex(line,posix=True)
        lexer.whitespace_split=True
        try:
            kind,title=next(lexer),next(lexer)
        except (ValueError, StopIteration):
            continue
        if not stack:
            yield title
        if not re.search(r'}\s*;?\s*(#.*)?$',line):
            stack.append(kind)

def width(config,font):
    data=font.read_bytes()
    pos=0
    while True:
        tag,n=struct.unpack_from('>4sI',data,pos)
        pos+=8
        if tag==b'CHIX': break
        pos+=n
    widths={c:struct.unpack_from('>H',data,offset+8)[0]
            for c,flags,offset in struct.iter_unpack('>IBI',data[pos:pos+n])}
    longest=max(sum(widths.get(ord(c),16) for c in title) for title in titles(config))
    # Two equal insets including GRUB icon slot, gap and padding
    return max(160,longest + 2 * (32 + 4 + 6))

def main():
    cfg=Path('/boot/grub/grub.cfg')
    if '--installed' not in sys.argv:
        cfg=cfg.with_suffix('.cfg.new')
        if not cfg.is_file() or not os.path.samestat(cfg.stat(),os.fstat(1)): return
    config=cfg.read_text(errors='replace')
    dest=Path('/usr/share/aphenaris-boot/grub/theme.txt')
    if str(dest) not in config or not dest.exists(): return
    size=width(config,Path('/boot/grub/fonts/unicode.pf2'))
    old=dest.read_text()
    new,count=re.subn(r'(?s)(\+ boot_menu\s*\{[^}]*?\bwidth\s*=\s*)\d+',lambda m:m[1]+str(size),old)
    if count!=1: raise ValueError('boot_menu width')
    if new!=old:
        with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
            path=Path(tmp)/'theme.txt'
            path.write_text(new)
            path.chmod(0o644)
            path.replace(dest)
    print(f'Aphenaris GRUB: {size} px',file=sys.stderr)

if __name__=='__main__':
    try: main()
    except Exception as error:
        print('Aphenaris: Breite beibehalten:',error,file=sys.stderr)
