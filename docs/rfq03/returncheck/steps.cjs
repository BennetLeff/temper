// Isolated step responses. Include the remote parallel resistor and
// return shunt. Probe and line budgets must include any new sensing load.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
function trial(v,sections,bridge,m,pf,probe,line,closed,eol) {
    const tol=bit=>(m>>bit)&1?1.01:.99;
    const pull=1/(sections*3240*tol(0)), b=1/(10000*tol(1));
    const d=b+1/(1e6*tol(2))+1/(probe*1e6);
    const cp=(1002+(m&8?50:-50)+pf)*1e-6, cw=line*1e-6;
    const sw=closed?(m&32?50:0):Infinity;
    let r;
    if(eol==='parallel'){
        // Independent 1% resistance ends for maximum rise and fall time.
        // Includes both OFF leakages at 10 Mohm, each at the remote port.
        r=closed ? 49.9*1.01+1/(2/(3900*1.01+50)+1/333300) :
            49.9*.99+1/(2/1e7+1/326700);
    }else{
        r=eol===Infinity?1960*tol(4)+sw:
            (1910+49.9)*tol(4)+1/(1/sw+1/(eol*(closed?1.01:.99)));
    }
    const g=1/r;
    const a=pull+b+1/bridge+g;
    const permit=closed?v:(v===3?2.4:v-.12);
    const iw=(closed?v:v-.12)*pull+permit/bridge+(closed?.1*g+1e-6:-1e-6);
    const ip=closed?50e-9:-50e-9;
    const det=a*d-b*b, sum=a/cw+d/cp, product=det/(cw*cp);
    const fast=.5*(sum+Math.sqrt(sum*sum-4*product)), slow=product/fast;
    const eqP=(ip*a+iw*b)/det, eqW=(iw*d+ip*b)/det;
    const init=closed?v+.05:0;
    const wp=(eq,derivative)=>{
        const u=(derivative+fast*(init-eq))/(fast-slow);
        const z=init-eq-u;
        return t=>(eq+u*Math.exp(-slow*t)+z*Math.exp(-fast*t))/v;
    };
    const pin=wp(eqP,(ip+(b-d)*init)/cp);
    const wire=wp(eqW,(iw+(b-a)*init)/cw);
    return {pin,wire};
}
function later(f,closed,t){
    const before=x=>closed ? f(x)>.24 : f(x)<.76;
    if(!before(t))return t;
    let hi=400;
    assert(!before(hi));
    for(let k=0;k<40;k++) {
        const mid=(t+hi)*.5;
        if(before(mid))t=mid;else hi=mid;
    }
    return hi;
}
function sweep(eol) {
    let rise=0, fall=0, minWire=Infinity, failed=0, tests=0;
    for(const pf of [0,15,50,100])for(const probe of [Infinity,10,1])
        for(let line=100;line<=4000;line+=100)
            for(const v of [3,3.135,3.3,3.465,3.6])for(const sections of [4,5])
                for(const bridge of [1e12,47000,39000])for(let m=0;m<(eol==='parallel'?16:64);m++){
                    const up=trial(v,sections,bridge,m,pf,probe,line,false,eol);
                    const down=trial(v,sections,bridge,m,pf,probe,line,true,eol);
                    rise=later(up.pin,false,rise);
                    fall=later(down.pin,true,fall);
                    // Worst-case voltage actually delivered to the shunt
                    // is checked by an independent scalar bound in budget.cjs.
                    minWire=Math.min(minWire,up.wire(183));
                    if(up.pin(183)<.76 || down.pin(53)>.24)failed++;
                    tests++;
                }
    assert.equal(tests,eol==='parallel'?230400:921600);
    console.log([eol,tests,rise.toFixed(6),fall.toFixed(6),minWire.toFixed(7),failed].join('\t'));
    return {rise,fall,minWire,failed};
}
console.log('remote_parallel_ohm\tsteps_each\trise_us\tfall_us\twire_min_at_183_fraction\tfail_183_or_53');
const old=sweep(Infinity);
const oldRows=fs.readFileSync(__dirname+'/../risecheck/results.txt','utf8').split('\n')
    .filter(line=>/^\d+\t(1|10|Infinity)\t/.test(line)).map(line=>line.split('\t'));
assert.equal(oldRows.length,12);
assert(Math.abs(old.rise-Math.max(...oldRows.map(a=>Number(a[2]))))<1e-6);
assert(Math.abs(old.fall-Math.max(...oldRows.map(a=>Number(a[3]))))<1e-6);
const heavier=sweep(240000);
const candidate=sweep(330000);
assert(heavier.failed>0 && heavier.rise>183);
assert(!candidate.failed && candidate.rise<183 && candidate.fall<53 && candidate.minWire>.76);
const parallel=sweep('parallel');
assert(!parallel.failed && parallel.rise<183 && parallel.fall<53 && parallel.minWire>.76);
