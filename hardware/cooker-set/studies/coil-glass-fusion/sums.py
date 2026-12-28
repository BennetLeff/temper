"""Hand sums. python3 sums.py > out/sums.txt"""
import numpy as np
g = np.random.default_rng(41); N = 20000
print("1. One anchor, then hotter. Coil slope learned between 25 C and the anchor with an error of 0.5 % of R there (clad: 0.040 %/K, steel 0.14):")
for nm, s in (("clad", .040), ("iron", .045), ("steel", .14)):
    for an in (60, 100): print(f"   {nm:5s} anchor {an}: {.5/s:.0f} K at the anchor becomes {.5/s*175/(an-25):.0f} K at 200 C and {.5/s*225/(an-25):.0f} K at 250 C")
print("2. Two sensors with different loss to the back (dual heat flux), steady, no lag. Gap 0 to 0.5 mm, different by the stated amount at the two places; heat flows known to 10 %, sensors to 0.15 K:")
for dg in (0., .03, .1):
    for tp in (80., 200.):
        gap = np.clip(g.exponential(.15, N), 0, .5); g2 = np.clip(gap + g.normal(0, dg, N), 0, None); R = lambda x: .004 / 1.6 + 1 / (1500 + 0 * x) + x * 1e-3 / .035; h1, h2 = 6., 60.; T = lambda h, r: 45 + (tp - 45) / (1 + h * r); T1, T2 = T(h1, R(gap)), T(h2, R(g2)); q1, q2 = h1 * (T1 - 45), h2 * (T2 - 45); a, b = q1 * g.normal(1, .1, N), q2 * g.normal(1, .1, N); e = T1 + g.normal(0, .15, N) + a * (T1 - T2 + g.normal(0, .2, N)) / (b - a) - tp; print(f"   gaps differ by {dg:.2f} mm (one sigma), pan {tp:.0f} C: half within {np.median(abs(e)):.1f} K, 90 % {np.percentile(abs(e), 90):.1f} (one sensor on foam, uncorrected: {np.median(abs(T1-tp)):.1f}, 90 % {np.percentile(abs(T1-tp),90):.1f})")
print("3. Empty pan at 1800 W, 87 % in the pan, no losses, 220 mm:")
for nm, th, c in (("clad 2.8 mm", 2.8e-3, 3.03e6), ("stainless 1 mm", 1e-3, 3.6e6), ("steel 2 mm", 2e-3, 3.69e6), ("iron 5 mm", 5e-3, 3.31e6)): print(f"   {nm}: {1566/(np.pi*.0121*th*c):.1f} K/s")
print("4. Boiling as an anchor: base above the water by q/h, 1000 W over 220 mm, h 2000 to 8000 W/m2K:", np.round(1000 / (np.pi * .0121) / np.array([2000., 8000.]), 1), "K")
