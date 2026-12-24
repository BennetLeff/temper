#!/usr/bin/env python3
"""NOT USED since 2026-12-24: the box has two fans and the controller reads both. Kept as the record of the five-fan design.
Middle board fan's stop detector, worked out over its worst corners. Run: python3 fan_chain.py [--break]. Exit 1 on any FAIL; --break puts a 10k in R2's place and must fail.

The controller has two speed inputs and three board fans. This little circuit opens board fan 3's speed lead when board fan 2 stops,
so the firmware sees "fan 3 stopped" and cuts power. No firmware change. A broken wire or joint that starves the gate also reads as stopped.

IT CAN FAIL SILENT: Q1 fitted backwards or shorted, or R2 open, leaves fan 3's speed readable with fan 2 stopped. Nothing but the test finds that:
open fan 2's + lead on the FINAL harness, after the last soldering, and see heating end (OPEN.md, H19).

  +12 V (J10.1) -- R1 10k --+-- fan 2 speed lead (open collector)
                            +-- R3 4.7k -- C1 22n --+-- D2 -->|-- G        G -- C2 100n -- J10.2,  G -- R2 1M -- J10.2
                     J10.2 -->|-- D1 ---------------+
  C3 1n from fan 2's speed lead to J10.2: keeps 40 kHz pickup on a broken lead from passing for speed (not in the sum below: its 10 us is short beside a half turn)
  Q1 2N7000: gate G, source = board fan 3's speed lead, drain = J15.3 (10k to 3.3 V on the controller)

NOT READ: the speed output's limits on Delta's own sheet for PFB0612EHE; 13.2 V and 5 mA are from sheets of its sister fans. Two pulses a turn is assumed, as in the firmware.
"""
import itertools, sys
BREAK = "--break" in sys.argv
fails = 0


def check(ok, text):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + text)


def run(v12, tol, vf, leak, rpm, t_run, stuck, dt=2e-6):
    """Gate voltage: running from rest for t_run, then stopped with the speed output stuck. Returns (time to 4 V, lowest and highest once settled, time from stop to 0.6 V)."""
    r1, r3, r2 = 10e3 * (2 - tol), 4.7e3, (1e6 if not BREAK else 1e4) * tol
    c1, c2 = 22e-9 * tol, 100e-9 * (2 - tol)
    half = 60.0 / rpm / 2 / 2
    vc1 = g = t = 0.0                                                    # vc1: node side minus diode side
    up, settled, stop = None, [], None
    while t < t_run + 2.0:
        low = (int(t / half) % 2 == 1) if t < t_run else stuck
        src, rs = (0.3, r3) if low else (v12, r1 + r3)
        x = src - vc1                                                    # diode side with no current
        if x > g + vf:
            i = (x - g - vf) / rs; g += i * dt / c2
        elif x < -vf:
            i = (x + vf) / rs
        else:
            i = 0.0
        vc1 += i * dt / c1
        g -= (g / r2 + leak) * dt / c2
        g = max(g, 0.0)
        t += dt
        if up is None and g >= 4.0: up = t
        if t_run - 0.05 < t < t_run: settled.append(g)
        if t > t_run and g < 0.6:
            stop = t - t_run
            break
    return up, min(settled, default=0), max(settled, default=0), stop


# supply, part tolerance, diode drop, leakage from the gate, speed; 2N7000: on by 3 V plus 1 V to spare, off below 0.8 V, 20 V at most
rows = []
for v12, tol, (vf, leak), stuck in itertools.product((10.8, 13.2), (0.9, 1.1), ((0.75, 0.6e-6), (0.45, 0.02e-6)), (False, True)):
    rows.append(run(v12, tol, vf, leak, 6000, 0.4, stuck))
up, lo, hi, stop = (max((r[0] or 9) for r in rows), min(r[1] for r in rows), max(r[2] for r in rows), max((r[3] or 9) for r in rows))
print(f"{len(rows)} corners at 6000 rpm, the firmware's own limit; the fan runs at 9000")
check(up < 1.0, f"passes fan 3's speed {up * 1e3:.0f} ms after fan 2 turns; the firmware waits 5 s")
check(lo - 0.5 >= 4.0, f"gate at least {lo:.1f} V: 2N7000 needs 3 at most to turn on, 4 asked here, and fan 3's output may stand at 0.5")
check(hi <= 15, f"gate at most {hi:.1f} V, rated 20")
check(stop < 1.0, f"opens within {stop * 1e3:.0f} ms of fan 2 stopping, whichever way its output rests; the firmware then takes about 5 s")
amps = 13.2 / 9e3 + (13.2 + 0.75) / 4.7e3
check(amps <= 5e-3, f"fan 2's output sinks {amps * 1e3:.1f} mA at most, 5 allowed")
print("Does not see: a middle fan that only slows down. Opening Q1 reads as fan 3 stopped: look at both fans.")
print("RESULT: " + ("PASS" if not fails else f"{fails} FAIL"))
sys.exit(1 if fails else 0)
