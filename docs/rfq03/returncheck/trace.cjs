// Host-only, 3 V nominal line. No GPIO or device access.
'use strict';
const assert=require('node:assert/strict');
const {offsets,valid}=require('../risecheck/timing.cjs');
const step=.05, ticks=20, zero=2000*ticks;
assert(['single','parallel'].includes(process.argv[2]));
const parallel=process.argv[2]==='parallel';
const serial=1910, shunt=49.9, end=330000;
const slots=[320,520,900,1300,...Array.from({length:20},(_,i)=>1800+10*i)];
const released=t=>t!==520 && t!==1300;
const tests={
    intact: [], held: [], force232:[[1778.5,3],[2010.5,0]],
    five:Array.from({length:5},(_,k)=>[[1784.5+45*k,3],[1786.5+45*k,0]]).flat(),
    six:Array.from({length:6},(_,k)=>[[1788.5+40*k,3],[1790.5+40*k,0]]).flat(),
    U652:[[1708.5,1.5],[1738.5,3],[2008.5,0]],
    U655:[[1590,1.5],[1646,3],[2040,0]],
    broken:[], shorted:[], noEnd:[], stuckOn:[], cancellation:[], contactOpen:[]
};
if(parallel)Object.assign(tests,{
    oneAndForce:tests.U655, commonDrive:[], lossAt1999:[], sharedBreak:[],
});
// Effective resistance and offset seen by the wire. The parallel resistor
// spans the contact, including its modeled offset. Return node idealized.
function branch(closed,kind,final) {
    const sense=(kind==='shorted'?0:shunt);
    if(kind==='broken' && final)return {r:Infinity,bias:0,sense};
    const eol=kind==='noEnd'?Infinity:end;
    if(parallel){
        // One unqualified release with a single open still leaves one
        // normally closed path. A common command fault opens both.
        let count=closed?2:0;
        if(final && (kind==='contactOpen'||kind==='oneAndForce'))count=1;
        if(final && (kind==='commonDrive'||kind==='sharedBreak'))count=0;
        const active=count/(3900+1);
        const r=1/(active+1/eol);
        return {r:r+sense,bias:active===0?0:.1*active*r,sense};
    }
    const resistance=closed?1/(1+1/eol):eol;  // U619 switch on-resistance 1 ohm
    return {r:serial+sense+resistance,bias:closed?.1*resistance:0,sense};
}
function advance(pf,permit,branch,drive) {
    const g=1/10100, x=1/12830.4, y=1/39000, s=1/branch.r;
    const force=drive?1000:1e-14;
    const a=x+y+s+force+g, d=g+1/1.01e6, det=a*d-g*g;
    const cw=.004, cp=pf*1e-6;
    const iw=3*x+drive*force+permit*y+branch.bias*s+1e-6, ip=50e-9;
    const w=(d*iw+g*ip)/det, p=(g*iw+a*ip)/det;
    const sum=a/cw+d/cp, prod=det/(cw*cp);
    const fast=(sum+Math.sqrt(sum*sum-4*prod))/2, slow=prod/fast;
    const base=Math.exp(-step*fast);
    const k=(Math.exp(-step*slow)-base)/(fast-slow);
    const ww=base+k*(fast-a/cw), wp=k*g/cw;
    const pp=base+k*(fast-d/cp), pw=k*g/cp;
    return {w,p,update(v) {
        const dw=v.w-w, dp=v.p-p;
        v.w=w+ww*dw+wp*dp;
        v.p=p+pw*dw+pp*dp;
    }};
}
function simulate(pf,kind) {
    const edges=offsets.slice(0,5).map(t=>(t+130)*ticks);
    const forces=tests[kind].map(([t,v])=>[t*ticks,v]);
    let closed=true, actual=branch(true,kind,false), permit=0, drive=0;
    let model=advance(pf,permit,actual,drive);
    const v={w:model.w,p:model.p};
    const pin=new Float64Array(2*zero+1), rows=[];
    let peak=0, atDecision;
    for(let i=0;i<pin.length;i++){
        const t=i-zero;
        const last=t>=1590*ticks;
        const lost=kind==='lossAt1999' && t===1999.5*ticks;
        if(lost || t===50*ticks || edges[0]===t || forces[0]?.[0]===t){
            if(t===50*ticks)permit=3;
            if(edges[0]===t){
                edges.shift();
                closed=!closed;
                if(last && !['intact','contactOpen','shorted','noEnd','lossAt1999'].includes(kind))closed=true;
                if(kind==='stuckOn')closed=true;
            }
            if(lost)closed=true;
            if(forces[0]?.[0]===t)drive=forces.shift()[1];
            actual=branch(closed,kind,last);
            // Disturbance injects precisely I_closed(W)-I_open(W) into
            // the wire, restoring the intact trajectory at both voltages.
            const effective=last && kind==='cancellation'?branch(false,kind,true):actual;
            model=advance(pf,permit,effective,drive);
        }
        if(kind==='cancellation' && last){
            const inject=(v.w-actual.bias)/actual.r-v.w/branch(false,kind,true).r;
            assert(inject>0);
            peak=Math.max(peak,inject);
        }
        pin[i]=v.p;
        if(i%200===0 && slots.includes(t/ticks))rows.push({
            us:t/ticks,wire:v.w,uv:1e6*actual.sense*(v.w-actual.bias)/actual.r,coherent:true
        });
        if(t===zero)atDecision=1e6*actual.sense*(v.w-actual.bias)/actual.r;
        model.update(v);
    }
    assert(!edges.length && rows.length===slots.length && pin.every(x=>x>=0 && x<3.05));
    return {pin,rows,peak,atDecision};
}

