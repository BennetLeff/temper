#!/usr/bin/env python3
"""The prepared damper across C39 (DAMPER.md): its place checked against the box in 3D, its inductance, its warmth, and its drawing.
~/.local/share/temper/cadenv/bin/python damper.py > damper.txt     --draw writes damper.svg      --break moves it onto C201 and must fail
Board axes as in KiCad: x along the air, y to the front, mm. z from the board's top; the board's top is 11.6 over the base."""
import math, os, sys
import numpy as np
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, "../enclosure"), os.path.join(HERE, "../tank")]
OFF = 25 if "--break" in sys.argv else 0
TOP, T = 11.6, 1.6; UP = 10.0; Z = UP + T                               # the plate's underside and top
PLATE = [(97, 33), (127, 33), (127, 6), (133, -1), (152, -1), (152, 60), (97, 60)]
HOLES = {"H7": (128, 54), "H9": (142, 4)}
POST = {"bus_p": (82.8, 28.2), "hv_ret": (67.8, 28.2)}                  # C39's two holes
CAPS = {"Ca": (100, 118, 35.5, 44.5), "Cb": (100, 118, 48.5, 57.5)}; HIGH = 17.5; PIN = 7.5; MID = 109
RES = [19.5, 26, 32.5, 39]; BODY = (134, 146); RAIL = (130, 150); RZ = Z + 12; RAD = 1.95; ENDS = (18, 42)
C1, C2, R, N = 0.22e-6, 0.11e-6, 2.0, len(RES)
fails = []


def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text); ok or fails.append(text)


def boxes():
    b = {f"capacitor {n}": (*q, Z, Z + HIGH) for n, q in CAPS.items()}
    b.update({f"resistor {k + 1}": (*BODY, y - RAD, y + RAD, RZ - RAD, RZ + RAD) for k, y in enumerate(RES)})
    b.update({f"rail {k + 1}": (x - .5, x + .5, *ENDS, Z - 2, RZ + .5) for k, x in enumerate(RAIL)})
    b["wires to C39"] = (67, 97, 34, 37.6, UP, Z + 2); b["wires on the plate"] = (97, 151, 44.7, 48.3, Z, Z + 2); b["posts"] = (67, 83.6, 27.4, 29, 0, Z + 3)
    b["plate, front part"] = (97, 152, 33, 60, UP, Z); b["plate, leg"] = (127, 152, 6, 33, UP, Z); b["plate, rear part"] = (133, 152, -1, 6, UP, Z)
    return {n: (a + OFF, c + OFF, *q) if n not in ("wires to C39", "posts") else (a, c, *q) for n, (a, c, *q) in b.items()}


def inductance(path):
    """nH of a closed path of straight wires: [(point, point, share of the current)], thin-wire sums over pieces of 1 mm"""
    m, d, s = [], [], []
    for a, b, share in path:
        a, b = np.array(a, float), np.array(b, float); n = max(1, round(np.linalg.norm(b - a))); e = (b - a) / n
        m += [a + e * (k + .5) for k in range(n)]; d += [e] * n; s += [share] * n
    m, d, s = np.array(m), np.array(d), np.array(s); r = np.linalg.norm(m[:, None] - m[None], axis=2); l = np.linalg.norm(d, axis=1)
    np.fill_diagonal(r, 1); w = (d @ d.T) / np.maximum(r, 0.5); np.fill_diagonal(w, 2 * l * (np.log(2 * l / 0.5) - 1 + 0.5 / l))
    return 0.1 * (s @ w @ s)


assert abs(inductance([((0, 0, 0), (100, 0, 0), 1), ((100, 0, 0), (100, 100, 0), 1), ((100, 100, 0), (0, 100, 0), 1), ((0, 100, 0), (0, 0, 0), 1)]) / (0.8 * 100 * (math.log(100 / .5) - .774)) - 1) < .03     # a square of round wire, by the book


