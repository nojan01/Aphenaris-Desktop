uniform float phase;
vec3 eclipse(sampler2D scene,vec2 uv){
    vec3 base=texture2D(scene,uv).rgb;
    vec2 px=uv*vec2(3440.,1440.);
    vec2 v=px-vec2(1972.,707.);
    float d=length(v)-448.;
    if (d < -12. || d>900.) return base;
    float peak=max(base.r,max(base.g,base.b));
    if(peak < .004) return base;
    float a=atan(v.y,v.x);
    float h=max(d,0.)/448.;
    float veil=smoothstep(6.,46.,d)*(1.-smoothstep(530.,900.,d));
    // Arc-shaped field lines carry outward travelling density variations.
    float field=a+.07*h*sin(6.*a+1.6*h)+.013*sin(9.*a-4.*h+phase);
    float wind=sin(9.*field+2.*phase-6.*h)+.45*sin(21.*field-3.*phase+7.*h);
    float rays=sin(91.*field+3.*sin(27.*field+phase)-2.*phase)
             +.54*sin(193.*field+1.6*sin(37.*a-2.*phase)+phase);
    float front=sin(11.*h-4.*phase+2.*sin(5.*a+phase));
    float brightness=veil*(.21*wind+.095*rays+.12*front+.07*sin(phase));
    vec3 color=base*(1.+brightness);
    // Faint plasma threads, strongest near the limb. Keep the disk fixed.
    float filament=max(0.,rays-.58);
    color+=veil*filament*filament*min(peak,.36)*vec3(.10,.18,.27)*(.72+.28*front);
    vec2 glint=px-vec2(2333.,430.);
    // Preserve the diamond and its immediate halo. Carry brighter bundles
    // of filaments outwards through the cooler parts of the corona.
    float boost=.40*veil*smoothstep(105.,250.,length(glint));
    if(boost>0.) {
        float plume=sin(14.*h-6.*phase+2.3*sin(7.*field+phase)+.8*sin(19.*field));
        float bundle=smoothstep(-.4,1.3,rays+.42*wind);
        float stream=(.48+.52*bundle)*(.5+.5*plume);
        float extra=.14*wind+.065*rays+.08*front+.23*(stream-.30);
        color+=boost*(base*extra+vec3(.11,.23,.36)*min(peak,.34)*stream);
        color=max(color,base*.22);
    }
    float glow=exp(-dot(glint,glint)/14600.)*smoothstep(-9.,4.,d);
    float pulse=.53+.32*sin(phase*2.)+.15*sin(phase*5.+.8);
    color+=glow*vec3(.30,.16,.048)*pulse*(1.-base);
    float top=max(color.r,max(color.g,color.b));
    if(top>.80){
        float excess=top-.80;
        color*=(.80+excess*inversesqrt(1.+30.*excess*excess))/top;
    }
    return color;
}
