// Standalone Node check.
const result = (() => {
// J4-A. Logic events settle before the next row. No propagation model.
// Input bits are request, raw fault, filtered fault, bus fault,
// power valid, oscillator level and timeout since last trigger.
function tick(s, bits) {
  const request = !!(bits & 1)
  const clean = !(bits & 14)
  const power = !!(bits & 16)
  const a = !!(bits & 32)
  const expired = !!(bits & 64)
  // U53 B is high. CLR release while A low is a trigger too.
  const trigger = clean && !a && (s.a || !s.clean)
  const alive = clean && (trigger || (s.alive && !expired))
  const clearReleased = alive && power
  const edge = request && !s.request
  const q = clearReleased && (s.q || edge)
  const permit = q && request
  return {request, clean, a, alive, q, permit, report:permit && request}
}
const initial = {request:false, clean:false, a:true, alive:false, q:false}
function check(ok) { if (!ok) throw Error('J4 model mismatch') }
let visited = 0, inhibited = 0, heldTrips = 0
function walk(s, depth) {
  if (!depth) return
  for (let word = 0; word < 128; ++word) {
    const t = tick(s, word)
    visited++
    if ((word & 14) || !(word & 16) || !t.alive) {
      check(!t.q && !t.permit && !t.report)
      inhibited++
    }
    if (s.request && !s.q && t.request) {
      check(!t.permit)
      heldTrips++
    }
    if (!(word & 1)) check(!t.permit && !t.report)
    if (t.permit && !s.permit) check(!s.request)
    walk(t,depth-1)
  }
}
walk(initial,3)
function run(...words) {
  let s=initial
  return words.map(w => { s=tick(s,w); return Number(s.permit) }).join('')
}
const traces = {
  tripHeld:run(48,16,17,19,49,17),
  newRequest:run(48,16,17,19,49,17,16,17),
  timeout:run(48,16,17,81,49,17),
  stuckLowOnClear:run(0,16,17,81),
  oneEdge:run(48,16,17,81),
  highOnPowerReturn:run(48,16,17,1,17)
}
check(JSON.stringify(traces) === JSON.stringify({
  tripHeld:'001000',newRequest:'00100001',timeout:'001000',
  stuckLowOnClear:'0010',oneEdge:'0010',highOnPowerReturn:'00100'
}))
const events={visited,inhibited,heldTrips,traces}

// Ideal counter for comparison with the J4-B flip-flops in edges.rs.
// Require two rising edges after clear before a fresh PERMIT request.
// Use the earlier tick function, replacing only its U54 clear condition.
function filter(s, bits) {
  const t=tick(s,bits)
  const valid=t.alive && !!(bits & 16)
  const readyBefore=(s.count===2)
  const count=valid ? Math.min(2,(s.count||0)+Number(!s.a&&t.a)) : 0
  const q=valid && (s.q || (t.request&&!s.request&&readyBefore))
  return {...t,count,q,permit:q&&t.request,report:q&&t.request}
}
let tested=0, original=0, revised=0
for (let pattern=0;pattern<256;pattern++) {
  for (let start=0;start<8;start++) {
    let b=initial, r=initial, rises=0, prev=true
    for (let j=0;j<8;j++) {
      const hi=!!(pattern & (1<<j))
      const input=16 + Number(j>=start) + (hi?32:0)
      b=tick(b,input)
      r=filter(r,input)
      if (j===start) {
        check(r.permit === (rises>=2))
        original+=Number(b.permit)
        revised+=Number(r.permit)
        tested++
      }
      if (!prev&&hi) rises++
      prev=hi
    }
  }
}
function simulate(...words) {
  let s=initial
  return words.map(w=>{s=filter(s,w);return Number(s.permit)}).join('')
}
check(simulate(0,16,17,81)==='0000')
check(simulate(48,16,17,81)==='0000')
check(simulate(48,16,48,16,48,17,81,49,17,49,17)==='00000100000')
check(simulate(48,16,48,16,48,17,19,49,17,49,17)==='00000100000')
check(simulate(48,16,48,16,48,49,113)==='0000010')
return {events,startup:{tested,original,revised}}
})()
console.log(JSON.stringify(result))