def path():
    zw = Z + 1.2; ch = (45.7, 47.3); (bx, by), (hx, hy) = POST["bus_p"], POST["hv_ret"]; w = lambda *p: [(a, b, 1) for a, b in zip(p, p[1:])]
    A, B = [[(MID + s * PIN, (CAPS[n][2] + CAPS[n][3]) / 2) for s in q] for n, q in (("Ca", (-1, 1)), ("Cb", (1, -1)))]
    cap = lambda p, q: w((*p, Z), (*p, Z + 5), (*q, Z + 5), (*q, Z))       # through the capacitor, at a third of its height
    out = w((bx, by, 0), (bx, by, zw), (bx, 35, zw), (95, 35, zw), (*A[0], zw), (*A[0], Z)) + cap(*A) + w((*A[1], Z), (*A[1], Z - 2), (*B[0], Z - 2), (*B[0], Z)) + cap(*B)
    out += w((*B[1], Z), (*B[1], zw), (MID - PIN, ch[1], zw), (RAIL[0], ch[1], zw), (RAIL[0], ENDS[1], zw), (RAIL[0], ENDS[1], RZ))
    left = 1.0; y = ENDS[1]
    for r in RES[::-1]:
        out += [((RAIL[0], y, RZ), (RAIL[0], r, RZ), left), ((RAIL[1], r, RZ), (RAIL[1], y, RZ), left), ((RAIL[0], r, RZ), (RAIL[1], r, RZ), 1 / N)]; left -= 1 / N; y = r
    return out + w((RAIL[1], ENDS[1], RZ), (RAIL[1], ENDS[1], zw), (RAIL[1], ch[0], zw), (99, ch[0], zw), (95, 36.6, zw), (hx, 36.6, zw), (hx, hy, zw), (hx, hy, 0), (bx, by, 0))


def place():
    import box
    solid = lambda q: box.B(*q[:4], q[4] + TOP, q[5] + TOP); middle = lambda s: s.bounding_box().center()
    def gap(s, q):                                                     # 0 as well when one lies wholly inside the other
        v = solid(q); c = v.bounding_box(); near = []
        for k in s.solids():
            d = k.bounding_box(); far = math.hypot(*[max(getattr(c.min, u) - getattr(d.max, u), getattr(d.min, u) - getattr(c.max, u), 0) for u in "XYZ"])
            near.append((far, k))
        best = 1e9
        for far, k in sorted(near, key=lambda n: n[0]):
            if far >= best: break
            best = min(best, 0 if v.is_inside(middle(k)) or k.is_inside(middle(v)) else k.distance_to(v))
        return best
    parts = {n: s for g in box.assembly() for n, s in g.items()}; b = boxes(); board = parts.pop("board_power")
    tall = [s for s in board.solids() if s.bounding_box().max.Z > TOP + .3]
    tall = [s for s in tall if math.hypot(middle(s).Y - 75.3, middle(s).X - 28.2) > 3]; print(f"The board's {len(tall)} taller parts, without C39, and {len(parts)} parts of the box, in 3D:")
    q = min((gap(s, v), n, s) for s in tall for n, v in b.items()); bb = q[2].bounding_box()
    check(q[0] >= 2, f"nearest part of the board: {q[0]:.1f} mm from {q[1]} (it stands at x {bb.min.Y:.0f} to {bb.max.Y:.0f}, y {bb.min.X:.0f} to {bb.max.X:.0f}), need 2")
    q = min((gap(s, v), n, m) for m, s in parts.items() if m not in ("board_standoffs", "lining") for n, v in b.items() if not (m == "tray_stacks" and n.startswith("plate"))); check(q[0] >= 2, f"nearest part of the box: {q[2]}, {q[0]:.1f} from {q[1]}, need 2 (metal below)")
    hot = {n: v for n, v in b.items() if n.startswith("resistor")}
    for what, group in (("the box", parts.items()), ("the board", [(f"part at x {s.bounding_box().center().Y:.0f}, y {s.bounding_box().center().X:.0f}", s) for s in tall])):
        q = min((gap(s, v), n, m) for m, s in group for n, v in hot.items()); check(q[0] >= 10, f"the resistors' nearest part of {what}: {q[2]}, {q[0]:.1f}, need 10")
    q = min((solid(v).distance_to(solid(c)), n) for n, v in hot.items() for m, c in b.items() if m[:3] in ("cap", "pla")); check(q[0] >= 9.9, f"the resistors to the damper's own capacitors and plate: {q[0]:.1f}, need 10")
    live = {n: v for n, v in b.items() if not n.startswith("plate")}
    now = min(s.distance_to(parts["clamp_bar"]) for s in tall if s.bounding_box().min.X > 8)
    for m in ("heatsink", "bar_screws", "shield"):
        q = min((gap(parts[m], v), n) for n, v in live.items()); check(q[0] >= 8, f"live parts to the earthed {m}: {q[0]:.1f} from {q[1]}, need 8")
    q = min((gap(parts["clamp_bar"], v), n) for n, v in live.items() if n != "posts"); check(q[0] >= 8, f"live parts to the earthed clamp bar: {q[0]:.1f} from {q[1]}, need 8")
    q = gap(parts["clamp_bar"], b["posts"]); check(q >= 6, f"but the two posts, which stand in C39's holes: {q:.1f}, need 6, and a sleeve; the board's own nearest part stands {now:.1f} from that bar")
    q = min((gap(parts["lining"], v), n) for n, v in b.items()); print(f"     free up to the plastic roof: {q[0]:.0f}, over {q[1]}")


