// © 2026 N. Jander · SPDX-License-Identifier: GPL-2.0-or-later
const units = new Map();
for (const [family, entries] of Object.entries({
    length:{mm:.001,cm:.01,m:1,km:1000,in:.0254,zoll:.0254,ft:.3048,yd:.9144,mi:1609.344,nmi:1852},
    area:{'m²':1,'km²':1e6,'cm²':.0001,ha:10000},
    weight:{mg:1e-6,g:.001,kg:1,t:1000,lb:.45359237,oz:.028349523125},
    volume:{ml:.001,cl:.01,l:1,'m³':1000,gal:3.785411784},
    time:{ms:.001,s:1,min:60,h:3600,d:86400},
    speed:{'m/s':1,'km/h':1/3.6,mph:.44704,kn:1852/3600},
    data:{b:1,kb:1e3,mb:1e6,gb:1e9,tb:1e12,kib:1024,mib:1048576,gib:1073741824,tib:1099511627776},
    pressure:{pa:1,hpa:100,kpa:1000,bar:100000,psi:6894.757293},
    energy:{j:1,kj:1000,wh:3600,kwh:3600000,kcal:4184},
    temperature:{c:1,k:1,f:5/9}
})) for (const [key,scale] of Object.entries(entries))
    units.set(key,[family,scale,key==='f'?459.67:key==='c'?273.15:0]);

export function calculate(input) {
    if (!input || input.length>160) return null;
    const value=input.trim().replaceAll(',','.').replaceAll('×','*').replaceAll('÷','/');
    const conversion=value.match(/^([-+]?(?:\d+\.?\d*|\.\d+))\s*(°?[a-zA-Z/²³]+)\s+(?:in|to|nach|→|=)\s*(°?[a-zA-Z/²³]+)$/i);
    const format=n=>Number.isFinite(n)?String(Number(n.toPrecision(12))):null;
    if (conversion) {
        const get=k=>units.get(k.toLowerCase().replace('°',''));
        const a=get(conversion[2]), b=get(conversion[3]);
        if (!a || a[0]!==b?.[0]) return null;
        const n=(Number(conversion[1])+a[2])*a[1]/b[1]-b[2];
        const text=format(a[0]==='temperature' && Math.abs(n)<1e-12?0:n);
        return text===null?null:text+' '+conversion[3];
    }
    const tokens=value.match(/\d+\.?\d*|\.\d+|\S/g) ?? [];
    let i=0;
    function expression(min=0) {
        const token=tokens[i++];
        let n;
        if (token==='(') {
            n=expression();
            if (tokens[i++]!==')') return NaN;
        } else if (token==='-' || token==='+') n=(token==='-'?-1:1)*expression(3);
        else n=Number(token);
        while(i<tokens.length) {
            const op=tokens[i];
            if (op==='%') { n/=100; i++; continue; }
            const p={'+':1,'-':1,'*':2,'/':2,'^':3}[op];
            if (!p || p<min) break;
            i++;
            const rhs=expression(op==='^'?p:p+1);
            n=op==='+'?n+rhs:op==='-'?n-rhs:op==='*'?n*rhs:op==='/'?n/rhs:n**rhs;
        }
        return n;
    }
    const result=expression();
    return i===tokens.length?format(result):null;
}