// Nominal readings plus bounded errors. A missing, nonfinite, mismatched
// or out-of-sequence pair invalidates the trial. This is additional evidence.
function qualifies(rows) {
    return Array.isArray(rows) && rows.length===slots.length && slots.every((us,i)=>{
        const r=rows[i];
        if(!r || typeof r!=='object')return false;
        if(r.us!==us || r.coherent!==true || !Number.isFinite(r.wire) || !Number.isFinite(r.uv))return false;
        if(released(r.us))return r.wire>=1.8 && r.uv>=150 && r.uv<=1000;
        return r.uv>=2000;
    });
}
function edges(pin,level,interval) {
    let high=false;
    const e=[];
    for(let i=0;i<pin.length;i+=interval) {
        if((pin[i]>=level)!==high){
            high=!high;
            e.push((i-zero)/ticks);
        }
    }
    return e;
}
function compare(pin) {
    let timed=0,narrow=0,paired=0;
    for(let k=0;k<=100;k++){
        const threshold=.75+.015*k;
        const e=edges(pin,threshold,200);
        if(e.length!==5 || !valid(e) || edges(pin,threshold,1).length!==5)continue;
        timed++;
        if(e[4]-e[2]>=910 && e[4]-e[2]<=950)narrow++;
    }
    for(const lo of [.24,.25,.26])for(const hi of [.74,.75,.76]){
        const l=edges(pin,3*lo,1), h=edges(pin,3*hi,1);
        if(l.length!==5 || h.length!==5)continue;
        const durations=[0,2,4].map(i=>h[i]-l[i]);
        if(durations.every(t=>t>=19) && Math.abs(durations[1]-durations[2])<=4.154)paired++;
    }
    return [timed,narrow,paired];
}
function bounds(rows,pass) {
    // Exercise both directions independently at every sample, as well
    // as the combinations most favorable to an erroneous acceptance.
    for(const w of [-.06,.06])for(const v of [-100,100])
        assert.equal(qualifies(rows.map(r=>({...r,wire:r.wire+w,uv:r.uv+v}))),pass);
    for(const r of rows){
        if(released(r.us) && (r.wire+.06<1.8 || r.uv+100<150 || r.uv-100>1000))return assert(!pass);
        if(!released(r.us) && r.uv+100<2000)return assert(!pass);
    }
    assert(pass);
}
function controls(rows) {
    let n=0;
    for(let i=0;i<rows.length;i++){
        for(const patch of [{us:rows[i].us+1},{coherent:false},{wire:NaN},{uv:NaN},{uv:0},{uv:released(rows[i].us)?1001:1999}]){
            assert(!qualifies(rows.map((r,j)=>i===j?{...r,...patch}:r))); n++;
        }
        assert(!qualifies(rows.filter((r,j)=>i!==j)));n++;
    }
    const sparse=rows.slice();
    delete sparse[10];
    assert(!qualifies(sparse) && !qualifies(rows.concat(rows[0])) && !qualifies(null));
    assert.equal(n,168);
}
console.log(parallel?'Two 3900 ohm normally closed branches':'One 1910 ohm branch');
console.log('pF\tinput\ttimed_counted\tspan\tpaired\treturn\tfirst_final_uV');
for(const pf of [1052,1152]){
    const good=simulate(pf,'intact');
    controls(good.rows);
    for(const name of Object.keys(tests)){
        const {pin,rows,peak,atDecision}=simulate(pf,name);
        const outcome=compare(pin);
        const pass=name==='intact'||(!parallel && name==='contactOpen') ||
            ['commonDrive','sharedBreak','lossAt1999'].includes(name);
        assert.equal(qualifies(rows),pass);
        bounds(rows,pass);
        if(['commonDrive','sharedBreak'].includes(name)||(!parallel && name==='contactOpen')||
           name==='cancellation'||name==='intact'){
            assert.deepEqual(pin,good.pin);
            assert.deepEqual(outcome,[101,101,9]);
            if(name!=='cancellation')assert.deepEqual(rows,good.rows);
            if(name==='cancellation')assert(peak>.001 && peak<.002);
        }
        if(name==='lossAt1999'){
            assert.deepEqual(rows,good.rows);
            assert(pin.at(-1)<good.pin.at(-1));
            assert(atDecision>1100 && good.atDecision<900);
            assert.deepEqual(outcome,[101,101,9]);
        }
        console.log([pf,name,...outcome,Number(pass),rows[4].uv.toFixed(1)].join('\t'));
    }
}
console.log('342 timing, integrity and reading controls denied.');
if(parallel)console.log('Loss at 1999.5 us survives the last planned reading. At 2000 us the modeled shunt exceeds the HIGH limit.');
