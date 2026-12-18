// Independent transients using U566 component and load corners. Times in us.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const previous=fs.readFileSync(__dirname+'/../j16limit/results.tsv','utf8').trim().split('\n').slice(1,13);
assert.equal(previous.length,12);

function response(v,sections,bridge,mask,pf,probe,line,low) {
    const sign=k=>(mask>>k)&1?1:-1;
    const tol=k=>1+.01*sign(k);
    const up=1/(3240*sections*tol(0)), g=1/(10000*tol(1));
    const d=g+1/(1e6*tol(2))+1/(1e6*probe);
    const sink=low?1/(1960*tol(4)+(mask&32?50:0)):0;
    const a=g+up+sink+1/bridge, det=a*d-g*g;
    const cp=(1002+50*sign(3)+pf)*1e-6, cw=line*1e-6;
    const iw=low ? v*up+v/bridge+.1*sink+1e-6 :
        (v-.12)*up+(v===3?2.4:v-.12)/bridge-1e-6;
    const ip=low?50e-9:-50e-9;
    const dc=(g*iw+a*ip)/det;
    const start=low?v+.05:0;
    const slope=(ip+(g-d)*start)/cp;
    const sum=a/cw+d/cp, prod=det/(cw*cp);
    const fast=.5*(sum+Math.sqrt(sum*sum-4*prod)), slow=prod/fast;
    const u=(slope+fast*(start-dc))/(fast-slow);
    const z=start-dc-u;
    return t=>(dc+u*Math.exp(-slow*t)+z*Math.exp(-fast*t))/v;
}

// The two real poles give at most one interior extremum. Initial and final
// values straddle each threshold. Only refine a new limiting crossing.
function maximum(pin,level,low,best) {
    const reached=t=>low ? pin(t)<=level : pin(t)>=level;
    if(reached(best))return best;
    let lo=best, hi=300;
    assert(reached(hi));
    for(let i=0;i<40;i++){
        const mid=.5*(lo+hi);
        if(reached(mid))hi=mid;else lo=mid;
    }
    return hi;
}
let count=0,slowRise=0,slowFall=0,loose=0,maxLow=0,minHigh=1;
console.log('added_pF\tprobe_Mohm\trise_76pct_us\tfall_24pct_us');
for(const pf of [0,15,50,100]) for(const probe of [Infinity,10,1]){
    const row=previous.find(s=>s.startsWith(pf+'\t'+(probe===Infinity?'inf':probe)+'\t')).split('\t');
    let standardRise=0,standardFall=0,rise=0,fall=0;
    for(let line=100;line<=4000;line+=100)
        for(const v of [3,3.135,3.3,3.465,3.6]) for(const sections of [4,5])
            for(const bridge of [1e12,47000,39000]) for(let mask=0;mask<64;mask++) {
                const high=response(v,sections,bridge,mask,pf,probe,line,false);
                const low=response(v,sections,bridge,mask,pf,probe,line,true);
                rise=maximum(high,.76,false,rise);
                fall=maximum(low,.24,true,fall);
                loose=maximum(low,.23,true,loose);
                maxLow=Math.max(maxLow,low(53));
                minHigh=Math.min(minHigh,high(183));
                if(line===4000) {
                    standardRise=maximum(high,.75,false,standardRise);
                    standardFall=maximum(low,.25,true,standardFall);
                }
                count++;
            }
    assert(Math.abs(standardRise-Number(row[6]))<.000001 && Math.abs(standardFall-Number(row[7]))<.000001);
    slowRise=Math.max(slowRise,rise);
    slowFall=Math.max(slowFall,fall);
    console.log([pf,probe,rise.toFixed(6),fall.toFixed(6)].join('\t'));
}
assert.equal(count,921600);
assert(slowRise<183 && slowFall<53 && loose>54);
assert(maxLow>.23 && maxLow<.24 && minHigh>.76);
console.log(count+' paired corners. All 24 earlier 4 nF boundary times reproduced within 1 ps.');
console.log('Remaining time after 1 us timestamp allowance: '+(183-slowRise).toFixed(6)+' us rising, '+(53-slowFall).toFixed(6)+' us falling.');
console.log('After 53 us LOW max '+maxLow.toFixed(7)+' rail. After 183 us HIGH min '+minHigh.toFixed(7)+' rail.');
console.log('At 23% of supply the slowest fall takes '+loose.toFixed(6)+' us, exceeding 54 us before capture.');
