// The runner appends this to a scratch copy of the U652 solver.
const waves=[];
let at,dwell;
for(const [stimulus,launch,delay,duration] of [
    ['intact',1708.5,30,300],['U652',1708.5,30,300],['retimed',1590,56,450]
]) {
    at=launch;
    dwell=delay;
    let count=0,low=Infinity,high=-Infinity,matching=0;
    for(const pf of [1052,1152]){
        const x=simulate(pf,stimulus==='intact'?'true':'shaped',[[(at-1788.5),duration]],false);
        for(let k=0;k<=100;k++) {
            const level=.750+.015*k;
            const edge=sampled(x,level), fine=track(x,level);
            assert(valid(edge) && edge.length===5 && fine.length===5);
            low=Math.min(low,edge[4]-edge[2]);
            high=Math.max(high,edge[4]-edge[2]);
            waves.push(edge.join(' '));
        }
        for(const a of [.24,.25,.26])for(const b of [.74,.75,.76]) {
            const l=track(x,3*a),h=track(x,3*b);
            assert(l.length===5 && h.length===5);
            const widths=[0,2,4].map(j=>h[j]-l[j]);
            assert(widths.every(w=>w>=19));
            count++;
            if(Math.abs(widths[1]-widths[2])<=4.154)matching++;
        }
    }
    assert.equal(count,18);
    assert.equal(matching,stimulus==='U652'?0:18);
    console.log(stimulus+' tick span '+low+'..'+high+' us, '+matching+'/18 matching rise durations.');
}
fs.writeFileSync('edges.txt',waves.join('\n')+'\n');
// The trial requires a stable physical line. Quantify why independent
// changing delays from the prior, wider contract cannot use this patch.
for(const [flight,budget] of [[0,180],[30,184]]) {
    let accepted=0, rejected=0;
    for(let t=0;t<=100;t++)for(let rate=99;rate<=101;rate++)
        for(let bits=0;bits<4;bits++) {
            const tick=(offset,i)=>10*Math.ceil((100*(t+flight+(bits>>i&1)*budget)+offset*rate)/1000);
            const span=tick(1460,1)-tick(530,0);
            // Four other edge delays do not enter this interval.
            const multiplicity=16*(1+Math.min(t,100-t));
            if(span<910 || span>950)rejected+=multiplicity;
            else accepted+=multiplicity;
        }
    assert.equal(accepted+rejected,499392);
    assert.equal(rejected,249696);
    console.log('Independent '+budget+' us rise-delay profile: '+rejected+' of 499392 would fail the extra gate.');
}
