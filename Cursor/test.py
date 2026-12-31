from pathlib import Path
from struct import unpack_from
root=Path(__file__).parent/'Aphenaris-Cyan/cursors'
styles=0
for path in root.iterdir():
    assert path.is_file()
    if path.is_symlink(): continue
    styles+=1
    data=path.read_bytes()
    assert data[:4]==b'Xcur'
    n=unpack_from('<I',data,12)[0]
    frames=12 if path.name in ('progress','wait') else 1
    assert n==17*frames
    seen={}
    for i in range(n):
        kind,size,offset=unpack_from('<3I',data,16+i*12)
        w,h,x,y,delay=unpack_from('<5I',data,offset+16)
        assert w==h==size and x<w and y<h and delay==70
        pixels=data[offset+36:offset+36+4*w*h]
        assert len(pixels)==4*w*h and any(pixels)
        seen.setdefault(size,set()).add(pixels)
    assert 18 in seen and all(len(images)==frames for images in seen.values())
print(styles,'styles,',len(list(root.iterdir())),'names')
