#!/usr/bin/env python3
"""s59 R3 against R2, every accepted case, by ../enclosure/board.py: the same air, parts and 1.35 for high frequency on both. Nothing here is measured.
R2 is r2_heat.npz, made by ../power-s59/copper.py from the board of commit 5026045f3. "guide": the printed air guide of ../enclosure/box.py, with all, half or none of what it is worked out to give.
"straps": the other way that was looked at, R2 with 8 x 1 mm straps in sleeves on sw_a, sw_b and from Q3 to Q6, soldered by hand and each taking 3/4 of its current; what is left in the pour heats it by the square.
Run: ~/.local/share/temper/cadenv/bin/python -B cures.py > cures.txt    (about 8 min)"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../enclosure"))
CASES = [("35 C, 15/28 A", 40, 1., {}), ("16.5/29.4 A", 40, 1., dict(wall=16.5, coil=29.4)), ("40 C, fans 90 %", 45, .9, {}), ("40 C, fans 80 %", 45, .8, {}), ("K1 10 mohm", 40, 1., dict(mohm=10.)),
         ("half air at K1", 40, 1., dict(strip=.5)), ("12 A, 40 C, 80 %", 45, .8 * (.35 + .65 * (12 / 28) ** 2), dict(wall=15 * (12 / 28) ** 2, coil=12.)),
         ("40 C, 80 %, 29.4 A", 45, .8, dict(wall=16.5, coil=29.4)), ("40 C, 80 %, 10 mohm", 45, .8, dict(mohm=10.)), ("25 C, 15/28 A", 30, 1., {})]            # two things wrong at once; the first full-power run


def table(name, straps):
    """Rows for the board whose heat map BOARD_HEAT names"""
    import air, board as b
    G = json.load(open(os.path.join(HERE, "../enclosure/cut/frame.json")))["AIR"]; fans = lambda s: air.right_fan(G, air.SPEED * s)[1]
    if straps:
        left = (1 - .75) ** 2; b.M = dict(b.M); b.M["q_sw_a"] = b.M["q_sw_a"] * left; b.M["q_sw_b"] = b.M["q_sw_b"] * left; b.M["q_leg"] = b.M["q_leg"] * (left * .93 + .07 * (1 + .75 ** 2))
    gains = ((0., "no guide"),) if name == "R2" and not straps else ((1., "guide"), (.5, "guide, half its gain"), (0., "no guide"))
    for b.GAIN, say in gains:
        o = [b.spots(b.temps(i, fans(s), share=s, **k), 1)[0] for _, i, s, k in CASES]; print(f"{name + (' with straps' if straps else '') + ', ' + say:34s}" + "".join(f"{t:10.1f} ({x:3.0f},{y:3.0f})" for t, x, y in o), flush=True)
    if not straps:
        for b.GAIN, say in ((gains[0]), *(((0., ", no guide"),) if name == "R3" else ())):
            for room, s in ((40, 1.), (45, 1.), (45, .9), (45, .8))[0 if b.GAIN == gains[0][0] else 3:]:
                f = lambda a: float(b.np.nanmax(b.temps(room, fans(s), share=s, coil=a))); lo, hi = 14., 33.
                for _ in range(8): m = (lo + hi) / 2; lo, hi = (m, hi) if f(m) <= 104 else (lo, m)
                print(f"  {name}, {say.strip(', ')}: {lo:.1f} A in the coil keep the copper at 104 C in a {room - 5} C kitchen with fans at {100 * s:.0f} %, the wall at 15 A; at 26.5 A it is at {f(26.5):.1f}")

if __name__ == "__main__":
    if len(sys.argv) > 1: table(sys.argv[1], "straps" in sys.argv); sys.exit()
    print("Hottest copper of s59, C (x, y), limit 105. 28 A in the coil and 15 from the wall unless said; 29.4 A goes with 16.5 from the wall. No guide: the top's bare 8 W/m2K")
    print(f"{'':34s}" + "".join(f"{n:>20s}" for n, *_ in CASES), flush=True)
    for name, f, *more in (("R2", "r2_heat.npz"), ("R2", "r2_heat.npz", "straps"), ("R3", "../enclosure/board_heat.npz")):
        subprocess.run([sys.executable, "-B", __file__, name, *more], env={**os.environ, "BOARD_HEAT": os.path.join(HERE, f)}, check=True)
