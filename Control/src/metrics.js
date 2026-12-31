// Linux counters. guest and guest_nice are already included in user and nice.
export function cpuCounters(data) {
    const values=data.split('\n',1)[0].trim().split(/\s+/).slice(1,9).map(Number);
    if(values.length!==8 || !values.every(Number.isFinite)) return null;
    return {total:values.reduce((sum,n)=>sum+n,0),idle:values[3]+values[4]};
}

export function usage(before,after) {
    if(!before || !after || after.total<=before.total) return null;
    const busy=1-(after.idle-before.idle)/(after.total-before.total);
    return Math.max(0,Math.min(100,Math.round(100*busy)));
}

export function memory(data) {
    const total=Number(data.match(/^MemTotal:\s+(\d+)/m)?.[1]);
    const available=Number(data.match(/^MemAvailable:\s+(\d+)/m)?.[1]);
    if(!total || !(available>=0 && available<=total)) return null;
    const used=total-available;
    const gib=n=>(n/1048576).toFixed(1).replace('.',',');
    return {percent:Math.round(100*used/total),detail:gib(used)+' von '+gib(total)+' GiB'};
}

export function interfaces(data,time) {
    const devices=new Map();
    for(const row of data.split('\n')) {
        const colon=row.lastIndexOf(':');
        if(colon<0) continue;
        const name=row.slice(0,colon).trim();
        if(name==='lo') continue;
        const fields=row.slice(colon+1).trim().split(/\s+/);
        const rx=Number(fields[0]),tx=Number(fields[8]);
        if(Number.isFinite(rx) && Number.isFinite(tx)) devices.set(name,{rx,tx});
    }
    return {devices,time};
}

export function rates(before,after) {
    if(!before || !after || after.time<=before.time) return null;
    const seconds=(after.time-before.time)/1e6;
    let down=0,up=0;
    for(const [name,now] of after.devices) {
        const old=before.devices.get(name);
        if(!old) continue;
        down+=Math.max(0,now.rx-old.rx);
        up+=Math.max(0,now.tx-old.tx);
    }
    return {down:down/seconds,up:up/seconds};
}

export function speed(bytes) {
    if(bytes==null) return '–';
    const units=['B/s','kB/s','MB/s','GB/s','TB/s'];
    let i=0;
    while(bytes>=999.5 && i<units.length-1) {bytes/=1000;i++;}
    return bytes.toFixed(i && bytes<10 ? 1:0).replace('.',',')+' '+units[i];
}
