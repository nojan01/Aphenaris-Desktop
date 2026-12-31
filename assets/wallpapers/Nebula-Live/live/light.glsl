uniform float phase;
vec3 nebula(sampler2D scene, vec2 uv) {
    vec3 base=texture2D(scene,uv).rgb;
    float peak=max(base.r,max(base.g,base.b));
    if(peak < .035) return base;
    float low=min(base.r,min(base.g,base.b));
    // Nearly neutral points in the existing plate stay fixed in space.
    float star=smoothstep(.43,.78,low/peak)*smoothstep(.055,.25,peak);
    float x=uv.x, y=uv.y;
    float sparkle=0.;
    if(star>.001) {
        // Only compact highlights get a twinkle, never bright gas clouds.
        vec2 dx=vec2(4./3440.,0.);
        vec3 halo=.5*(texture2D(scene,uv+dx).rgb+texture2D(scene,uv-dx).rgb);
        star*=smoothstep(.025,.16,low-min(halo.r,min(halo.g,halo.b)));
        float offset=193.*x+87.*y+3.*sin(23.*x+77.*y);
        sparkle=.17*sin(offset+phase*5.)+.10*sin(offset*1.7-phase*3.);
    }
    // Project the density field along the oblique luminous ridge.
    float gas=smoothstep(.026,.135,peak-low);
    vec3 color=base;
    if(gas>.0){
        float u=x-.083*y;
        float v=y+.36*x-.67+.035*sin(16.*x)+.027*sin(31.*x);
        float curl=sin(17.*u+12.*v-phase)+.62*sin(37.*u-19.*v+phase);
        float front=sin(21.*u-2.*phase+1.23*curl+4.*v);
        float fine=sin(52.*u+38.*v+2.*curl-3.*phase);
        float wisps=sin(82.*v+28.*u+1.7*front+1.4*curl-phase);
        // Layered emission fronts move along the ridge; never displace stars.
        float drift=35.*u+9.*v-4.*phase+1.3*curl;
        float plume=sin(drift+.65*sin(49.*v+front-2.*phase));
        float folds=sin(63.*v+1.7*plume+1.45*curl+17.*u-2.*phase);
        float thread=1.-abs(folds);
        float filament=thread*thread*(.58+.42*plume);
        float energy=.21*front+.10*curl+.085*fine+.075*wisps+.16*plume;
        vec3 ion=mix(vec3(.09,.80,1.),vec3(.82,.36,1.),smoothstep(.19,.72,x));
        float density=min(peak,.52);
        float haze=smoothstep(-.45,1.3,plume+.6*wisps+.45*fine);
        color+=gas*(base*energy+ion*density*(.38*filament+.22*haze));
    }
    color=mix(color,base*(1.+sparkle),star);
    float top=max(color.r,max(color.g,color.b));
    if(top>.75){
        float d=top-.75;
        color*=(.75+d*inversesqrt(1.+18.*d*d))/top;
    }
    return color;
}
