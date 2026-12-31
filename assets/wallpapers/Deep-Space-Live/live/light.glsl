uniform float phase;
// Zero by default for the desktop wallpaper.
uniform float saverMode;
// Top 1440 rows: original. Last 160 rows: galaxy without foreground stars.
vec3 deepSpace(sampler2D scene,vec2 uv) {
    vec2 size=vec2(3440.,1600.);
    vec2 px=uv*size;
    if(px.y>=1440.)return vec3(0.);
    vec3 plate=texture2D(scene,uv).rgb;
    vec3 col=plate;
    vec3 star=vec3(0.);
    bool inside=false;
    const float zoom=2.42;
    vec2 d=(px-vec2(2223.,675.5))/zoom;
    if(abs(d.x)<148. && abs(d.y)<75.) {
        vec2 axis=normalize(vec2(.919,-.394));
        vec2 side=vec2(-axis.y,axis.x);
        vec2 disk=vec2(dot(d,axis),dot(d,side)*3.65);
        float r=length(disk);
        if(r<143.) {
            inside=true;
            // Recover star flux from the screen blend and rotate in the disk plane.
            vec2 ref=vec2(px.x,1520.+(px.y-676.)*.4);
            vec3 bg=texture2D(scene,ref/size).rgb;
            vec3 flux=clamp((plate-bg)/max(vec3(.01),1.-bg),0.,1.);
            float cs=cos(phase),sn=sin(phase);
            vec2 rot=mat2(cs,sn,-sn,cs)*disk;
            vec2 src=vec2(2223.,1519.8)+(axis*rot.x+side*(rot.y/3.65))*zoom*vec2(1.,.4);
            vec2 dy=side*zoom*vec2(1.,.4)*(.56*abs(sn));
            vec3 moved=(texture2D(scene,(src-dy)/size).rgb+texture2D(scene,(src+dy)/size).rgb)*.5;
            float arms=cos(2.*atan(disk.y,disk.x)+2.*phase-6.*log(1.+r*.075));
            moved+=vec3(.041,.077,.115)*smoothstep(.15,1.,arms)*smoothstep(8.,40.,r);
            float weight=mix(.68,.85,saverMode)*(1.-smoothstep(105.,139.,r))*smoothstep(2.,21.,r);
            vec3 gas=mix(bg,moved,weight);
            star=flux*(1.-gas);
            col=gas+star;
        }
    }
    float peak=max(plate.r,max(plate.g,plate.b));
    if(peak>.04 && !inside){
        vec2 dx=vec2(4./3440.,0.);
        vec3 halo=.5*(texture2D(scene,uv+dx).rgb+texture2D(scene,uv-dx).rgb);
        star=max(plate-halo,vec3(0.));
    }
    if(max(star.r,max(star.g,star.b))>.016){
        float offset=px.x*.038+px.y*.047+2.*sin(px.x*.016+px.y*.014);
        float blink=.28*sin(phase*12.+offset)+.19*sin(phase*19.+1.78*offset);
        // Brighten the peaks more than we dim the troughs. Keep faint
        // stars visible even on a dark display.
        blink+=saverMode*(.55*blink+1.35*max(blink,0.));
        col+=star*blink;
        float top=max(col.r,max(col.g,col.b));
        if(top>.82) {
            float e=top-.82;
            col*=(.82+e*inversesqrt(1.+34.*e*e))/top;
        }
    }
    return col;
}
