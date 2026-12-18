// U706-U708. Ideal guard race. Times are integer ns.
// Run with Node as "node relative.cjs".
"use strict";
const check = (ok, msg) => { if (!ok) throw Error(msg); };
function race(aPeriod, bPeriod, edges, delay, anchor, mode) {
    const counts=[0,0,0]; // permission first, same time, guard first
    for (let a=1; a<=aPeriod; a++) for (let b=1; b<=bPeriod; b++) {
        const dis=a+(edges-1)*aPeriod;
        const mask=b+(edges-1)*bPeriod;
        const grant=mode==="both" ? Math.max(dis,mask) :
            mode==="mask_bypassed" ? dis : mask;
        const loss=anchor==="grant" ? grant-500 :
            anchor==="approval" ? -500 : anchor;
        const observed=loss+delay;
        counts[grant<observed ? 0 : grant===observed ? 1 : 2]++;
    }
    return counts;
}
const delays=[490,500,510,750,900,1100,1300];
let trials=0;
for (const [a,b] of [[250,263],[182,182]]) {
    for (const n of [2,4,5,6,12]) {
        for (const mode of ["both","dis_bypassed","mask_bypassed"]) {
            for (const d of delays) {
                const r=race(a,b,n,d,"grant",mode);
                const index=d>500 ? 0 : d===500 ? 1 : 2;
                check(r[index]===a*b,"grant-relative result");
                trials+=a*b;
            }
        }
    }
}
console.log("grant-relative phase cases",trials);
// Fixed wall-clock loss independent of phase. Five edges on nominal clocks.
// A's fifth edge = 1000+a, B's = 1052+b, guard at 1210 ns.
const wall=race(250,263,5,510,700,"both");
check(wall[0]===209*157 && wall[1]===210*158-209*157,"wall control");
console.log("fixed +700 ns loss at 510 ns delay",...wall);
for (const n of [4,5,6]) {
    const fixed=race(182,182,n,1300,"approval","both");
    const moved=race(182,182,n,1300,"grant","both");
    check(fixed[0]===(n===4 ? 33124 : n===5 ? 5041 : 0),"fixed reference");
    console.log("edges",n,"approval-relative",...fixed,"grant-relative",...moved);
}
// Conditional ideal limits. The model requires strict ordering on both ends.
const feasible=[];
for (let n=1; n<=15; n++) {
    const early=(n-1)*165-800;
    const late=10000-n*762;
    if (Math.min(early,late)>0) feasible.push(n);
}
check(feasible.join()==="6,7,8,9,10,11,12,13","edge interval");
console.log("fixed loss at -500 ns, 1300 ns transport, full 10 us",...feasible);
