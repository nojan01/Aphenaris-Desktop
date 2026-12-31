"""Generate Aphenaris desktop glyphs using the existing project frame."""
from pathlib import Path
import sys
out=Path(sys.argv[1])
frame=(out/'logout.svg').read_text().split('<g transform=')[0]
def icon(name,body):
    (out/f'vel-{name}.svg').write_text(frame+body+'</svg>')
def shape(d,fill='a'):
    return f'<path fill="url(#{fill})" d="{d}"/>'
def line(d,c='#bdffff',w=4):
    return f'<path fill="none" stroke="{c}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round" d="{d}"/>'
icon('glass','<path fill="#94ddff" opacity=".07" d="M5 43V26Q5 5 26 5H74Q95 5 95 26V32Q57 54 5 43"/>')
icon('home',shape('M24 45L50 21L76 45V74Q76 80 70 80H30Q24 80 24 74Z','b')+
     line('M16 50L50 19L84 50','#76faff',7)+shape('M41 80V58Q41 54 45 54H55Q59 54 59 58V80Z'))
icon('drive',shape('M15 61L26 27Q27 22 33 22H67Q73 22 74 27L85 61Z')+
     '<rect x="14" y="52" width="72" height="27" rx="9" fill="url(#b)"/>'+line('M25 65H51')+'<circle cx="72" cy="65" r="4" fill="#70ffce"/>')
icon('usb',shape('M37 33V14H63V33Z')+line('M44 21V25M56 21V25','#273160',3)+
     '<rect x="29" y="31" width="42" height="54" rx="11" fill="url(#b)"/>'+line('M42 72H58'))
icon('network',line('M50 32V54M26 65V54H74V65')+''.join(f'<rect x="{x}" y="{y}" width="28" height="22" rx="6" fill="url(#{c})"/>' for x,y,c in [(36,15,'a'),(12,63,'b'),(60,63,'b')]))
page=shape('M25 24Q25 16 33 16H57L76 35V76Q76 84 68 84H33Q25 84 25 76Z','b')+shape('M56 16V31Q56 36 61 36H76Z')
for name,glyph in {
    'document':line('M37 46H63M37 56H63M37 66H53'),
    'image':shape('M29 70L42 49L51 59L59 48L72 70Z')+'<circle cx="42" cy="37" r="6" fill="#ffe17f"/>',
    'video':shape('M42 40L65 54L42 68Z'),
    'audio':line('M44 63V43L62 39V59M44 63Q44 70 36 68Q30 62 44 61M62 59Q62 66 54 64Q48 58 62 57'),
    'archive':line('M44 24H49M49 32H54M44 40H49M49 48H54M45 57H55V69H45Z'),
    'code':line('M40 46L32 54L40 62M61 46L69 54L61 62M54 43L46 65'),
    'pdf':shape('M17 44H70V71H17Z','red')+line('M26 63V51H33V57H26M40 63V51H46L49 54V60L46 63ZM56 63V51H63M56 57H61','#fff',2.5)
}.items(): icon(name,page+glyph)
icon('unknown',shape('M50 15L59 41L85 50L59 59L50 85L41 59L15 50L41 41Z')+shape('M50 35L65 50L50 65L35 50Z','b'))
