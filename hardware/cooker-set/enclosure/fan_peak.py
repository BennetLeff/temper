"""What the two fans take from the 15 V adapter while they speed up. A plain sum; nothing is measured: python3 fan_peak.py > fan_peak.txt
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

def run(J, most, gentle, tau=0.3, dt=0.002):
    """Highest adapter power, seconds to 95 %. The order climbs or jumps; the fan follows with tau, and draws `most` x its rated power at best."""
    x, o, t, top = (0.0 if gentle else LOW), LOW, 0.0, 0.0
    while x < 0.95 and t < 60:
        o = min(1.0, o + CLIMB / o * dt) if gentle else 1.0
        need = max(0.0, (o - x) / tau) * J * W * W * max(x, 0.05) / EFF
        p = min(most * RUN, RUN * x ** 3 + need)
        x += max(0.0, p - RUN * x ** 3) * EFF / (J * W * W * max(x, 0.05)) * dt
        t += dt
        top = max(top, REST + 2 * p / BUCK)
    return top, t

if __name__ == "__main__":
    print(__doc__.strip().split("\n")[0])
    print(f"Everything but the fans {REST:.1f} W; running at full speed {ALL:.0f} W. Adapter 60 W; it may switch off from 66 W on.\n")
    print("rotor's J     fan draws at most    from rest, gentle climb     idle to full at once (START)")
    print(" kg m2          x its 1.2 A         peak W   to 95 % s           peak W   to 95 % s")
    for J in (2e-5, 4e-5, 7e-5):
        for most in (1.5, 2.0, 3.0):
            a, b = run(J, most, True), run(J, most, False)
            print("%5.0e            %3.1f                %5.0f     %5.1f             %5.0f%s    %5.1f" % (J, most, a[0], a[1], b[0], " *" if b[0] > 65.5 else "  ", b[1]))
    lim = (60 - REST) * BUCK / 2 / RUN
    print(f"\n* over 66 W: the adapter may switch off for a moment. The controller then restarts and the cook ends; nothing heats meanwhile.")
    print(f"The step at START stays under 60 W only if a fan never draws over {lim:.1f} x its 1.2 A ({lim * 1.2:.1f} A). That is the fan's own affair: the program")
    print("gives all the air at once as soon as anything heats. Measure one fan's current from 35 % to full (OPEN.md H16) before trusting it.")
