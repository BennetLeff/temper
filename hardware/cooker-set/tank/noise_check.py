#!/usr/bin/env python3
"""Why the bench cooker steps 125 Hz and starts at 60 kHz: share of pans that trip the tank-current limit for no good reason.
Same pans and firmware loop as loop_check.py; 20 s of cooking per pan. Needs cc. Run: python3 noise_check.py > noise_check.txt"""
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import loop_check as lc
t = lc.t

if __name__ == "__main__":
    exe = lc.build()
    T = {"published": lc.tables(lc.PUB, 84.6, 0.375), "simulated": lc.tables(t.SETS["simulated"], 84.6, 0.375)}
    for k, tab in T.items():
        i = tab[:, :, 2]
        near = (i[:, 1:] > 0.9 * 17.5) & (i[:, 1:] < 1.05 * 24)
        print(f"{k}: one 250 Hz step moves the current by up to {100 * np.where(near, i[:, :-1] / i[:, 1:] - 1, 0).max():.1f} % near the limits; the trip is 5 % above the limit")
    print("\nceiling  step  start  noise per half | trips, % of pans: published, simulated")
    jobs = [(I, s, 60000, n) for I in (17.5, 24.0) for s in (250, 125) for n in (0.0, 0.01, 0.015, 0.02)] + [(I, 125, f, 0.0) for I in (17.5, 24.0) for f in (50000, 45000)]

    def job(j):
        I, s, f, n = j
        r = "  ".join(f"{100 * np.mean(lc.run(exe, tab, I, 45, step=s, start=f, noise=n)[:, 0] == 1):5.1f}" for tab in T.values())
        return f"{I:5.1f} A  {s}  {f}  {100 * n:3.1f} %          | {r}"
    with ThreadPoolExecutor(6) as ex:
        print("\n".join(ex.map(job, jobs)))
