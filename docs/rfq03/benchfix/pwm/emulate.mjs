// Runs the real UF2 in an RP2040 emulator (rp2040js 1.4.4), talks to it over its USB port and watches the pins.
// argv: pwm.uf2 [folder holding node_modules/rp2040js]
import fs from "node:fs"
import path from "node:path"
import { pathToFileURL } from "node:url"
const R = await import(pathToFileURL(path.resolve(process.argv[3] ?? ".", "node_modules/rp2040js/dist/esm/index.js")))
const uf2 = fs.readFileSync(process.argv[2])
let bad = 0
const ok = (c, s) => { console.log((c ? "ok   " : "FAIL ") + s); if (!c) bad++ }

function boot() {
  const sim = new R.Simulator(), m = sim.rp2040
  m.logger = { debug() {}, info() {}, warn() {}, error(c, s) { console.log("emulator:", c, s) } }
  for (let o = 0; o < uf2.length; o += 512) m.flash.set(uf2.subarray(o + 32, o + 32 + 256), uf2.readUInt32LE(o + 12) - 0x10000000)
  m.core.VTOR = 0x10000100; m.core.reset()
  for (const p of m.pio) p.run = () => {}            // stepped below, one PIO clock per CPU clock
  // The emulator lacks CHAN_ABORT reads. On the chip the bit reads 0 once the abort is done; here it is instant.
  const read = m.dma.readUint32.bind(m.dma); m.dma.readUint32 = (o) => (o === 0x444 ? 0 : read(o))
  const cdc = new R.USBCDC(m.usbCtrl), u = { m, cdc, log: [], out: "", t: 0, up: false }
  cdc.onDeviceConnected = () => (u.up = true)
  cdc.onSerialData = (b) => (u.out += Buffer.from(b).toString())
  // Three things the helper does that a real host does not: it forgets that the device was ready to receive before
  // it was configured, asks for the open-port state in the same instant as the previous acknowledgement, and
  // addresses that request to the device instead of the serial interface.
  const armed = m.usbCtrl.onEndpointRead; let early = 0
  m.usbCtrl.onEndpointRead = (e, n) => { if (cdc.outEndpoint < 0 && e) early = n; armed(e, n) }
  const port = (v) => m.usbCtrl.sendSetupPacket(new Uint8Array([0x21, 0x22, v, 0, 0, 0, 0, 0]))
  cdc.cdcSetControlLineState = () => (cdc.initialized = true)
  u.close = () => port(0)
  u.ready = () => { if (early) { cdc.pendingReadSize = early; early = 0 } }
  u.open = () => port(3)
  const pins = () => { let v = 0; for (let i = 0; i < 4; i++) { const s = m.gpio[2 + i].value; if (s === R.GPIOPinState.High || s === R.GPIOPinState.InputPullUp) v |= 1 << i } return v }
  let last = -1
  u.run = (us) => {
    const end = u.t + us * 125
    while (u.t < end) {
      const c = m.core.waiting ? 1 : m.core.executeInstruction()
      for (let i = 0; i < c; i++) { if (m.pio[0].machines[0].enabled) m.pio[0].step(); u.t++; const v = pins(); if (v !== last) { u.log.push([u.t, v]); last = v } }
      sim.clock.tick(c * 8)
    }
  }
  u.say = (s, us = 300) => { u.out = ""; for (const b of Buffer.from(s + "\n")) cdc.sendSerialByte(b); u.run(us); return u.out }
  // finished segments [pins, clocks] since a mark
  u.since = (k) => u.log.slice(k).map((e, i, a) => [e[1], (a[i + 1]?.[0] ?? u.t) - e[0]])
  return u
}
const HA = 1, LA = 2, HB = 4, LB = 8

const u = boot()
u.run(30000)
u.ready(); let k = u.log.length
ok(/refused/.test(u.say("run")) && u.log.length === k, "no pulse at all while the port is not open")
u.open(); u.run(300)
ok(u.up, "USB serial port connects")
ok(u.log.every((e) => e[1] === 0), "all four outputs stay low through start-up")
ok(/OFF f=60000 .*floor=60000/.test(u.say("status")), "status: " + u.out.trim())

