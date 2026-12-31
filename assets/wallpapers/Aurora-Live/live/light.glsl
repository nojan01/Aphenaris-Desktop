uniform float phase;
vec3 aurora(sampler2D scene,vec2 uv) {
    vec3 base=texture2D(scene,uv).rgb;
    float peak=max(base.r,max(base.g,base.b));
    float chroma=peak-min(base.r,min(base.g,base.b));
    // Keep the star field stationary. Light varies only in the coloured curtains.
    if (chroma<.025 || peak<.045) return base;
    float amount=smoothstep(.025,.18,chroma)*smoothstep(.045,.22,peak);
    float h=uv.y-.48;
    float x=uv.x+.065*h+.021*h*sin(7.*uv.x+phase);
    // Two bands drift in opposite directions, with finer field-aligned rays.
    float fold=sin(14.*x-2.*phase+.9*sin(7.*x+phase));
    float front=sin(31.*x-3.*phase+1.2*fold+1.8*h);
    float back=sin(19.*x+2.*phase-3.*h+.7*sin(12.*x-phase));
    float strand=113.*x+3.1*fold-4.*phase+1.5*front;
    float rays=sin(strand)+.55*sin(2.2*strand-1.2*phase+2.*back);
    float light=.147*fold+.139*front+.082*back+.073*rays;
    vec3 tint=mix(vec3(.05,.94,.79),vec3(.69,.31,1.),smoothstep(.47,.86,x));
    vec3 color=base*(1.+amount*light)+tint*(amount*.075*max(front+.48*rays,0.));
    float top=max(color.r,max(color.g,color.b));
    if(top>.73){
        float d=top-.73;
        color*=(.73+d*inversesqrt(1.+16.*d*d))/top;
    }
    return color;
}
