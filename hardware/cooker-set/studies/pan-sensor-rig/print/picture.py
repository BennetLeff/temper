#!/usr/bin/env python3
"""Section through the stage 1 rig, to scale, mm. ~/.local/share/temper/cadenv/bin/python picture.py"""
import os
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt; from matplotlib.patches import Rectangle as R, Polygon as P
f, (a, b) = plt.subplots(1, 2, figsize=(17, 8), gridspec_kw=dict(width_ratios=[1.25, 1])); AL, PEEK, WOOL, RED, FE, TI = "#b8c0c8", "#c9a24f", "#f3ead2", "#c8362c", "#555b61", "#2f6fb0"
T = 4.76
def box(ax, x0, x1, z0, z1, c, h=None, **k): ax.add_patch(R((x0, z0), x1 - x0, z1 - z0, fc=c, ec="k", lw=.6, hatch=h, **k))
def two(ax, r0, r1, z0, z1, c, h=None):
    box(ax, r0, r1, z0, z1, c, h); box(ax, -r1, -r0, z0, z1, c, h)
def core(ax):
    two(ax, 9, 50.8, 0, T, AL)                                            # plate
    top = T + 1.0
    for s in (1, -1):
        ax.add_patch(P([(s * 3.6, top - .4), (s * 4.5, top - .6), (s * 6.5, top - 2.2), (s * 8.7, T - .6), (s * 9, T - .6), (s * 9, T - 1.5), (s * 8.4, T - 1.4), (s * 6.4, top - 2.8), (s * 4.4, top - 1.1), (s * 3.6, top - .9)], fc=RED, ec="k", lw=.5))
    box(ax, -4.5, 4.5, top - .127, top, TI); box(ax, -1.6, 1.6, top - .6, top - .127, "#888888"); box(ax, -1.2, 1.2, top - 1.1, top - .6, "#e8d9a0")
    zd = top - 1.1; box(ax, -.6, .6, zd - 4, zd, PEEK); box(ax, -2, 2, -10.2, zd - 4, PEEK); box(ax, -4, 4, -18.7, -10.2, PEEK)
    two(ax, 2.15, 20, -10.2, -6.15, AL); two(ax, 4.1, 20, -25.15, -10.2, AL); two(ax, 1.2, 14, -6.1, -.1, WOOL, "..")
    for i in range(6): z = -19.5 - 1.6 * i; ax.plot([-3, 3], [z, z - .8], "k", lw=1.3)
    box(ax, -20, 20, -31, -28.5, AL); two(ax, 16, 18, -33, T, FE)
core(a); core(b); top = T + 1
box(a, -82, 82, top, top + 5, FE); two(a, 78, 82, top + 5, top + 45, FE); box(a, -38, 38, top + 5.2, top + 24.2, AL)
for x in (-25, 0, 25): a.add_patch(plt.Circle((x, top + 15), 3, fc="#d96b1c", ec="k"))
box(a, -76, 76, top + 24.5, top + 49, WOOL, ".."); a.add_patch(R((-1.5, top + 5), 3, 1.2, fc="k"))
two(a, 21, 38, -14, -.3, WOOL, ".."); two(a, 38, 98, -57, 0, "#a8553a"); box(a, -110, 110, -61, -57.4, "#d0d4d8"); a.set_xlim(-160, 115); a.set_ylim(-66, 68)
def t(ax, s, xy, at, **k): ax.annotate(s, xy, at, fontsize=10, arrowprops=dict(arrowstyle="-", lw=.7), **k)
t(a, "ceramic wool", (-60, top + 40), (-158, 60)); t(a, "aluminium block, three 24 V heaters,\ntwo thermocouples: program and separate limit", (30, top + 20), (18, 58)); t(a, "pan (base 110 or more)", (-81, top + 25), (-158, 38)); t(a, "thermocouple 'ref' on the pan's inside", (0, top + 5.5), (-60, 24.5), color="w") if 0 else None
t(a, "'ref' thermocouple, glued to\nthe pan's inside, in a pocket\nof the block", (-1, top + 5.8), (-158, 14)); t(a, "aluminium plate 4.76, 18 hole\n(stands in for the glass)", (45, T / 2), (62, 22)); t(a, "brick", (70, -30), (62, -32), color="w"); t(a, "steel tray", (-105, -59), (-150, -52)); t(a, "guide block on four M5\ncountersunk screws", (-18, -20), (-112, -32) if 0 else (-34, -50))
a.set_title("Stage 1 rig: heat from above, as an induction pan has it; nothing hot is carried")
b.set_xlim(-24, 38); b.set_ylim(-34, 10)
t(b, "titanium cap, 1.0 over the plate", (3, top - .06), (9, 8.6)); t(b, "'cap' thermocouple 0.127 in paste, mica under it", (-1, top - .4), (-23.5, 8.6)); t(b, "silicone ring", (6.4, top - 2.4), (15, 6.7)); t(b, "PEEK stem, S1's own drawing,\nwithout its bores", (-3.5, -14), (-23.5, -36 + 3.2) if 0 else (-23.7, -29.5)); t(b, "wool", (8, -3), (21, -3)); t(b, "ball-pen spring, 2 N", (3, -22), (19, -27)); t(b, "web: the stem's stop; the nuts\nset the cap's height", (10, -8), (19, -14.5)); t(b, "strip, one nut: sets the force", (-4, -30), (2, -33.6))
for x in (a, b): x.set_aspect("equal"); x.axis("off")
b.set_title("The same, 5 times closer"); f.tight_layout(); f.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rig.png"), dpi=75)
