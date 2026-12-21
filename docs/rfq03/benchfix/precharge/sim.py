#!/usr/bin/env python3
"""Own ngspice model of the Bench 1 input path: today's direct closing and the proposed precharge.

Path (netlist): J1 - F1 - C1/RV1/R1+R2 - L1 - C2 - J14 - K1 - K2 - [R_pre || K3] - J13 - BR1 - bus.
Element values come from the netlist inventory; parasitics are assumptions listed in README.md.
"""
import concurrent.futures as cf
import math
import os
import re
import subprocess
import sys
import tempfile
from dataclasses import dataclass, replace

F = 60.0
T0 = 0.5e-3  # K1/K2 make time after the run starts

# Bus: C5, C6 (9 uF) + C38-C41 (100 nF). Bleed: R3+R4 || R26..R30 || R159..R164.
CBUS = 2 * 9e-6 + 4 * 100e-9
RBLEED = 1 / (1 / 440e3 + 1 / 1895.8e3 + 1 / 885e3)
# OVP: VSENSE = bus * R30/(R26..R30), 1 nF (C27); trip when VSENSE > 2.5 * R37/(R36+R37).
RTOP, RBOT, CSENSE = 4 * 470e3, 15.8e3, 1e-9


def threshold(ref=2.5, r36=10e3, r37=140e3, rtop=RTOP, rbot=RBOT, vos=0.0):
    """Bus voltage at which U7 trips."""
    return (ref * r37 / (r36 + r37) + vos) * (rtop + rbot) / rbot


def threshold_corners(dT=40.0):
    """Extreme values: LM4040A (0.1 %, 100 ppm/K), 0.1 % 25 ppm/K thin film, 1 % 100 ppm/K RC1206FR,
    TLV3201 offset 4 mV (-40..125 C) plus half of the 1.2 mV typical hysteresis."""
    out = []
    for s in (-1, 1):
        out.append(threshold(ref=2.5 * (1 + s * (0.001 + 100e-6 * dT)),
                             r36=10e3 * (1 - s * (0.001 + 25e-6 * dT)),
                             r37=140e3 * (1 + s * (0.001 + 25e-6 * dT)),
                             rtop=RTOP * (1 + s * (0.01 + 100e-6 * dT)),
                             rbot=RBOT * (1 - s * (0.001 + 25e-6 * dT)),
                             vos=s * 0.0046))
    return min(out), max(out)


@dataclass(frozen=True)
class Case:
    vrms: float = 120.0
    angle: float = 90.0          # line phase at K1/K2 make, degrees
    rs: float = 0.3              # source resistance, ohm
    ls: float = 100e-6           # source inductance, H
    lchoke: float = 18e-6        # L1 differential (stray) inductance, H
    lh: float = 1e-6             # harness + contactor loop inductance, H
    bounce: int = 0              # K1/K2 bounce pattern
    rpre: float = 0.0            # precharge resistor; 0 = none
    k3: float = 0.0              # K3 make time after K1/K2 make, s; 0 = never
    k3bounce: int = 0
    vbus0: float = 0.0           # bus voltage before make (restart / dropout cases)
    cbus: float = CBUS
    rload: float = 0.0           # extra bus load (0 = none); 0.01 = shorted bus
    lpre: float = 20e-6          # residual inductance of the wirewound resistor, H
    tstop: float = 30e-3         # simulated time after make
    rk4: float = 14.3e3          # K4 sense-relay coil, J13 to neutral (120 V / 8.4 mA)


# Contact bounce as (open_at, close_at) offsets after first make, seconds. While "open" the
# contact is an arc that holds about 20 V.
BOUNCE = {0: [], 1: [(0.2e-3, 0.7e-3)], 2: [(0.05e-3, 0.3e-3), (0.6e-3, 1.4e-3)],
          3: [(1.0e-3, 3.0e-3), (3.5e-3, 4.0e-3)]}


