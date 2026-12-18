// Offline timing requirements. Microseconds unless multiplied by 100.
'use strict';
const assert = require('node:assert/strict');
const offsets = [0,330,530,960,1460,2060];
const gates = [[10,320],[330,520],[530,850],[960,1160],[1450,1790],[2040,2270]];
const widths = [[270,520],[140,390],[140,390],[240,490],[440,690],[410,660]];
const prior = [0,600,1010,1340,1540,2140,2550,2880];
const oldGates = [[10,320],[600,790],[1000,1340],[1330,1540],[1530,1870],
                  [2120,2350],[2530,2890],[2860,3100]];
const oldWidths = [[140,390],[410,660],[350,600],[140,390]];
const within = (t,[a,b]) => a<=t && t<=b;
const down = n => 10*Math.floor(n/1000);
const up = n => 10*Math.ceil(n/1000);
const band = (t,a,b) => [down(99*t-100*a),up(101*t+100*b)];
const latest = (t,d) => up(101*t+100*(130+d));
const rises = t => band(t,184,184);

function search() {
    const pairs = [];
    const fits = ([lo,hi]) => lo>=140 && hi<=690;
    for(let h=10;h<=690;h+=10) for(let l=10;l<=690;l+=10) {
        if(fits(band(h,184,54)) && fits(band(l,54,184))) pairs.push([h,l]);
    }
    let earliest=Infinity;
    const valid=[];
    for(const [a,b] of pairs) for(const [c,d] of pairs) {
        const x=rises(a+b), y=rises(c+d);
        if(x[1]>=y[0] && y[1]>=x[0]) continue;
        const last=latest(a+b+c+d,184);
        earliest=Math.min(earliest,last);
        if(last<=1790) valid.push([a,b,c,d]);
    }
    const distinct=valid.filter(([a,b,c])=>latest(a+b+c,54)<1170);
    assert.equal(earliest,1790);
    assert.equal(valid.length,40);
    assert.deepEqual(distinct,[[330,200,430,500]]);
    const [a,b,c,d]=distinct[0], p=a+b+c+d;
    const tails=pairs.filter(([h,l])=>h+l===c+d && 99*(p+h)>200900 && band(h,184,54)[1]<=660);
    assert(99*(p+a)<=200900);
    assert.deepEqual(tails,[[570,360],[580,350],[590,340],[600,330]]);
    const [h,l]=tails.at(-1);
    assert.deepEqual([0,a,a+b,p-d,p,p+h],offsets);
    offsets.forEach((t,i)=>{
        assert.deepEqual(gates[i],[i?up(99*t):10,latest(t,i%2?54:184)]);
        const w=[l,a,b,c,d,h][i];
        assert.deepEqual(widths[i],i%2?band(w,184,54):band(w,54,184));
    });
    assert.deepEqual(band(b+c,54,54),[560,700]);
    assert.deepEqual(rises(a+b),[340,720]);
    assert.deepEqual(rises(c+d),[730,1130]);
    assert((1160+54)*99+(700+10+54)*101<2000*99);
    console.log('40 earliest prefixes, 1 before all four previous fall gates, 4 tails. Cycle 2390 us.');
}

// Evaluate edge timing only. Assume complete samples, correct idle and
// PERMIT, no transport faults and an initially LOW input.
function valid(e, old=false, fallGate=true) {
    const times=old?oldGates:gates, span=old?oldWidths:widths;
    if(e.length<5 || e[4]>2000 || (e.length>5 && e[5]<=2000)) return false;
    for(let i=0;i<e.length;i++) {
        if(!Number.isSafeInteger(e[i]) || e[i]%10) return false;
        if(i<times.length && !within(e[i],times[i])) return false;
        if(i>0 && !within(e[i]-e[i-1],span[i%span.length])) return false;
        if(!old && i===3 && fallGate && !within(e[i]-e[i-2],[560,700])) return false;
        if(i>=2 && i%2===0) {
            const range=old ? (i%4===2?[810,1210]:[340,720]) : (i%6===2?[340,720]:[730,1130]);
            if(!within(e[i]-e[i-2],range)) return false;
        }
    }
    return true;
}

function sweep() {
    const other=[[0,350,550,1510,1710],[0,350,550,1180,1680],[0,580,1070,1400,1600],prior.slice(0,5)];
    const earliest=[1490,1170,1390,1330];
    for(const [common,extra] of [[0,0],[30,4]]) {
        let matched=0, delayed=0;
        for(let s=0;s<=100;s++) for(let r=99;r<=101;r++) for(let bits=0;bits<256;bits++) {
            const times=(t,i)=>{
                const delay=(bits>>i)&1 ? (i%2?50:180)+extra : 0;
                return Math.max(10,up(r*t+100*(s+common+delay)));
            };
            // Both launch delays are 0..50. Each split has PERMIT by
            // 50 and by the first observed rise. Only the sum matters.
            const weight=1+Math.min(s,100-s);
            const late=prior.map(times);
            assert(valid(late,true) && late[5]<=2350 && late[6]>2350 && late[6]+130<late[7]);
            delayed+=weight;
            if(bits>=64)continue;
            const e=offsets.map(times);
            assert(valid(e) && e[3]<Math.min(...earliest));
            for(const t of other)assert(!valid(t.map(times)));
            matched+=weight;
        }
        assert.equal(matched,499392);
        assert.equal(delayed,1997568);
        console.log(matched+' matched through fall 3, '+delayed+' delayed through fall 4 at '+common+' us flight.');
    }
    // A further 1 us can miss rise 2 even when the other edges are early.
    const edge=offsets.map((t,i)=>up(101*t+100*(131+(i===2?184:0))));
    assert(edge[2]===860 && !valid(edge));
}

function aliases() {
    const delayed=[80,50,0,0,0,50].map((d,i)=>800*Math.floor(i/2)+360*(i%2)+d);
    const first=delayed.slice(0,5);
    assert(valid(first,false,false) && delayed[5]===2010 && !valid(first));
    const r=[21,1,144,1,1,144,144,101,1,1,1,144], f=[48,1,1,48,1,1,1,48,48,48,1,1];
    const events=[];
    for(let i=0;i<12;i++) {
        assert(within(r[i],[0,180]) && within(f[i],[0,50]));
        events.push(200*i+8+r[i],200*i+158+f[i]);
    }
    const sampled=[];
    let idx=0, firstLost=0;
    for(let t=10;t<=2400;t+=10) {
        let n=0;
        while(idx<events.length && events[idx]<=t){
            assert(events[idx]>t-10 && (!idx || events[idx]>events[idx-1]));
            idx++; n++;
        }
        if(n>1 && !firstLost) firstLost=t;
        if(n%2) sampled.push(t);
    }
    assert(idx===24 && firstLost===210);
    assert.deepEqual(sampled,[30,360,610,960,1510,2160]);
    const train=[];
    for(let k=0;k<1024;k++)for(const t of sampled)train.push(2400*k+t);
    assert(valid(train));
    console.log('800 us source rejected by fall spacing. 200 us source aliases for 1024 blocks. First hidden pair by '+firstLost+' us.');
}

if(require.main===module) {
    search();
    sweep();
    aliases();
}
module.exports={offsets,prior,valid};
