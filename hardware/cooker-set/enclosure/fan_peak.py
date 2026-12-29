"""What the two fans take from the 15 V adapter while they speed up. A plain sum; nothing is measured.
Run: ~/.local/share/temper/cadenv/bin/python -B fan_peak.py > fan_peak.txt    (the second part needs numpy and scipy)
A fan's power is its running power, 14.4 W x speed^3, and what its rotor needs to gain speed, J w dw/dt / efficiency. The maker gives no J and
no starting current for the 9GA0812P1G61. So: three J around a rotor of 40 to 50 mm and 60 to 120 g, and the fan's own current limit as a
multiple of its 1.2 A, none of them known. BOX_FAN_CLIMB and BOX_FAN_MIN are read from firmware/components/control/box_fans.h.
Adapter: Mean Well SGA60U15-P1J, 4 A, 60 W; over load at 110 to 200 % of it (66 W at the earliest) it switches off and tries again
(https://www.meanwell.com/Upload/PDF/SGA60U/SGA60U-SPEC.PDF, 2022-04-15)."""
import math, os, re
import air
H = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../firmware/components/control/box_fans.h")
con = lambda n: float(re.search(r"#define %s\s+([\d.]+)f" % n, open(H).read()).group(1))
CLIMB, LOW = con("BOX_FAN_CLIMB"), con("BOX_FAN_MIN")
W, RUN, EFF = air.FAN["rpm"] * math.pi / 30, 12.0 * air.FAN["amps"], 0.6     # rad/s, W, motor efficiency (assumed)
BUCK, REST = 0.85, 0.26 * 15      # the fans' 12 V supplies; W for everything else: both as bench-cooker/check_cooker.py counts them
ALL = REST + 2 * RUN / BUCK

def run(J, most, gentle, rest, tau=0.3, dt=0.002):
    """Highest adapter power, seconds to 95 %. rest: from standing still, else from the idle speed. The order climbs or jumps; the fan follows with tau, and draws `most` x its rated power at best."""
    x, o, t, top = (0.0 if rest else LOW), LOW, 0.0, 0.0
    while x < 0.95 and t < 60:
        o = min(1.0, o + CLIMB / o * dt) if gentle else 1.0
        need = max(0.0, (o - x) / tau) * J * W * W * max(x, 0.05) / EFF
        p = min(most * RUN, RUN * x ** 3 + need)
        x += max(0.0, p - RUN * x ** 3) * EFF / (J * W * W * max(x, 0.05)) * dt
        t += dt
        top = max(top, REST + 2 * p / BUCK)
    return top, t

def warm(late, dt=0.5):
    """Hottest copper on the power board after a START on a hot board, C: with full air at once, and with the fans held at their idle speed for `late` seconds.
    Before it: full power until settled in a 40 C kitchen, then the coil off while the fans slow down as box_fans.c does, 33 s. Full current from the first moment.
    Only half the laminate's heat capacity counts, so the copper warms faster than it can."""
    import json, numpy as np, scipy.sparse as sp, board
    from scipy.sparse.linalg import splu
    g = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cut/frame.json")))["AIR"]
    C = 0.5 * 1.6e-3 * 1850 * 1100 * board.G ** 2
    def air_at(speed, wall, coil):
        q = air.right_fan(g, speed)[1]
        rise = board.BOARD_W * (0.15 + 0.85 * (coil / 28) ** 2) / (air.RHO * air.CP * (q["lane"] + q["under"] + q["over"])) / 2
        h = board.under_h(q); h[board.LANE] = air.lane(q["lane"])[1]
        h += board.RAD + np.where(board.RELAY, 0, air.over(q["over"])[1] + board.RAD)
        t = np.full(h.shape, 45 + rise); t[board.PAST] = 45 + 4 * rise
        return splu((board.L + sp.diags(h[board.ON] * board.G ** 2 + C / dt)).tocsc()), (board.heat_map(wall, coil) + h * t * board.G ** 2)[board.ON].astype(float)
    def go(x, seconds, lu, p):
        top = x.max()
        for _ in range(int(round(seconds / dt))):
            x = lu.solve(p + C / dt * x); top = max(top, x.max())
        return x, top
    settled = board.temps(45, air.right_fan(g, 1.0)[1])[board.ON]
    x = settled
    for k in range(11):
        x, _ = go(x, 3, *air_at(max(LOW, 1 - 0.06 * (k + 1)), 0, 0))
    full, slow = air_at(1.0, 15, 28), air_at(LOW, 15, 28)
    _, a = go(x, 300, *full)
    y, b1 = go(x, late, *slow)
    _, b2 = go(y, 300, *full)
    return settled.max(), x.max(), y.max(), a, max(b1, b2)


if __name__ == "__main__":
    print("What the two fans take from the 15 V adapter while they speed up. A plain sum; nothing is measured.")
    print(f"Everything but the fans {REST:.1f} W; running at full speed {ALL:.0f} W. Adapter 60 W; it may switch off from 66 W on.\n")
    print("rotor's J     fan draws at most    from rest, gentle climb     START from idle, gentle     START as it was, a jump")
    print(" kg m2          x its 1.2 A         peak W   to 95 % s           peak W   to 95 % s          peak W   to 95 % s")
    for J in (2e-5, 4e-5, 7e-5):
        for most in (1.5, 2.0, 3.0):
            a, c, b = run(J, most, True, True), run(J, most, True, False), run(J, most, False, False)
            print("%5.0e            %3.1f                " % (J, most) + "          ".join("%5.0f%s    %5.1f" % (p, " *" if p > 65.5 else "  ", t) for p, t in (a, c, b)))
    lim = (60 - REST) * BUCK / 2 / RUN
    print(f"\n* over 66 W: the adapter may switch off for a moment. The controller then restarts and the cook ends; nothing heats meanwhile.")
    print(f"A fan that never draws over {lim:.1f} x its 1.2 A ({lim * 1.2:.1f} A) stays under 60 W whatever it is told. Measure one from rest all the same (OPEN.md H16).\n")
    late = 1.0 + (1 - LOW ** 2) / 2 / CLIMB
    s, x, y, a, b = warm(late)
    print(f"What the later air costs: the fans taken as idling for {late:.1f} s after START (the climb and 1 s), and the coil at 28 A, the wall at 15 A from the first moment.")
    print(f"Hottest copper, 40 C kitchen, K1 at 5 mohm: {s:.0f} C settled at full power; {x:.0f} after 33 s without the coil; {y:.0f} at the end of the {late:.1f} s;")
    print(f"the most in the 5 min after: {b:.1f} C, against {a:.1f} with full air at once. Limit 105.")
    import sink
    kg = 2700 * (0.133 * 0.077 * (sink.TB + 6e-3) + sink.NF * sink.TF * sink.HF * 0.133)
    print(f"Heatsink: {kg:.2f} kg of aluminium. With no air at all its 88 W warm it by {88 * late / kg / 900:.1f} K in that time.")
