export const themes = {
    Polarnacht: [57,15,'polarLight'], Aurora:[50,30,'aurora'],
    'Deep-Space':[60,90,'deepSpace'], Eclipse:[57,30,'eclipse'],
    'Nebula-V2':[32,30,'nebula'], Orbital:[88,30,'orbital']
};
export const formats = ['1280x1024','1366x768','1600x1200','1920x1080','1920x1200',
    '2560x1440','2560x1600','3440x1440','3840x2160','5120x1440'];

export function layout(theme,m,scale) {
    const [anchor] = themes[theme];
    const candidates = formats.map(size=>{
        const [w,h]=size.split('x').map(Number);
        const ratio=Math.max(m.width/w,m.height/h);
        const penalty=Math.abs(Math.log((w/h)/(m.width/m.height)));
        return {size,w,h,ratio,score:penalty*6+Math.abs(Math.log(ratio*scale))};
    });
    const {size,w,h,ratio}=candidates.sort((a,b)=>a.score-b.score)[0];
    // Match the source-space scale and integer crop in Kollektion/render.sh.
    let W=Math.round(h*1939/811), H=h;
    if(W<w){W=w; H=Math.round(w*811/1939);}
    let X=Math.floor((W-w)*anchor/100),Y=Math.round((H-h)*(theme==='Orbital'?.28:.5));
    if(theme==='Eclipse' && H>1.25*h){
        W=Math.round(h*1939/811); H=h; X=-Math.floor((w-W)/2); Y=0;
    }
    const width=Math.ceil(w*ratio),height=Math.ceil(h*ratio);
    // For non-catalogue aspects keep the subject in view, including portrait screens.
    const focus={Orbital:[3022/3440,315/1440],Eclipse:[1972/3440,707/1440],'Deep-Space':[2223/3440,675.5/1440]}[theme];
    const dx=width-m.width,dy=height-m.height;
    const clamp=(n,max)=>Math.round(Math.max(0,Math.min(n,max)));
    const x=focus ? clamp((focus[0]*W-X)*width/w-m.width/2,dx) : clamp(dx*anchor/100,dx);
    const y=focus ? clamp((focus[1]*H-Y)*height/h-m.height/2,dy) : clamp(dy/2,dy);
    return {size,width,height,x:-x,y:-y,transform:[X/W,Y/H,w/W,h/H]};
}
