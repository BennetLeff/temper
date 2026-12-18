// U699-U705. Standalone calculation, no hardware outputs.
// Run with Node as "node widths.cjs". Durations are ns and voltages are V.
"use strict";
function check(ok, message) {
    if (!ok) throw Error(message);
}
const levels = [
    {name: "HIGH", limit: 65, other: 100, minV: .24, maxV: .26, normal: 100},
    {name: "LOW", limit: 100, other: 65, minV: .35, maxV: .37, normal: 150}
];
const error = 2;        // Illustrative error in each effective interval
const floor = .030;     // Upper bound on the discharge asymptote
const chargeMin = 940.5, chargeMax = 1060.5, drainMax = 10.5;
const cross = (tau, start, threshold) => tau * Math.log((3 - start) / (3 - threshold));
for (const level of levels) {
    const tail = floor + (3-floor)*Math.exp(-(level.other-error)/drainMax);
    check(tail < .038,"residual budget");
    const earliest = cross(chargeMin, tail, level.minV) - error;
    const latest = cross(chargeMax, 0, level.maxV) + error;
    check(earliest > level.limit, "induction fails on "+level.name);
    check(latest < level.normal, "nominal refused on "+level.name);
    console.log(level.name, "max start", tail.toFixed(6),
                "min width", earliest.toFixed(3), "sufficient", latest.toFixed(3));
}

// Independent state recurrence. Begin at a rising edge after a long LOW.
// During either level charge its own node and drain the opposite one.
// Test the completed interval before consuming the terminating edge.
function periodTest(r, c, vh, vl, add, sub, high, low, cycles, ceiling=3) {
    const tau = r*c/1000;
    const ground = 30/(r+10);
    const bleed = tau*10/(r+10);
    const age = [ground,3];
    for (let cycle=0; cycle<cycles; cycle++) {
        for (let i=0; i<2; i++) {
            const width = i ? low : high, j = 1-i;
            age[i] = 3 - (3-age[i])*Math.exp(-Math.max(0,width+add)/tau);
            age[j] = ground + (age[j]-ground)*Math.exp(-Math.max(0,width+sub)/bleed);
            if (age[i] < (i ? vl : vh) || age[i] >= ceiling) return false;
        }
    }
    return true;
}

let normal = 0, short = 0, long = 0;
for (const r of [990,1010]) for (const c of [950,1050])
for (const vh of [.24,.26]) for (const vl of [.35,.37])
for (const ceiling of [.8,.9])
for (const add of [-2,2]) for (const sub of [-2,2]) {
    check(30/(r+10) <= floor && r*c/1000*10/(r+10) <= drainMax, "bleed");
    check(r*c/1000>=chargeMin && r*c/1000<=chargeMax,"charge");
    const accept = (hi,lo) => periodTest(r,c,vh,vl,add,sub,hi,lo,8,ceiling);
    for (const low of [150,163]) {
        check(accept(100,low),"nominal control");
        normal++;
    }
    for (const [hi,lo] of [[400,150],[100,400],[1050,1050]]) {
        check(!accept(hi,lo),"excessive level duration");
        long++;
    }
    for (let high=1; high<125; high++) {
        check(!accept(high,125-high),"125 ns admission");
        short++;
    }
}
console.log("nominal accepted",normal,"125 ns rejected",short,"long rejected",long);
check(periodTest(990,950,.24,.35,0,0,72,110,16,.80),"lost fast witness");

const minPeriod = levels[0].limit+levels[1].limit;
const withdrawal = 1100-500;
function phases(periodA, periodB, edges, guard=withdrawal) {
    let early = 0, ties = 0, latest = 0;
    for (let a=1; a<=periodA; a++) for (let b=1; b<=periodB; b++) {
        const ready = Math.max(a+(edges-1)*periodA,b+(edges-1)*periodB);
        if (ready<guard) early++;
        if (ready===guard) ties++;
        latest = Math.max(latest,ready);
    }
    return [early,ties,latest];
}
const four = phases(182,182,4);
const five = phases(182,182,5);
const nominal = phases(250,263,5);
check(four[0]===53*53 && four[1]===54*54-53*53,"four-edge witness");
check(five[0]===0 && five[1]===0 && nominal[2]===1315,"five-edge check");
check(4*minPeriod > withdrawal,"insufficient hold");
console.log("182 ns at four edges",...four);
console.log("182 ns at five edges",...five);
console.log("nominal at five edges",...nominal);
console.log("individual path lower bound",4*minPeriod,
            "modeled guard margin",4*minPeriod-withdrawal);

// A slower clock can miss the deadline even when five edges cure the
// early case. Keep the maximum-duration trip active between edges.
check(periodTest(1010,1050,.26,.37,0,0,1050,1050,16,1.92),"lost late witness");
const deadline = 10000;
const lateAt = 1800 + 4*(1050+1050);
check(lateAt >= deadline,"late control");
const earliestCut = cross(chargeMin,.038,.80) - error;
const latestCut = cross(chargeMax,0,.90) + error;
check(earliestCut > 163 && latestCut < 381,"upper bounds");
check(4*(65+100) > withdrawal && 5*(381+381)<deadline,"empty budget");
console.log("old ceiling, five edges",lateAt);
console.log("upper corner times",earliestCut.toFixed(3),latestCut.toFixed(3));
console.log("readiness upper bound",5*762,"unallocated time",deadline-5*762);

// Hold period fixed and move guard delivery to +800 ns.
const later = phases(182,182,5,1300-500);
check(later[0]===71*71 && later[1]===72*72-71*71,"late withdrawal witness");
console.log("182 ns, five edges, 1300 ns guard delay",...later);