k = u.log.length
u.say("burst 20", 700)
let s = u.since(k), on = s.filter((x) => x[0]), gaps = s.filter((x) => !x[0]).slice(0, -1)
ok(on.length === 40 && on.every((x, i) => x[0] === (i % 2 ? LA | HB : HA | LB)), `burst 20 gives ${on.length} half cycles, HA+LB first, alternating`)
ok(on.every((x) => x[1] === on[0][1]) && gaps.every((x) => x[1] >= 75), `every half on ${on[0]?.[1] * 8} ns, dead time ${Math.min(...gaps.map((x) => x[1])) * 8} ns or more`)
ok(s.at(-1)[0] === 0 && /OFF/.test(u.out.split("\n").at(-2) ?? ""), "burst ends low and reports OFF")

for (const n of [1, 2, 3, 7, 100]) { k = u.log.length; u.say("burst " + n, 200 + n * 17); const c = u.since(k).filter((x) => x[0]).length; if (c !== 2 * n) ok(false, `burst ${n} gave ${c} halves`) }
ok(true, "bursts of 1, 2, 3, 7, 100 checked")

k = u.log.length
u.say("run", 1000)
for (const f of [61000, 73000, 100000, 60000]) u.say("f " + f, 400)
s = u.since(k + 1).slice(0, -1)
ok(s.length > 200 && s.every((x) => [0, HA | LB, LA | HB].includes(x[0])) && s.filter((x) => !x[0]).every((x) => x[1] >= 75), `run with live frequency changes: ${s.length} segments, only legal states, dead time kept`)
ok(s.every((x, i) => !x[0] || !s[i + 2] || s[i + 2][0] !== x[0]), "diagonals always alternate")
const half = u.since(u.log.length - 9).slice(0, 8); ok(half[2][1] + half[3][1] === 1041, `60 kHz half cycle is ${(half[2][1] + half[3][1]) * 8} ns`)
u.out = ""; for (const b of Buffer.from("stop\n")) u.cdc.sendSerialByte(b)
const t0 = u.t; u.run(300); ok(u.log.at(-1)[1] === 0, `stop: low ${((u.log.at(-1)[0] - t0) / 125).toFixed(1)} us after the command arrives`)
for (const [how, end] of [["LF", ""], ["CR", "\r"], ["CR LF", "\r\n"]]) {
  u.say("run"); u.out = ""; for (const b of Buffer.from(end || "\n")) u.cdc.sendSerialByte(b); u.run(400)
  ok(u.log.at(-1)[1] === 0, `an empty line ending in ${how} stops`)
}
u.out = ""; for (const b of Buffer.from("run\r\n")) u.cdc.sendSerialByte(b); u.run(400); ok(u.log.slice(-8).some((e) => e[1]), "run ending in CR LF keeps running"); u.say("stop")
ok(/refused/.test(u.say("f 59000")) && /refused/.test(u.say("static HA")), "too low a frequency and stage 2 tests are refused")

for (const c of ["run", "burst 500"]) { u.say(c, 137); u.say("stop"); k = u.log.length; u.say("burst 1", 300); const g = u.since(k).filter((x) => x[0]); ok(g.length === 2 && g[0][0] === (HA | LB), `after stopping "${c}" part way, burst 1 gives exactly one cycle, nothing left over`) }
u.say("stage2 on"); k = u.log.length; u.say("static LB", 500); ok(u.log.at(-1)[1] === LB && u.log.length === k + 1, "static LB: one line high, steady"); u.say("stop")
k = u.log.length; u.say("nodead A", 500); s = u.since(k); ok(s.length > 20 && s.slice(1, -1).every((x) => x[0] === HA || x[0] === LA), "nodead A: exact complements"); u.say("stop"); ok(u.log.at(-1)[1] === 0, "stops low")

u.say("run"); u.close(); u.run(300); ok(u.log.at(-1)[1] === 0, "closing the port stops the outputs")
u.open(); u.run(300); ok(u.log.at(-1)[1] === 0 && /OFF/.test(u.say("status")), "opening it again does not restart them")
u.say("run"); u.m.usbCtrl.resetDevice(); u.run(12000); ok(u.log.at(-1)[1] === 0, "USB reset stops the outputs")
console.log(bad ? bad + " FAILED" : "all passed"); process.exit(bad ? 1 : 0)
