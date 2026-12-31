import {cpuCounters,usage,memory,interfaces,rates,speed} from './src/metrics.js';
function check(value) {if(!value) throw Error('Fehler bei der Berechnung');}
const a=cpuCounters('cpu  10 5 10 20 0 0 0 0 0 0');
const b=cpuCounters('cpu  30 5 15 90 5 0 0 0 15 0');
check(usage(a,b)===25 && usage(a,a)===null);
check(memory('MemTotal: 10485760 kB\nMemAvailable: 3145728 kB').percent===70);
const device=(name,rx,tx)=>name+': '+rx+' 0 0 0 0 0 0 0 '+tx+' 0 0 0 0 0 0 0\n';
const start=interfaces(device('lo',0,0)+device('eth0',100,200)+device('wlan0',20,30),1e6);
const end=interfaces(device('lo',500,500)+device('eth0',2100,4000200)+device('wlan0',0,0)+device('usb0',999,999),3e6);
const result=rates(start,end);
check(result.down===1000 && result.up===2000000 && speed(result.up)==='2,0 MB/s');
print('CPU RAM Upload Download OK');
