import {calculate} from './src/calculate.js';
const cases=[
    ['1+2*3','7'],['2^3^2','512'],['-2^2','-4'],['(8+2)*3','30'],['200*15%','30'],
    ['2,5 km in m','2500 m'],['32 °F in °C','0 °C'],['1 GiB to MiB','1024 MiB'],
    ['100 km/h in m/s','27.7777777778 m/s'],['1 bar in kPa','100 kPa'],
    ['0/0',null],['1/0',null],['1+foo',null],['(1+2',null],['2 kg in m',null],
    ['2;quit()',null],['2**3',null],
];
for (const [q,want] of cases){
    if(calculate(q)!==want)throw Error(q+' '+calculate(q));
}
print(cases.length+' calculations OK');
