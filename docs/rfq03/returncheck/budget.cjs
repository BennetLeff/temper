// Offline sensitivity study. Ohms, volts, amps, microseconds.
'use strict';
const assert=require('node:assert/strict');
const {offsets}=require('../risecheck/timing.cjs');
const shunt=49.9, remote=1910;
const scale=.99, end=330000;
const otherLoad=3.6*(6/6040+1/10000+2/100000)/scale+33e-6;
const collision=r=>1000*(otherLoad+3.6/(scale*r));
assert(collision(1800)>6 && collision(1910)<6 && collision(1960)<6);
console.log('Driven collision mA, with the return shunt shorted:');
for(const r of [1800,1910,1960]) console.log(r+' ohm remote: '+collision(r).toFixed(6));
console.log('Trial intact limit '+(remote+shunt).toFixed(1)+' ohm, '+collision(remote+shunt).toFixed(6)+' mA.');

// Earliest and latest times for a physical contact edge, allowing
// either short or long phases, fixed flight and launch delays, plus
// 1 us of contact timing error on either side.
const observations=[
    [320,320], [520,520], [900,900], [1300,1300], [1800,1990]
];
let cells=0;
for(const [i,[first,last]] of observations.entries()){
    const settle=first-1-(130+1.01*offsets[i]+1);
    const lead=.99*offsets[i+1]-1-(last+1);
    // Reserve 1 us also for the observation aperture.
    assert(settle>=(i%2?53:183) && lead>0);
    cells+=(last-first)/10+1;
    console.log(first+'..'+last+' us: minimum settled '+settle.toFixed(2)+', before next edge '+lead.toFixed(2)+' us.');
}
assert.equal(cells,24);

// Compare the closed state with the scalar solution starting at 0 V.
// Below the lower bound the pull-up is weakest at 2.88 V and 16.362k.
// The bridge to PERMIT cannot drain this node below the bound.
// Pin voltage >= -1 mV includes the possible tiny initial leakage dip.
const pull=5*3240*1.01, b=9900;
const lowerG=1/pull+1/b+1/(scale*(remote+shunt));
const lowerI=2.88/pull-1e-6-.001/b;
const lowerW=lowerI/lowerG*(1-Math.exp(-53*lowerG/.004));
assert(lowerW>.1 && lowerW<2.4);
const lowCurrent=(lowerW-.1)/((remote+shunt)*1.01+50);
const releasedMin=(.76*3-.1)*shunt*.99/((end+remote+shunt)*1.01);
const releasedMax=3.65*shunt*1.01/((end+remote+shunt)*.99);
const closedMin=lowCurrent*shunt*.99;
const error=.0001;
assert(releasedMin-error>.00015 && releasedMax+error<.001);
assert(closedMin-error>.002);
console.log('Settled LOW wire floor '+lowerW.toFixed(6)+' V. Closed shunt floor '+(1e6*closedMin).toFixed(2)+' uV.');
console.log('Released shunt bounds '+(1e6*releasedMin).toFixed(2)+'..'+(1e6*releasedMax).toFixed(2)+' uV before error.');
console.log('Permitted error 100 uV. Smallest release margin '+(1e6*releasedMin-250).toFixed(2)+' uV. Broken loop margin 50 uV.');

// If the measured wire clears 0.60 supply with 0.02 supply error,
// even an abnormal drive cannot hide an intact, continuously closed return
// at the same instant. No assumption about slew on the pin is needed.
const forcedMin=(.58*3-.1)*shunt*.99/((remote+shunt)*1.01+50)-error;
assert(forcedMin>.001);
console.log('At a qualifying wire reading the closed shunt must read at least '+(1e3*forcedMin).toFixed(4)+' mV.');
module.exports={observations};
