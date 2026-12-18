// Independent linear solution of pulseguard/pulse.cir. Instantaneous
// switches at the ends of the 1 ns ramps. Times in microseconds.
'use strict';
const assert=require('node:assert/strict');
const fs=require('node:fs');
const {offsets,prior,valid}=require('./timing.cjs');
const dt=1/20, stride=200, command=40000, end=80000;

function advance(pf,permit,closed,forced,drive=3) {
    const g=1/10100, x=1/12830.4, y=1/39000, s=closed?1/2029.6:1e-14;
    const force=forced?1000:1e-14, a=x+y+s+force+g, d=g+1/1.01e6;
    const cw=.004, cp=pf*1e-6, det=a*d-g*g;
    const iw=3*x+drive*force+permit*y+.1*s+1e-6, ip=50e-9;
    const w=(d*iw+g*ip)/det, p=(g*iw+a*ip)/det;
    const sum=a/cw+d/cp, prod=det/(cw*cp);
    const fast=(sum+Math.sqrt(sum*sum-4*prod))/2, slow=prod/fast;
    const base=Math.exp(-dt*fast);
    const k=(Math.exp(-dt*slow)-base)/(fast-slow);
    const ww=base+k*(fast-a/cw), wp=k*g/cw;
    const pp=base+k*(fast-d/cp), pw=k*g/cp;
    return {w,p,step(v) {
        const dw=v.w-w, dp=v.p-p;
        v.w=w+ww*dw+wp*dp;
        v.p=p+pw*dw+pp*dp;
    }};
}

const burst=(n,gap,shift=0)=>Array.from({length:n},(_,i)=>[shift+i*gap,2]);
const original={
    missing:[], true:[],
    ...Object.fromEntries([2,22,40,72,82,100,120,132].map(w=>['single'+w,[[0,w]]])),
    earlier132:[[-10,132]],two:burst(2,40),three:burst(3,40),four:burst(4,40),
    three50:burst(3,50)
};
const extra={single152:[[0,152]],long232:[[-10,232]],five:burst(5,40),five45:burst(5,45,-4),six:burst(6,40)};
function simulate(pf,name,pulses,old) {
    const edges=(old?prior:offsets).slice(0,name==='true'?(old?8:5):4).map(t=>(t+130)*20);
    const force=[];
    for(const [delta,duration] of pulses) {
        const start=(old?1868.5:1788.5)+delta;
        force.push(20*start,20*(start+duration));
    }
    let closed=true, forced=false, permit=0;
    let model=advance(pf,permit,closed,forced);
    const v={w:model.w,p:model.p};
    const path=new Float64Array(old?102001:end+1);
    for(let i=0;i<path.length;i++){
        path[i]=v.p;
        const time=i-command;
        const shaped=name==='shaped' && time===(1708.5+30)*20;
        if(shaped || time===1000 || edges[0]===time || force[0]===time) {
            if(time===1000) permit=3;
            if(edges[0]===time) {closed=!closed; edges.shift();}
            if(force[0]===time) {forced=!forced; force.shift();}
            const drive=name==='shaped' && time<(1708.5+30)*20 ? 1.5 : 3;
            model=advance(pf,permit,closed,forced,drive);
        }
        model.step(v);
    }
    assert(!edges.length && force.length<2 && path.every(x=>x>=0 && x<3.05));
    return path;
}

function sampled(path,level) {
    let high=false;
    const e=[];
    for(let i=0;i<path.length;i+=stride) {
        if((path[i]>=level)!==high) { high=!high; e.push((i-command)/20); }
    }
    return e;
}
function track(path,level) {
    let high=false;
    const edges=[];
    for(let i=0;i<=end;i++){
        if((path[i]>=level)!==high) {
            high=!high;
            edges.push((i-command)*dt);
        }
    }
    return edges;
}
function classify(path,old) {
    const out={admit:0,unique:0,six:0,eight:0};
    for(let k=0;k<=100;k++) {
        const threshold=.75+.015*k;
        const e=sampled(path,threshold), before=e.filter(t=>t<=2000);
        if(!valid(before,old))continue;
        out.admit++;
        // Each change visible on the coarse grid consumes at least one
        // fine-grid crossing. Any additional crossings invalidate the frame.
        const n=track(path,threshold).length;
        assert(n>=before.length);
        if(n===before.length)out.unique++;
        if(old && e.filter(t=>t<=2350).length===6 && valid(e.slice(0,6),true)) {
            out.six++;
            if(e.length>=8 && valid(e.slice(0,8),true))out.eight++;
        }
    }
    return out;
}

