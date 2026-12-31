import ctypes,glob
lib=ctypes.CDLL(glob.glob('/usr/lib/*/plymouth/script.so')[0])
lib.script_parse_file.argtypes=[ctypes.c_char_p]
lib.script_parse_file.restype=ctypes.c_void_p
tree=lib.script_parse_file(b'aphenaris.script')
if not tree: raise SystemExit('Plymouth syntax error')
lib.script_parse_op_free(ctypes.c_void_p(tree))
print('Plymouth syntax OK')

from pathlib import Path
for name in ('theme.txt','Menue.html'):
    text=Path(name).read_text()
    if 'A P H E N A R I S' not in text or 'VELUNARIS' in ''.join(text.split()).upper():
        raise SystemExit('Incorrect branding in '+name)
