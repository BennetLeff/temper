#!/usr/bin/env python3
"""Tries main.py's logic on the computer, with a stand-in for the Pico's pins and a simple block. Not a test of the real board. python3 test_host.py"""
import sys, types, os
m = types.ModuleType("machine")
class Pin:
    OUT = 1
    def __init__(s, n, mode=None, value=0): s.n, s.v = n, value
    def __call__(s, v): s.v = v
m.Pin, m.SPI = Pin, object; sys.modules["machine"] = m; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.dont_write_bytecode = True
import main as M
n = 0
def ok(c, what):
    global n; print("PASS" if c else "FAIL", what); n += not c
class Fake:
    def __init__(s, b): s.b, s.w = b, []
    def write(s, x): s.w.append(bytes(x))
    def read(s, k): return s.b
def tc(b, head=(0x90, 0x03)): return M.TC(Fake(bytes([*head] + [0] * 10 + [*b])), 1).read()
ok(tc([0x3E, 0x80, 0, 0]) == 1000, "chip's sheet: 3E 80 00 is 1000 C"); ok(tc([0x06, 0x40, 0, 0]) == 100, "06 40 00 is 100 C"); ok(tc([0xFF, 0xF0, 0, 0]) == -1, "FF F0 00 is -1 C")
ok(tc([6, 0x40, 0, 1]) is None, "open thermocouple: no reading"); ok(tc([0] * 4, (0, 0)) is None and tc([255] * 4, (255, 255)) is None, "board missing: no reading"); ok(tc([0, 0, 0, 0]) == 0, "ice water: 0 C is a reading"); ok(tc([6, 0x40, 0, 0], (0, 0x03)) is None, "board restarted, settings lost: no reading")
def run(set_=250., W=120., C=780., G=.26, T=25., mins=90, talk=lambda t: True, sensor=lambda t, T: T, dt=.2, stuck=False):
    h = M.Heater(); h.word("S %g" % set_, 0); hi = T; tail = []; t = 0
    while t < mins * 60:
        if talk(t): h.word("", t)
        p = h.power(sensor(t, T), t); on = stuck or (t % M.HEAT_PERIOD) < p * M.HEAT_PERIOD; T += dt * (W * on - G * (T - 25)) / C; hi = max(hi, T); t += dt
        if t > (mins - 5) * 60: tail.append(T)
    return h, T, hi, max(tail) - min(tail)
for tag, C, G in (("small iron pan", 780, .26), ("clad pan", 600, .42), ("bare block", 270, .12), ("heavy pan", 1300, .45)):
    h, T, hi, sw = run(C=C, G=G, mins=150); ok(abs(T - 250) < 1 and hi < 262 and sw < .25 and not h.stop, f"{tag}: ends at {T:.1f}, top {hi:.1f}, moves {sw:.2f} in the last 5 minutes")
h, T, hi, _ = run(talk=lambda t: t < 600); ok(h.stop == "COMPUTER SILENT" and T < 150, "computer falls asleep: heater off")
h, T, hi, _ = run(sensor=lambda t, T: None if t > 900 else T); ok(h.stop == "BLOCK SENSOR", "thermocouple breaks: off")
h, T, hi, _ = run(sensor=lambda t, T: 40. if t > 300 else T); ok(h.stop == "NOT WARMING" and hi < 260, f"thermocouple falls out: off, block got to {hi:.0f}")
h, T, hi, _ = run(stuck=True, mins=120); ok(h.stop == "TOO HOT" and hi > 350, f"switch stuck on: the program notices but CANNOT stop it, block goes to {hi:.0f}. So the separate limit controller is not optional")
h = M.Heater(); h.word("S 900", 0); ok(h.set == 0, "set point 900 refused"); h.word("S x", 0); ok(h.set == 0, "nonsense refused")
print("all as wanted" if not n else f"{n} WRONG"); sys.exit(bool(n))
