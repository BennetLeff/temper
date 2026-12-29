#!/usr/bin/env python3
"""Adds up BUY.csv. python3 total.py > total.txt"""
import csv, os
H = os.path.dirname(os.path.abspath(__file__)); R = list(csv.DictReader(open(H + "/BUY.csv"))); assert all(None not in r and r["note"] is not None for r in R)
S1 = [r for r in csv.DictReader(open(os.path.expanduser("~/Desktop/temper/worktrees/cooker-s57/hardware/cooker-set/pan-sensor/BUY.csv")))]
whole = sum(float(r["for_three"]) * float(r["usd_each"]) for r in S1); had = sum(float(r["for_three"]) * float(r["usd_each"]) for r in S1 if r["what"].startswith(("Silicone RTV106", "Titanium grade 2", "PEEK rod")))
print(f"S1's own list for three: ${whole:.2f}; of it bought in stage 1: ${had:.2f}")
T = {}
for r in R:
    each = whole - had if r["usd_each"] == "S1" else float(r["usd_each"]); v = int(r["qty"]) * each; k = "guess" if r["basis"] == "guess" else "search" if "search" in r["basis"] else "S1 list" if r["usd_each"] == "S1" else "read"; T.setdefault(r["stage"], {}).setdefault(k, 0); T[r["stage"]][k] += v
for s, d in T.items(): print(f"stage {s}: ${sum(d.values()):7.2f}   ({', '.join(f'{k} {v:.0f}' for k, v in d.items())})")
a, b, c = (sum(T[s].values()) for s in ("1a", "1b", "2")); print(f"stage 1 (1a + 1b): ${a + b:.0f}\nstage 1 and 2: ${a + b + c:.0f}")
LAB = 13 + 8.10 * 1000; print(f"stage 3, 1000 h at 260: at a university's published hourly rate for outside firms, 13 + 8.10 an hour (Cornell CCMR, FY27, read 2026-12-29): ${LAB:.0f} for one oven. Own 300 C forced-air oven $599 to 749 (seen in search)")
print(f"everything: ${a + b + c + 749:.0f} with an own oven, ${a + b + c + LAB:.0f} with that lab")
