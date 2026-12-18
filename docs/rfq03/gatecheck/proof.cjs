// Synthetic end-resistor modulation. Time in us unless in integer 50 ns ticks.
'use strict';
const assert=require('node:assert/strict');
const {qualifies,slots}=require('./window.cjs');
const readError=100, offMin=1e7, s0=.99*49.9, s1=1.01*49.9;
const minimum=(w,path)=>1e6*(w-.1)*s0/(s1+path)-readError;
const maximum=(w,path)=>1e6*w*s1/(s0+path)+readError;
const weakest=minimum(3*.76,330000*1.01+50);
const strongest=maximum(3.65,1/(1/326700+2/offMin));
const absent=maximum(3.65,offMin/3);
const conducting=minimum(3*.58,3900*1.01+50);
const falseEnd=1e6*3.2*49.9/(49.9+5e6/3)+readError;
assert(weakest>190 && strongest<1000 && absent<170 && conducting>1000);
assert(absent>150 && falseEnd>190);
// With three off paths of 10 Mohm, the previous 150 uV cutoff could pass.
const oldFalse=1e6*3.65*49.9/(49.9+offMin/3)+readError;
assert(oldFalse>150 && oldFalse<170);
for(const [name,v] of Object.entries({weakest,strongest,absent,conducting,oldFalse,falseEnd}))
    console.log(name+' '+v.toFixed(3)+' uV');
// Bracket all observations with independent contact displacement up to
// 1 us, and a 1 us observation aperture. Rate can vary by phase.
const lo=1812, hi=1835;
const settled=1790-1-(1.01*1460+130+1);
const before=.99*lo-1-(1790+1);
const after=1990-1-(1.01*hi+130+1);
const span=[.99*(hi-lo)-4,1.01*(hi-lo)+4];
assert(settled>=183 && before>0 && after>0 && span[0]>10 && span[1]<30);
console.log('First settle '+settled.toFixed(2)+', bookend margins '+before.toFixed(2)+' and '+after.toFixed(2)+', visible gap '+span.map(x=>x.toFixed(2)).join('..')+' us.');
const make=missing=>slots.map(us=>({
    us,coherent:true,wire:(us===520||us===1300) ? .3 : 2.4,
    uv:us===520||us===1300?4000:missing.includes(us)?100:300
}));
// Exhaust every possible OFF mask on the 21 final samples, using a
// separate recognizer of the expected language for comparison.
const allowed=new Set();
for(let width=1;width<=3;width++)for(let i=1;i+width<=20;i++)
    allowed.add(((1<<width)-1)<<i);
let ok=0;
const readings=make([]);
for(let mask=0;mask<(1<<21);mask++){
    for(let i=0;i<21;i++)readings[i+4].uv=(mask>>i)&1?100:300;
    const decision=qualifies(readings);
    assert.equal(decision,allowed.has(mask));
    if(decision)ok++;
}
assert.equal(ok,54);
console.log(ok+' single gaps accepted, '+((1<<21)-ok)+' rejected final masks.');
let runs=0;
const sizes=[0,0,0,0];
for(let flight=0;flight<=1300;flight++)
for(const rate of [99,100,101])for(const scale of [99,100,101])
for(const first of [-2,0,2])for(const last of [-2,0,2]) {
    const a=flight*10+lo*rate+first*100;
    const b=flight*10+lo*rate+(hi-lo)*scale+last*100;
    const missing=slots.filter(t=>100*t>=a && 100*t<b);
    assert(qualifies(make(missing))); sizes[missing.length]++; runs++;
}
console.log(runs+' timing schedules, OFF sample counts 1/2/3: '+sizes.slice(1).join('/')+'.');
// Scan permanent withdrawals. Both sampled observers hold their decision
// until the next 10 us tick. Compare a continuously acting idealized veto.
// With equal timestamps the veto wins. Half-open grant interval [2000,2010).
console.log('delay_us  missed_at_1990  missed_at_2000  max_exposure_us_1990/2000/continuous');
for(const latency of [0,5,10,20,40,100,200]){
    const decision=2000*20, expiry=2010*20;
    const count=[0,0,0], worst=[0,0,0];
    for(let loss=1990*20;loss<=2009*20;loss++) {
        const visible=loss+latency;
        // Last completed observation, simultaneous recheck, continuous.
        const ends=[visible<=1990*20?decision:expiry,
                    visible<=decision?decision:expiry,
                    Math.max(decision,Math.min(visible,expiry))];
        ends.forEach((end,i)=>{
            const overlap=Math.max(0,end-Math.max(loss,decision));
            if(loss<=decision && overlap>0)count[i]++;
            worst[i]=Math.max(worst[i],overlap);
        });
        if(loss===1999.5*20)assert.equal(ends[1]===decision,latency<=10);
    }
    assert.deepEqual(count,[latency?201:200,latency,latency]);
    assert.deepEqual(worst,[200,latency?200:199,latency]);
    console.log([latency/20,...count.slice(0,2),worst.map(t=>t/20).join('/')].join('\t'));
}
console.log('Window exposure only. No physical veto or latency bound established.');
