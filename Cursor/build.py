"""Original Aphenaris Xcursor artwork, drawn in 48-unit coordinates."""
from pathlib import Path
import cairo as C
from math import pi,cos,sin
import subprocess,tempfile,tarfile

base=Path(__file__).resolve().parent
theme=base/'Aphenaris-Cyan'
out=theme/'cursors'
out.mkdir(parents=True,exist_ok=True)
(theme/'index.theme').write_text('[Icon Theme]\nName=Aphenaris Cyan\nComment=Aphenaris · Cyan und Violett\nInherits=Adwaita\n')
sizes=(16,18,20,22,24,28,32,36,40,44,48,54,60,64,72,80,96)
aliases={
'default':'left_ptr arrow top_left_arrow wayland-cursor',
'drag-pending':'no-drop dnd-none dnd_no_drop',
'right_ptr':'','pointer':'hand1 hand2 pointing_hand link pointer-move',
'text':'ibeam xterm','vertical-text':'','wait':'watch','progress':'left_ptr_watch',
'grab':'openhand','grabbing':'closedhand','move':'fleur size_all all-scroll all-resize dnd-move',
'crosshair':'cross tcross cross_reverse diamond_cross target plus','cell':'',
'not-allowed':'forbidden crossed_circle circle',
'help':'question_arrow left_ptr_help whats_this dnd-ask','context-menu':'',
'copy':'dnd-copy','alias':'dnd-link','zoom-in':'','zoom-out':'','X_cursor':'x-cursor pirate',
'ew-resize':'sb_h_double_arrow size_hor size-hor h_double_arrow col-resize split_h',
'ns-resize':'sb_v_double_arrow size_ver size-ver v_double_arrow row-resize split_v double_arrow',
'nwse-resize':'bd_double_arrow size_fdiag','nesw-resize':'fd_double_arrow size_bdiag',
'ne-resize':'top_right_corner ur_angle','sw-resize':'bottom_left_corner ll_angle',
'nw-resize':'top_left_corner ul_angle','se-resize':'bottom_right_corner lr_angle',
'n-resize':'top_side top_tee sb_up_arrow up-arrow','s-resize':'bottom_side bottom_tee sb_down_arrow down-arrow',
'e-resize':'right_side right_tee sb_right_arrow right-arrow','w-resize':'left_side left_tee sb_left_arrow left-arrow',
'color-picker':'pencil','center_ptr':'',
}
dark='090e25'
white='bdfbff'
cyan='35edff'
violet='9976ff'
def rgb(h):return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def draw(c,k,t=0):
    c.set_line_join(C.LINE_JOIN_ROUND)
    c.set_line_cap(C.LINE_CAP_ROUND)
    g=C.LinearGradient(9,6,26,41)
    for pos,col in [(0,'ecffff'),(.35,'49f5ff'),(.68,'4296ff'),(1,'ac65ff')]:
        g.add_color_stop_rgb(pos,*rgb(col))
    def ink(col):
        if isinstance(col,str): c.set_source_rgb(*rgb(col))
        else: c.set_source(col)
    def line(points,col=white,w=3,edge=0):
        c.new_path()
        for x,y in points:c.line_to(x,y)
        if edge:
            ink(dark);c.set_line_width(w+edge);c.stroke_preserve()
        ink(col);c.set_line_width(w);c.stroke()
    def fill(col=g,border=3):
        ink(dark);c.set_line_width(border*2);c.stroke_preserve()
        ink(col);c.fill()
    def poly(pts,col=g,border=3):
        c.new_path()
        for pt in pts:c.line_to(*pt)
        c.close_path();fill(col,border)
    def disk(x,y,r,col,b=2):
        c.new_path();c.arc(x,y,r,0,2*pi);fill(col,b)
    def ring(x,y,r):
        for i in range(12):
            a=2*pi*(i+t)/12
            col=['46377f','6143bc','814dfc','9167ff','826cff','607fff','379dff','19bcff','1fd9ff','4eefff','9cfaff','ffffff'][i]
            disk(x+r*cos(a),y+r*sin(a),r*(.119+i*.009),col,1.1)
    hot=(24,24)
    if k in ['default','right_ptr','drag-pending','progress','copy','alias','help','context-menu']:
        hot=(5,4)
        if k=='right_ptr': c.translate(48,0);c.scale(-1,1);hot=(43,4)
        c.save()
        if k not in ['default','right_ptr']:c.scale(.79,.79)
        poly([(5,4),(40,26),(25,27),(34,40),(26,44),(18,30),(8,40)],g,2.7)
        poly([(10,13),(29,24),(20,24),(16,26),(11,32)],'18214e',0)
        c.restore()
        if k not in ['default','right_ptr']:
            if k=='progress': ring(34,33,9)
            else:
                disk(34,33,11,'4932ac')
                if k=='drag-pending':line([(28,33),(40,33)],white,3)
                if k=='copy':
                    line([(28,33),(40,33)]);line([(34,27),(34,39)])
                if k=='alias':
                    line([(29,38),(39,28),(39,36)]);line([(32,28),(39,28)])
                if k=='context-menu':
                    for y in [28,33,38]:line([(29,y),(39,y)],white,2)
                if k=='help':
                    line([(30,29),(32,27),(36,27),(38,29),(38,31),(34,34)],white,2.8)
                    disk(34,39,1.6,white,0)
    elif k=='wait':ring(24,24,16)
    elif k in ['pointer','grab','grabbing']:
        point=k=='pointer'
        if point:hot=(18,5)
        h=6 if point else 12 if k=='grab' else 19
        c.move_to(14,26);c.line_to(14,h+3);c.curve_to(14,h-3,22,h-3,22,h+3)
        c.line_to(22,20 if point else h+7)
        for x,y in [(22,17 if point else h-3),(29,19 if point else h),(36,23 if point else h+4)]:
            c.curve_to(x,y-2,x+7,y-2,x+7,y+3);c.line_to(x+7,y+8)
        c.curve_to(43,36,38,38,37,43);c.line_to(18,43);c.line_to(5,27)
        c.curve_to(2,22,8,19,14,26);c.close_path();fill()
        line([(21,35),(34,35)],'26225c',3)
    elif k in ['text','vertical-text']:
        if k=='vertical-text':c.translate(48,0);c.rotate(pi/2)
        for pts in [[(24,7),(24,41)],[(15,5),(21,5),(24,8),(27,5),(33,5)],[(15,43),(21,43),(24,40),(27,43),(33,43)]]:
            line(pts,white,3,4)
        line([(24,10),(24,38)],cyan,3)
    elif k in ['zoom-in','zoom-out']:
        hot=(18,18)
        line([(29,29),(42,42)],violet,6,5)
        disk(19,19,14,g,3);disk(19,19,10,dark,0)
        line([(13,19),(25,19)])
        if k=='zoom-in':line([(19,13),(19,25)])
    elif k=='not-allowed':
        disk(24,24,18,'ff618e');disk(24,24,12,dark,0)
        line([(13,13),(35,35)],'ff618e',5)
    elif k=='X_cursor':
        for y in (10,38):line([(10,y),(38,48-y)],g,6,5)
    elif k in ['crosshair','cell']:
        for a in range(4):
            line([(24,5),(24,17)],cyan if a%2 else white,3,4)
            c.translate(48,0);c.rotate(pi/2)
        if k=='cell':poly([(18,18),(30,18),(30,30),(18,30)],violet,2)
        else:disk(24,24,2,white,1)
    elif k=='color-picker':
        hot=(5,43)
        poly([(5,43),(10,32),(35,7),(41,13),(16,38)])
        line([(24,12),(36,24)],violet,5,4)
    elif k=='center_ptr':
        hot=(24,4);poly([(24,4),(41,37),(24,30),(7,37)])
    else:
        c.translate(24,24)
        angle={'e':0,'se':1,'s':2,'sw':3,'w':4,'nw':5,'n':6,'ne':7,'ew':0,'ns':2,'nwse':1,'nesw':3}
        direction=k.split('-')[0]
        if k=='move':angles=[0,2,4,6]
        else:
            a=angle[direction]
            angles=[a,a+4] if direction in ['ew','ns','nwse','nesw'] else [a]
        for a in angles:
            c.save();c.rotate(pi*a/4)
            line([(-10 if len(angles)==1 else 0,0),(18,0)],cyan,4,4)
            line([(11,-7),(18,0),(11,7)],white,4,4)
            c.restore()
        disk(0,0,2,cyan,0)
    return hot

