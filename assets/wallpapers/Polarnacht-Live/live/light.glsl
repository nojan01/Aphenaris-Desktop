// Compress only highlights. One scale factor preserves RGB ratios.
vec3 polarHighlights(vec3 color) {
    float peak = max(color.r, max(color.g, color.b));
    if (peak <= .68) return color;
    float d = peak - .68;
    float mapped = .68 + d * inversesqrt(1.0 + d*d/(.26*.26));
    return color * (mapped / peak);
}
uniform float phase;
vec3 polarLight(vec3 rgb,vec2 uv){
    float lake = step(.612,uv.y);
    float h = mix(uv.y,1.224-uv.y,lake);
    // Static areas have exactly zero modulation in V5.
    if (h >= .568) return rgb;
    float excess = rgb.g-max(rgb.r,rgb.b*.94);
    float falloff = 1.-smoothstep(.47,.568,h);
    float rose = 0., mask = 0., waterMask = 0., strength = 0.;
    if (lake > .5) {
        float lum = dot(rgb,vec3(.213,.715,.072));
        if (lum <= .10 || max(excess,rgb.r-rgb.g) <= .008) return rgb;
        waterMask = smoothstep(.008,.115,max(excess,rgb.r-rgb.g))*falloff;
        strength = smoothstep(.10,.36,lum);
    } else {
        if (excess <= .018 && (rgb.r-rgb.g <= .025 || rgb.b <= .20)) return polarHighlights(rgb);
        rose = smoothstep(.025,.16,rgb.r-rgb.g)*smoothstep(.20,.42,rgb.b);
        mask = max(smoothstep(.018,.19,excess),rose)*falloff;
    }
    float x = uv.x + (h-.32)*(.5-uv.x)*.20;
    float flow = 35.*x + 1.4*sin(14.*x+phase) - 2.*phase;
    float curtain = sin(flow+1.6*h) + .43*sin(2.0*flow+.5*sin(phase)+.8*h+phase);
    float fine = sin(212.*x+3.*sin(23.*x-phase)+4.*phase+6.*h);
    float wave = .18*curtain + .062*fine + .089*sin(16.*x+phase+5.*h)
        + .033*sin(384.*x-7.*phase+sin(flow)) + .035*sin(8.*phase+30.*x);
    if (lake > .5) {
        float response = wave*waterMask*strength;
        float gain = 1.15*response/(1.+.62*abs(response));
        gain *= 1.-smoothstep(.72,1.,max(max(rgb.r,rgb.g),rgb.b))*step(0.,gain);
        return rgb*(1.+gain);
    }
    float light = wave*mask;
    vec3 shine = mix(vec3(.10,1.,.67),vec3(1.,.36,.71),rose);
    return polarHighlights(max(rgb + light*(rgb*.70+shine*.34)+max(light,0.)*vec3(.23,.04,.16),vec3(0.)));
}

// Short wind ripples. Displace the reflected image, never its brightness.
vec2 waterUV(vec2 uv) {
    if (uv.y <= .62) return uv;
    float depth = (uv.y-.62)/.38;
    float perspective = log(1.+3.*depth);
    float x = uv.x;
    float swell = 1.7*sin(38.*x+phase+8.*depth)+.86*sin(72.*x-2.*phase);
    float a = sin(43.*perspective+16.*x-3.*phase+swell);
    float b = sin(71.*perspective-36.*x-4.*phase+1.9*sin(51.*x+phase+9.*depth));
    float c = sin(108.*perspective+55.*x-6.*phase+1.6*sin(92.*x-2.*phase));
    float fade = smoothstep(0.,.26,depth)*(.58+.42*depth)
               * (.79+.21*sin(32.*x+16.*depth+phase))*smoothstep(0.,.012,1.-uv.y);
    // Horizontal refraction breaks up vertical shafts, with smaller, faster
    // ripples on top of a longer wave. Keep samples inside the texture.
    vec2 delta = vec2(2.1*b+1.7*a+.35*c,4.2*a+2.1*b+.55*c);
    return clamp(uv+fade*delta/vec2(3440.,1440.),vec2(.0003),vec2(.9997));
}