// Proposed additional evidence. Constant supply, absolute comparator
// errors up to 0.01 rail, and 1 us error in each reported timestamp.
function limits() {
    const rail=3;
    const r=1/(1/(4*3240*.99)+1/39000);
    const tau=.000952*(r+9900);
    const top=1+(r*1e-6+(r+9900)*50e-9)/rail;
    const release=tau*Math.log((top-.26)/(top-.74));
    const g=1/10100+1/990000+1/1e6;
    const floor=(.99/10100-50e-9/rail)/g;
    const forced=.001152/g*Math.log((floor-.24)/(floor-.76));
    assert(release-2>17 && forced+2<17);
    console.log('25%-75% crossing envelope: release >= '+release.toFixed(5)+' us, maintained clamp <= '+forced.toFixed(5)+' us.');
}
function slew(path,lower,upper) {
    const a=track(path,3*lower), b=track(path,3*upper);
    if(a.length!==5 || b.length!==5)return null;
    let shortest=Infinity;
    for(let i=0;i<5;i+=2){
        if(b[i]<a[i] || (i<4 && (a[i+1]<b[i+1] || b[i+1]<=b[i])))return null;
        shortest=Math.min(shortest,b[i]-a[i]);
    }
    return shortest;
}

function compare() {
    const archived=fs.readFileSync(__dirname+'/../pulsetrain/results.txt','utf8').split('\n').slice(1,31);
    const expected=new Map(archived.map(s=>{const a=s.split('\t');return [a[0]+'/'+a[1],a];}));
    assert.equal(expected.size,30);
    const totals=[0,0,0,0,0,0], checks=[0,0,0,0];
    let min=Infinity, delta=0;
    for(const pf of [1052,1152]) for(const old of [true,false]) {
        const special=old?{paired:[[-198.5,600],[811.5,300]]}:{...extra,shaped:[[-80,300]]};
        for(const [name,pulses] of Object.entries({...original,...special})){
            const path=simulate(pf,name,pulses,old);
            const out=classify(path,old);
            const imitation=name==='shaped' || name==='paired';
            if(old && !imitation) {
                const baseline=expected.get(pf+'/'+name);
                assert.equal(out.admit,Number(baseline[2]));
                const low=Math.min(...Array.from({length:14},(_,i)=>path[77400+stride*i]));
                delta=Math.max(delta,Math.abs(path[end]-Number(baseline[6])),Math.abs(low-Number(baseline[5])));
                expected.delete(pf+'/'+name);
            }
            if(name==='true') {
                assert(out.admit===101 && out.unique===101);
                if(old)assert(out.six===101 && out.eight===101);
                totals[0]+=out.admit;
            } else if(imitation) {
                assert.equal(out.admit,101);
                if(old)assert.equal(out.eight,101);
                else assert.equal(out.unique,101);
            } else if(old){
                totals[1]+=out.admit;
                totals[2]+=out.six;
            } else if(Object.hasOwn(original,name)){
                totals[3]+=out.admit;
            } else {
                totals[4]+=out.admit;
                totals[5]+=out.unique;
            }
            if(imitation || (!old && out.admit))console.log([old?'U622':'U644',pf,name,out.admit,out.unique,old?out.eight:'-'].join('\t'));
            if(name==='paired')continue;
            for(const a of [.24,.25,.26]) for(const b of [.74,.75,.76]) {
                const t=slew(path,a,b);
                if(name==='true' || name==='shaped'){
                    assert(t!==null && t-2>=17);
                    if(name==='true') {checks[0]++;min=Math.min(min,t);}
                    else checks[3]++;
                } else {
                    assert(t===null || t+2<17);
                    checks[old?1:2]++;
                }
            }
        }
    }
    assert(!expected.size && delta<.001);
    assert.deepEqual(totals,[404,264,0,0,202,187]);
    assert.deepEqual(checks,[36,252,342,18]);
    console.log('30 archived admission counts matched. Largest difference at the decision or final-window minimum '+(delta*1e6).toFixed(1)+' uV.');
    console.log('264 old false admissions, 0 at the sixth edge, 0 on the revised schedule. Extended faults: 202 sampled, 187 counted.');
    console.log('Two thresholds: '+checks[0]+' intact, shortest rise '+min.toFixed(2)+' us. '+checks[1]+' prior and '+checks[2]+' new disturbance cases rejected.');
    console.log('Shaped forcing evades both checks in '+checks[3]+' comparator cases.');
}
limits();
console.log('format\tpF\tinput\tsampled\tcounted\teighth');
compare();
