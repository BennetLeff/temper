// Worst-case decision bounds for two independently held-open returns.
// Values are in V, ohms, A and us until reported.
'use strict';
const assert=require('node:assert/strict');
const shuntMin=49.9*.99, shuntMax=49.9*1.01;
const offMin=1e7, endMin=330000*.99, endMax=330000*1.01;
const parallel=(a,b)=>1/(1/a+1/b);
const rMin=3900*.99, rMax=3900*1.01+50;
const drive=3.6*(6/6040+1/10000+2/100000)/.99+33e-6;
const collision=drive+3.6*(2/rMin+1/endMin);
assert(collision<.006);
const error=.0001;
const minReading=(wire,resistance)=>shuntMin*(wire-.1)/(resistance+shuntMax)-error;
const maxReading=(wire,resistance)=>shuntMax*wire/(resistance+shuntMin)+error;
const offPath=parallel(offMin/2,endMin);
const highMin=minReading(.76*3,endMax);
const highMax=maxReading(3.65,offPath);
const missingMax=maxReading(3.65,offMin/2);
// With a single remaining contact in its low-resistance state,
// the worst current occurs with no other path to the return.
const oneClosed=minReading(.58*3,rMax);
assert(highMin>.00015 && highMax<.001 && missingMax<.00015 && oneClosed>.001);
// The 10 Mohm assumption matters. Both open contacts with 5 Mohm
// leakage can hide a missing end resistor given a positive readout error.
const loose=3.2*49.9/((5e6+3900)/2+49.9)+error;
assert(loose>.00015);
const weak=1/(1/endMin+2/offMin);
const closed=parallel(rMin/2,endMin);
const g=1/16362+1/9900+1/(closed+shuntMin);
const wireMin=(2.88/16362-.001/9900-1e-6)/g*(1-Math.exp(-53*g/.004));
assert(wireMin>.1 && wireMin<2.4);
const lowMin=minReading(wireMin,rMax/2);
assert(lowMin>.002);
console.log('Two branches, return shunt bypassed: '+(1000*collision).toFixed(6)+' mA collision, '+((.006-collision)*1e6).toFixed(2)+' uA remaining.');
console.log('High branch equivalent at least '+weak.toFixed(2)+' ohm. Closed wire at least '+wireMin.toFixed(6)+' V.');
console.log('Readout bounds in uV after 100 uV error:');
for(const [label,value] of Object.entries({highMin,highMax,missingMax,oneClosed,lowMin,loose}))
    console.log(label+' '+(1e6*value).toFixed(3));

// The two readings must represent the same instant. If the two
// readings are taken at different times, a switch transition can join
// a valid old current to an invalid new state. Check all code states.
function accepts(w,uv,rail=3) {return w>=.60*rail && uv>=150 && uv<=1000;}
let rejected=0,good=0;
for(const rail of [3,3.135,3.3,3.465,3.6])
for(const state of [0,1,2,3]) // set bit = corresponding contact closed
for(const sense of [shuntMin,shuntMax])
for(const end of [endMin,endMax,Infinity])
for(const off of [offMin,Infinity])
for(const a of [rMin,rMax])for(const b of [rMin,rMax])
for(const bias of [0,.1])
for(const dv of [-.02,.02])for(const du of [-100,100]) {
    const path=1/(1/end+1/(state&1?a:off)+1/(state&2?b:off));
    // Test just the high wire corner at the lower and upper limits.
    for(const w of [.76*rail,rail+.05]) {
        const uv=1e6*sense*(w-bias)/(sense+path)+du;
        const pass=accepts(w+rail*dv,uv,rail);
        assert.equal(pass,state===0 && end!==Infinity);
        if(pass)good++;else rejected++;
    }
}
assert(good===2560 && rejected===12800);
console.log(good+' expected HIGH states and '+rejected+' rejections over the return corners.');

// Two individually out-of-band observations can be mispaired.
// A closed contact at low wire voltage can carry the HIGH-band current.
const sensed=w=>1e6*49.9*w/(3900+49.9);
assert(!accepts(.03,sensed(.03)) && !accepts(3,sensed(3)) && accepts(3,sensed(.03)));
console.log('Using the current at 30 mV with a later 3 V wire reading creates a false HIGH.');