def pwl(t_make, pattern):
    pts = [(0, 1)]
    for a, b in BOUNCE[pattern]:
        pts += [(t_make + a, 1), (t_make + a + 1e-6, 0), (t_make + b, 0), (t_make + b + 1e-6, 1)]
    return " ".join(f"{t:.9g} {v}" for t, v in pts)


def make_pwl(t_make):
    return f"0 0 {t_make:.9g} 0 {t_make + 1e-6:.9g} 1"


def deck(c, step):
    vpk = c.vrms * math.sqrt(2)
    phase = (c.angle - 360 * F * T0) % 360
    tend = T0 + c.tstop
    lines = [
        "* Bench 1 input path",
        f"Vs a neu SIN(0 {vpk:.6f} {F} 0 0 {phase:.6f})",
        "Rneu neu 0 1m",
        f"Rs a a1 {c.rs}", f"Ls a1 j1 {c.ls}", f"Rpls a1 j1 {max(c.ls * 2e6, 100)}",
        "Rf1 j1 lf 8m",                      # F1, clips, J1 wiring
        "C1 lf c1e 1u", "Re1 c1e neu 25m",
        "Rxb lf neu 200k",                   # R1 + R2
        "Bmov lf neu I=1m*sgn(v(lf,neu))*pow(abs(v(lf,neu))/270,30)",   # RV1, idle here
        f"Lch lf l1 {c.lchoke}", "Rch l1 lfl 9m",
        "C2 lfl c2e 1u", "Re2 c2e neu 25m",
        # K1/K2 make, then bounce switch with arc clamp across it
        "Vk1 k1c 0 PWL(" + make_pwl(T0) + ")",
        "Smk lfl m1 k1c 0 SW",
        "Vk2 k2c 0 PWL(" + pwl(T0, c.bounce) + ")",
        "Sbk m1 m2 k2c 0 SW",
        "Da1 m1 ar1 DARC", "Va1 ar1 m2 19", "Da2 m2 ar2 DARC", "Va2 ar2 m1 19",
        "Rsn m1 sn 50", "Csn sn m2 200p",   # stray capacitance across the contacts
        f"Lh m2 h1 {c.lh}", f"Rph m2 h1 {max(c.lh * 2e7, 10)}", "Rh h1 m3 12m",
        "Vic m3 m4 0",                      # contact current probe
    ]
    if c.rpre:
        lines += [f"Rp m4 p1 {c.rpre}", f"Lp p1 p2 {c.lpre}", "Vir p2 br 0", f"Rk4 br neu {c.rk4}",
                  "Ej j13 0 br neu 1"]
        if c.k3:
            lines += ["Vk3 k3c 0 PWL(" + make_pwl(T0 + c.k3) + ")", "S3 m4 n1 k3c 0 SW",
                      "Vk4 k4c 0 PWL(" + pwl(T0 + c.k3, c.k3bounce) + ")", "S4 n1 n2 k4c 0 SW",
                      "Db1 n1 br1 DARC", "Vb1 br1 n2 19", "Db2 n2 br2 DARC", "Vb2 br2 n1 19",
                      "Vi3 n2 br 0"]
    else:
        lines += ["Vdirect m4 br 0", "Vir xr 0 0"]
    # GBJ2510 bridge between `br` and `neu`; bus is p/n
    lines += [
        "D1 br p DBR", "D2 neu p DBR", "D3 n br DBR", "D4 n neu DBR",
        "Rbr br 0 2meg", "Rn n 0 5meg", "Rp0 p 0 5meg",
        f"Cb p cbm {c.cbus} IC={c.vbus0}", "Resr cbm n 4m",
        f"Rb p n {RBLEED:.6g}",
        "Ebus vb 0 p n 1",
        f"Rsa vb sense {RTOP}", f"Rsb sense 0 {RBOT}", f"Cs sense 0 {CSENSE} IC={c.vbus0 * RBOT / (RTOP + RBOT):.6f}",
    ]
    if c.rload:
        lines.append(f"Rl p n {c.rload}")
    lines += [
        ".model SW SW(VT=0.5 VH=0.1 RON=4m ROFF=10meg)",
        ".model DARC D(IS=1e-9 N=1 RS=50m CJO=20p)",
        # about 1.0 V at 12.5 A, 85 pF
        ".model DBR D(IS=8e-9 N=1.75 RS=12m CJO=85p VJ=0.7 M=0.4 BV=800)",
        ".options reltol=2e-3 itl4=100 method=gear",
    ]
    if c.vbus0:
        # start from the operating point, then impose the retained bus charge
        lines.append(f".ic v(p)={c.vbus0 / 2} v(n)={-c.vbus0 / 2} v(sense)={c.vbus0 * RBOT / (RTOP + RBOT)}")
    lines += [
        f".tran {step:g} {tend:.6g} 0 {step:g}",
        ".meas tran vpk MAX v(vb)",
        ".meas tran vsns MAX v(sense)",
        f".meas tran ipk MAX i(Vic) from={T0:.6g}",
        f".meas tran imin MIN i(Vic) from={T0:.6g}",
        ".meas tran i2t INTEG par('i(Vic)*i(Vic)') from=%.6g to=%.6g" % (T0, tend - 2e-6),
        ".meas tran vend FIND v(vb) AT=%.6g" % (tend - 2e-6),
    ]
    if c.rpre:
        lines += [
            ".meas tran er INTEG par('i(Vir)*i(Vir)') from=%.6g to=%.6g" % (T0, tend - 2e-6),
            ".meas tran t95 WHEN v(vb)=%.4f RISE=1" % (0.95 * (vpk - 1.5)),
            ".meas tran t29 WHEN v(vb)=29.1 RISE=1",     # BUS_PRESENT rising threshold (netlist.py)
        ]
        if not c.k3:
            lines.append(".meas tran vj13 RMS v(j13) from=%.6g to=%.6g" % (tend - 1 / F - 2e-6, tend - 2e-6))
        if c.k3 and c.k3 < c.tstop:
            lines += [
                ".meas tran vk3 FIND v(vb) AT=%.6g" % (T0 + c.k3),
                ".meas tran i3max MAX i(Vi3) from=%.6g" % (T0 + c.k3),
                ".meas tran i3min MIN i(Vi3) from=%.6g" % (T0 + c.k3),
            ]
    lines.append(".end")
    return "\n".join(lines) + "\n"


