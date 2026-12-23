#!/usr/bin/env python3
"""Plug-in surge with a series resistor that a relay shorts out T after the resistor first sees voltage. Needs numpy. About 20 s, one process per resistor.

Line at phase theta -> source L and R -> resistor or closed relay -> BR1 (2 x 1.0 V) -> 18.4 uF +/-10 % film bus, 357 k bleed.
The 24 V supply starts 1.5 s later, but its input capacitor also charges through the resistor and slows the bus: 47 uF assumed, not published.
The 2 uF filter capacitors are left out.
"""
from concurrent.futures import ProcessPoolExecutor
import numpy as np
SOURCES = {"stiff 2 uH 60 mOhm": (2e-6, .06), "10 uH 60 mOhm": (10e-6, .06), "outlet 50 uH 300 mOhm": (50e-6, .3), "long 300 uH 600 mOhm": (300e-6, .6)}
TH = np.arange(0, 180, 10) * np.pi / 180


def run(R1, T, V, L, Rs, C, extra=47e-6, t_end=0.09):
    """All closing angles at once. Returns bus peak, first-surge current, relay-closing current, bus voltage as a share of line peak when it closes."""
    w, vp = 2 * np.pi * 60, V * 2 ** .5
    v = np.zeros_like(TH); i = np.zeros_like(TH); pk = v.copy(); ipk = i.copy(); at = None
    # before the relay closes the resistor dominates: no inductance needed
    dt, n = 5e-6, round(T / 5e-6)
    for k in range(n):
        e = np.abs(vp * np.sin(w * k * dt + TH)) - 2
        i = np.maximum(e - v, 0) / (R1 + Rs); v += dt * i / (C + extra) - dt * v / (357e3 * C); ipk = np.maximum(ipk, i)
    at, first, ipk = v / vp, ipk.max(), np.zeros_like(TH)
    dt = min(1e-6, 0.02 * (L * C) ** .5)
    for k in range(round((t_end - T) / dt) if T < .06 else round(.02 / dt)):
        e = np.abs(vp * np.sin(w * (T + k * dt) + TH)) - 2
        i = np.maximum(i + dt * (e - v - Rs * i) / L, 0); v += dt * i / C - dt * v / (357e3 * C)
        pk = np.maximum(pk, v); ipk = np.maximum(ipk, i)
        if k * dt > .0095: break
    return pk.max(), first, ipk.max(), at.min()


def rows(R1):
    out = []
    for T in (.005, .01, .02, .05):
        r = np.array([run(R1, T, 132.0, L, Rs, 18.4e-6 * c) for L, Rs in SOURCES.values() for c in (.9, 1.1)])
        out.append((f"{R1:4d}   {T * 1e3:4.0f}            {r[:, 0].max():5.0f}       {r[:, 1].max():6.2f}         {r[:, 2].max():6.0f}          {r[:, 3].min():.0%}", T, r[:, 0].max()))
    return out


if __name__ == "__main__":
    print("worst over all plug-in angles, four outlets and bus 18.4 uF +/-10 %, 132 V")
    print("R ohm  relay closes ms   bus peak V   first surge A   relay closing A   bus charged to")
    with ProcessPoolExecutor(3) as ex:
        t = list(ex.map(rows, (33, 47, 100)))
    print("\n".join(l for r in t for l, _, _ in r))
    ok = all(v < (271.85 if T < .01 else 217.1) for _, T, v in t[0])
    print("\n" + ("PASS" if ok else "FAIL") + " 33 ohm: under the 217 V firmware limit from 10 ms, and under the 272 V hardware trip even at 5 ms")