def warmth(line):
    import bus_caps as c
    f = np.arange(36e3, 55.1e3, 500); q = math.radians(60); worst = {}
    for name, cap, n, L in (("as built", C2, N, line), ("60 nH", C2, N, 60), ("200 nH", C2, N, 200), ("one capacitor shorted", C1, N, line), ("one resistor off", C2, N - 1, line), ("no damper", 0, N, 0)):
        a, h = map(np.array, zip(*(c.work(29.4, x, q, damp=(cap, R / n, L * 1e-9) if cap else None) for x in f)))
        worst[name] = h[:, 6].max(), a[:, 6].max(); print(f"     {name:22s} hardest worked film {a[:, 2:6].max():.1f} A, {h[:, 2:6].max():2.0f} K | C5, C6 {h[:, :2].max():2.0f} K" + (f" | damper {a[:, 6].max():.1f} A, {h[:, 6].max():.1f} W, {h[:, 6].max() / n:.2f} W a resistor" if cap else ""))
    g = c.ring(damp=(C2, R / N, line * 1e-9)); print(f"     ringing with it: {g[0] / 1e6:.1f} MHz, falls to 37 % in {1e6 * g[1]:.1f} us, against {1e6 * c.ring()[1]:.1f} without")
    return worst


def draw():
    s, ox, oy = 7, -58, 12; X, Y = lambda x: (x + ox) * s, lambda y: (y + oy) * s; o = []
    rect = lambda x0, x1, y0, y1, fill, more="": o.append(f'<rect x="{X(x0):.0f}" y="{Y(y0):.0f}" width="{(x1 - x0) * s:.0f}" height="{(y1 - y0) * s:.0f}" fill="{fill}" stroke="#333" {more}/>')
    text = lambda x, y, t, size=13, a="middle": o.append(f'<text x="{X(x):.0f}" y="{Y(y):.0f}" font-size="{size}" text-anchor="{a}">{t}</text>')
    line = lambda pts, col, w=5: o.append(f'<polyline points="{" ".join(f"{X(x):.0f},{Y(y):.0f}" for x, y in pts)}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')
    dot = lambda x, y, r, fill="#222": o.append(f'<circle cx="{X(x):.0f}" cy="{Y(y):.0f}" r="{r}" fill="{fill}" stroke="#333"/>')
    text(60, -9, "From above, in the board's own x and y (mm). Air from left to right. The board's rear edge and the heatsink are at the top.", 14, "start")
    o.append(f'<polygon points="{" ".join(f"{X(x)},{Y(y)}" for x, y in PLATE)}" fill="#f3e9c6" stroke="#333" stroke-width="2"/>')
    rect(60, 119.5, 12, 21.5, "#bbb"); rect(111, 120, 21.5, 26, "#bbb"); text(88, 17.5, "clamp bar of the transistors: earthed metal")
    for n, (x, y) in HOLES.items(): dot(x, y, 11, "#fff"); text(x + (3 if n == "H7" else -3), y + 3.6, f"{n}: 3.2 mm at {x}, {y}", 12)
    rect(66, 84.6, 23.4, 33, "#eee", 'stroke-dasharray="4"'); text(75.3, 26.4, "C39, new, 6 mm up", 12)
    for n, q in CAPS.items(): rect(*q, "#cfe0f2"); text(MID, (q[2] + q[3]) / 2 + .8, f"{n} 0.22 uF")
    for y in RES: line([(RAIL[0], y), (RAIL[1], y)], "#777", 3); rect(*BODY, y - RAD, y + RAD, "#e9b9a8"); text(140, y + .7, "2 ohm", 12)
    a, b = [(q[2] + q[3]) / 2 for q in CAPS.values()]; red, blue, mid = "#c22", "#25a", "#a3a"; e = ENDS
    line([POST["bus_p"], (82.8, 35), (95, 35), (MID - PIN, a)], red); line([(MID + PIN, a), (MID + PIN, b)], mid); line([(MID - PIN, b), (MID - PIN, 47.4), (RAIL[0], 47.4), (RAIL[0], e[0])], mid)
    line([POST["hv_ret"], (67.8, 36.4), (95, 36.4), (98.5, 45.7), (RAIL[1], 45.7), (RAIL[1], e[0])], blue)
    for (x, y), n in zip(POST.values(), POST): dot(x, y, 6); text(x, 39, f"C39.{1 if n == 'bus_p' else 2} {n}", 12)
    for x in RAIL:
        for y in e: dot(x, y, 4)
    for q in (a, b):
        for k in (-1, 1): dot(MID + k * PIN, q, 4)
    for x0, x1, y in ((97, 152, 63), (127, 152, -3)): line([(x0, y), (x1, y)], "#333", 1); text((x0 + x1) / 2, y - .5, f"{x1 - x0}")
    line([(155, -1), (155, 60)], "#333", 1); text(157, 30, "61"); line([(94, 38), (94, 60)], "#333", 1); line([(94, 33), (94, 34)], "#333", 1); text(91.5, 52, "27")
    text(60, 66.5, "Red: plus. Blue: minus. Violet: between; the link of the two capacitors runs under the plate. Wires 1.0 mm in PTFE sleeve.", 13, "start"); text(60, 68.8, f"Plate: G10 or FR-4, {T} thick, underside {UP:.0f} over the board. Rear corner cut 6 x 7.", 13, "start"); text(60, 71.1, f"Capacitor holes: x {MID - PIN}, {MID + PIN}; y {a:.0f}, {b:.0f}. Rail holes: x {RAIL[0]}, {RAIL[1]}; y {e[0]}, {e[1]}. All 1.2 mm.", 13, "start")
    y0 = 76; k = lambda z: y0 + 34 - z / 1.6                                # the side view, squeezed in height
    text(60, y0 - 1, "From the front (heights squeezed; mm over the board)", 14, "start"); rect(60, 156, k(0), k(-1.6), "#9c9"); rect(97, 152, k(Z), k(UP), "#f3e9c6"); rect(60, 156, k(51.9), k(50.4), "#ddd")
    rect(*BODY, k(RZ + RAD), k(RZ - RAD), "#e9b9a8"); [line([(x, k(Z)), (x, k(RZ)), (BODY[0 if x < 140 else 1], k(RZ))], "#777", 3) for x in RAIL]; rect(100, 118, k(Z + HIGH), k(Z), "#cfe0f2")
    [rect(x - 3, x + 3, k(UP), k(0), "#eee") for x in (128, 142)]; rect(139, 145, k(50.4), k(RZ + RAD), "#eee", 'opacity="0.6"'); rect(66, 84.6, k(24), k(6), "#eee", 'stroke-dasharray="4"')
    line([(82.8, k(0)), (82.8, k(Z + 2)), (101, k(Z + 1.2))], red); line([(67.8, k(0)), (67.8, k(Z + 1))], blue); text(142, k(44), "H9", 12); text(128, k(4), "H7", 12)
    for z, t in ((50.4, "roof 50.4"), (Z + HIGH + 1, f"top {Z + HIGH:.1f}"), (RZ - 1.5, f"{RZ:.1f}"), (UP, "10"), (0, "0")): text(157, k(z) + .8, t, 12, "start")
    w, h = X(170), Y(k(0) + 5)
    open(os.path.join(HERE, "damper.svg"), "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h:.0f}" font-family="sans-serif"><rect width="100%" height="100%" fill="#fff"/>' + "\n".join(o) + "</svg>\n")


if __name__ == "__main__":
    print("The damper of DAMPER.md: two capacitors in series, four resistors side by side, on a plate over the board. Not fitted, not built, not measured\n"); place()
    wire = inductance(path()); res = 108 / N
    print(f"\nInductance: {wire:.0f} nH by the shape of the wires, posts, pins and rails; {res:.0f} more at most inside the resistors (Vishay's curve: a 1.2 ohm one has 1.35 times its resistance at 1.6 MHz; all of that taken as inductance is 108 nH)")
    total = wire + res; print(f"     together {total:.0f}; the capacitors' own is in the shape. 60 to 200 is tried below, at 29.4 A in the coil"); check(total <= 200, "within what is tried")
    w = warmth(round(total)); each, off = w["as built"][0] / N, w["one resistor off"][0] / (N - 1); most = max(v[1] for n, v in w.items() if n[:2] != "no"); most_w = max(v[0] for n, v in w.items() if n in ("as built", "60 nH", "200 nH")) / N
    air = 69; print(f"\nWarmth, in {air} C of air, the most MAINS-S57.md allows beside C38 to C41")
    check(air + 75 * off <= 220, f"resistors {air + 75 * most_w:.0f} C at their hottest point, {air + 75 * off:.0f} with one off; Vishay allows 220 (75 K per W, for one alone)")
    own = 20 * (most / 4) ** 2; check(air + own + 5 <= 105, f"capacitors: all of {most:.1f} A goes through each. 4 A at 1.8 MHz is taken as 20 K (TDK: 6.8 A at 100 kHz; its curves end at 1 MHz): {own:.0f} K, and 5 for the resistors beside them: {air + own + 5:.0f} C, TDK allows 110")
    print(f"     TRIP-TEST.md's bound with its {C2 * 1e6:.2f} uF: {481 * math.sqrt(1 + 1.1 * C2 / 22.44e-6):.0f} A at 95 V, of 495")
    k = 198 * N / R; print(f"\nBoth capacitors shorted at once: {k:.0f} A through the resistors at 198 V. One shorted: none")
    g = 55 * 27 + 25 * 34 - 21; m = g * T * 1.85e-3 + 2 * 18 * 9 * 17.5 * 1.3e-3 + 6; print(f"Weight about {m:.0f} g on two M3 nylon screws; in a drop of 50 g it pulls {m * 1e-3 * 9.81 * 50:.0f} N")
    if "--draw" in sys.argv: draw()
    sys.exit(1 if fails else 0)