def run(c, step=1e-6, keep=None):
    """Simulate one case. Contact bounce can stall the solver; then retry at other steps."""
    for k, scale in enumerate((1.0, 0.83, 0.5, 1.37)):
        try:
            return _run(c, step * scale, keep)
        except RuntimeError:
            if k == 3:
                raise


def _run(c, step, keep):
    fd, path = tempfile.mkstemp(suffix=".cir")
    with os.fdopen(fd, "w") as fh:
        fh.write(deck(c, step))
    try:
        p = subprocess.run(["ngspice", "-b", path], capture_output=True, text=True, timeout=300)
    finally:
        if keep:
            os.replace(path, keep)
        else:
            os.unlink(path)
    text = p.stdout + p.stderr
    got = {k: float(v) for k, v in re.findall(r"^(\w+)\s*=\s*([-+0-9.eE]+)", text, re.M)}
    if "vpk" not in got or "vsns" not in got or "ipk" not in got:
        raise RuntimeError(f"ngspice failed for {c}:\n{text[-1500:]}")
    got["ipk"] = max(got["ipk"], -got["imin"])
    if "er" in got:
        got["er"] *= c.rpre                    # joules
    if "i3max" in got:
        got["i3"] = max(got["i3max"], -got["i3min"])
    return got


def run_many(cases, step=1e-6, jobs=None):
    with cf.ThreadPoolExecutor(jobs or max(2, (os.cpu_count() or 4) - 2)) as pool:
        return list(pool.map(lambda c: run(c, step), cases))


if __name__ == "__main__":
    print(threshold(), threshold_corners())
    for a in (0, 45, 90):
        print(a, run(Case(angle=a)), file=sys.stdout)
        print(a, run(Case(angle=a, rpre=680, k3=72e-3, tstop=97e-3)))
