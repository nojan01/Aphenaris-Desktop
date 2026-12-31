uniform float phase;
uniform float rotation;
vec3 lunarHash(vec3 v) {
    v=fract(v*vec3(.1031,.1030,.0973));
    v+=dot(v,v.yxz+33.33);
    return fract((v.xxy+v.yxx)*v.zyx);
}
// Surface coordinates follow a rotating sphere. Lighting stays in view space.
float maria(vec3 p) {
    vec3 f=fract(p),i=floor(p); f=f*f*(3.-2.*f);
    vec3 x=vec3(1.,0.,0.),y=x.zxy,z=x.yzx;
    return mix(mix(mix(lunarHash(i).x,lunarHash(i+x).x,f.x),
                   mix(lunarHash(i+y).x,lunarHash(i+x+y).x,f.x),f.y),
               mix(mix(lunarHash(i+z).x,lunarHash(i+x+z).x,f.x),
                   mix(lunarHash(i+y+z).x,lunarHash(i+x+y+z).x,f.x),f.y),f.z);
}
float craters(vec3 p,vec3 sun) {
    vec3 k=floor(p);
    vec3 rnd=lunarHash(k);
    vec3 delta=fract(p)-(.3+.4*rnd);
    float rad=.09+.19*rnd.x;
    float dist=length(delta)/rad;
    float slope=dot(delta,sun)/rad;
    return (smoothstep(.74,1.,dist)-1.)*.22+
       (.18-.36*slope)*(1.-smoothstep(.0,.32,abs(dist-.9)));
}
vec3 moon(vec3 original,vec2 xy) {
    vec2 p=(xy-vec2(3022.,315.))/92.;
    float rr=dot(p,p);
    if(rr>=1.)return original;
    vec3 n=vec3(p,sqrt(1.-rr));
    vec3 light=normalize(vec3(-.84,-.49,-.13));
    float incidence=dot(n,light);
    if(incidence<-.62)return original;
    float c=cos(rotation),s=sin(rotation);
    mat3 spin=mat3(c,0.,s,0.,1.,0.,-s,0.,c);
    vec3 t=spin*n, sun=spin*light;
    float relief=.35*(maria(t*4.2)-.5)+.22*(maria(t*11.)-.5)
        +.2*(maria(t*34.)-.5)+.18*(maria(t*86.)-.5);
    relief+=craters(t*4.7+1.4,sun)+.8*craters(t*11.7,sun)+.6*craters(t*24.,sun);
    float day=pow(max(0.,incidence),.83);
    vec3 surface=vec3(.035,.044,.108)+vec3(.91,.87,.88)*day*(.88+1.7*relief);
    surface+=vec3(.055,.058,.10)*smoothstep(-.12,.28,incidence);
    return mix(original,min(surface,vec3(.97)),(1.-smoothstep(.89,.99,rr))*smoothstep(-.62,-.20,incidence));
}
float spot(vec2 v) { return 1.0-smoothstep(.35,1.,dot(v,v)); }

// Project an elliptical region of the ocean onto its local tangent plane.
// Two overlapping advection intervals keep cloud features moving in one direction.
vec3 orbital(sampler2D scene, vec2 uv) {
    vec3 col=texture2D(scene,uv).rgb;
    if(uv.x>.84 && uv.x<.91 && uv.y<.30) return moon(col,uv*vec2(3440.,1440.));
    float t=phase/6.28318530718;
    float edge=.371+.254*uv.x*uv.x;
    float h=uv.y-edge;
    if(h < -.10 || uv.y>.964) return col;
    if(h < .035) {
        float sun=spot(vec2((uv.x-.21-.056*sin(phase))/.28,h/.082));
        return col+(1.-col)*vec3(.11,.22,.28)*sun*(1.-smoothstep(.0,.035,h))*(.57+.43*sin(phase+.8));
    }
    vec2 p=uv*vec2(1032.,432.);
    // Sheared tangent plane follows the perspective of the distant storm.
    vec2 q=p-vec2(756.,325.);
    q.y=(q.y-.08*q.x)*3.05;
    float radius=length(q);
    float storm=1.-smoothstep(54.,159.,radius);
    vec2 drift=vec2(0.);
    float clouds=0.;
    if (p.x<328.) {
        clouds=max(spot((p-vec2(122.,332.))/vec2(183.,35.)),
                   spot((p-vec2(13.,273.))/vec2(93.,68.)));
        drift=vec2(31.,3.)*(.86+.14*sin(p.y*.09));
    } else if (p.x<665.) {
        clouds=spot((p-vec2(488.,366.+.13*(505.-p.x)))/vec2(174.,35.));
        drift=vec2(24.,-4.);
    }
    if(storm>0. || clouds>0.) {
        float a=fract(t)-.5, b=fract(t+.5)-.5;
        float rate=.58/(1.+.00014*radius*radius);
        vec2 angle=vec2(a,b)*rate*storm;
        vec2 cs=cos(angle), sn=sin(angle);
        vec2 xx=cs*q.x-sn*q.y, yy=sn*q.x+cs*q.y;
        vec2 du=xx-q.x, dv=(yy-q.y)/3.05+.08*du;
        vec2 va=vec2(du.x,dv.x)-drift*a*clouds;
        vec2 vb=vec2(du.y,dv.y)-drift*b*clouds;
        vec3 ca=texture2D(scene,clamp(uv+va/vec2(1032.,432.),.001,.999)).rgb;
        vec3 cb=texture2D(scene,clamp(uv+vb/vec2(1032.,432.),.001,.999)).rgb;
        float weight=1.-smoothstep(0.,.5,abs(a));
        col=mix(col,mix(cb,ca,weight),max(storm,clouds));
    }
    if(p.x<350. && p.y<264.) {
        float region=spot((p-vec2(208.+14.*sin(phase),220.))/vec2(91.,42.));
        float glitter=sin(2.1*p.y+sin(.31*p.x+phase)+phase*5.);
        float glint=region*(.13*sin(phase+1.)+.04*glitter);
        col+=glint*min(col,1.-col)*vec3(1.,.88,.65);
    }
    return col;
}