with tempfile.TemporaryDirectory() as tmp:
    work=Path(tmp)
    for k,names in aliases.items():
        lines=[]
        for size in sizes:
            scale=size/48
            for t in range(12 if k in ['wait','progress'] else 1):
                surface=C.ImageSurface(C.FORMAT_ARGB32,size,size)
                c=C.Context(surface);c.scale(scale,scale)
                x,y=draw(c,k,t)
                file=f'{size}-{t}.png'
                surface.write_to_png(str(work/file))
                lines.append(f'{size} {round(x*scale)} {round(y*scale)} {file} 70')
        (work/'config').write_text('\n'.join(lines)+'\n')
        subprocess.run(['xcursorgen','config',str(out/k)],cwd=work,check=True)
        for name in names.split():
            path=out/name
            if path.is_symlink() and path.readlink()!=Path(k):
                path.unlink()
            if not path.is_symlink():path.symlink_to(k)
    scale=1
    surface=C.ImageSurface(C.FORMAT_ARGB32,648,204)
    c=C.Context(surface);c.set_source_rgb(*rgb('10172c'));c.paint()
    c.rectangle(0,102,648,102);c.set_source_rgb(*rgb('edf5ff'));c.fill()
    for i,k in enumerate(['default','pointer','text','progress','grab','move','ew-resize','wait','help','copy','zoom-in','crosshair','not-allowed','grabbing','nwse-resize','alias']):
        c.save();c.translate(20+i%8*78,24+i//8*102);draw(c,k);c.restore()
    surface.write_to_png(str(base/'preview.png'))
with tarfile.open(base/'Aphenaris-Cyan.tar.gz','w:gz') as archive:
    archive.add(theme,arcname=theme.name)
