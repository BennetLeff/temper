#!/usr/bin/env python3
"""What current does the cooker draw from the wall, and does the firmware read its true rms? Everything here is calculated.

Part 1 reads the sensor's circuit off the boards. Part 2 works out the line current in time: mains with its own distortion and
impedance, the filter capacitors and choke, the bridge rectifier, 20.4 uF of film capacitor and the coil circuit as a load that
follows the bus. Part 3 feeds that current through the sensor's circuit into the firmware's own wall_current.c, compiled here.
Needs cc and numpy. About 20 s. Run: python3 wall_wave.py > wall_wave.txt      --break: without the firmware's correction, must fail
--bus 0.9 or 1.1: the bus capacitors at that end of their tolerance"""
import re, subprocess, sys, tempfile
from itertools import product
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent
FW = HERE.parents[2] / "firmware/components/power"
HDR = (FW / "include/wall_current.h").read_text()
macro = lambda k: float(re.search(rf"#define {k}\s+([\d.e-]+)f", HDR)[1])
OUTSIDE = float(re.search(r"wall_outside_a = ([\d.]+)f", (FW / "n21_binding.c").read_text())[1])
RATE = 2.5e6 / int(2.5e6 // 80000) / 10    # samples a second: the ADC driver cuts 80 MHz / 16 / 2 / 80000 = 31.25 to 31 (IDF 5.3.6, adc_hal.c); ten slots
GATE = float(re.search(r"WALL_DRIFT_MAX = ([\d.]+)", (HERE.parent / "bringup.py").read_text())[1])
FAILED = []


def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    FAILED.extend([] if ok else [text])


def values(board):
    """Reference -> value, off a KiCad board file. Parts not fitted are left out."""
    out = {}
    for f in board.read_text().split("\n\t(footprint ")[1:]:
        r, v = (re.search(rf'"{k}" "([^"]+)"', f) for k in ("Reference", "Value"))
        if r and v and not re.search(r"\(attr[^)]*\bdnp\b", f): out[r[1]] = v[1]
    return out


# ---------------------------------------------------------------- 1. the sensor's circuit
P, K = values(HERE.parent / "power-s59/board/section.kicad_pcb"), values(HERE.parent / "controller-r8via/board/controller.kicad_pcb")
PART = {"RC1206FR-07100RL": 100, "0603WAF1001T5E": 1e3, "RC0603FR-0741K2L": 41.2e3, "CL21A106KAYNNNE": 10e-6, "RC0603FR-0710KL": 10e3,
        "RT0603BRD0747KL": 47e3, "RC0603FR-07100KL": 100e3, "GRM1885C1H103JA01D": 10e-9, "CC0603KRX7R9BB104": 100e-9, "R463N410050N1K": 1e-6, "B32676G1106K": 10e-6, "B32652A0104K000": 100e-9,
        "AC1020": 1000, "B82726S2203A020": 18e-6}                        # the last two: turns; stray inductance, TDK's typical figure
p, k = (lambda r: PART[P[r]]), (lambda r: PART[K[r]])
RB = 1 / (1 / p("R148") + 1 / p("R149"))


def scale(f, tol=1.0):
    """mV at the controller's pin per amp in the wire, complex; tol multiplies the filter capacitor."""
    w = 2j * np.pi * np.maximum(f, 1e-3)
    zc = 1 / (w * k("C72") * tol)
    node, mid = 1 / (1 / k("R93") + 1 / (k("R94") + zc)), 1 / (1 / p("R151") + w * (p("C180") + p("C181")))
    return 1e3 / p("T2") * RB * node / (RB + p("R150") + mid + node) * zc / (k("R94") + zc)


tau = k("C72") * (k("R94") + 1 / (1 / k("R93") + 1 / (RB + p("R150"))))
print(f"1. The sensor's circuit, off the two boards: {RB:.0f} ohm load, then one pole of {tau * 1e3:.3f} ms ({1 / (2 * np.pi * tau):.0f} Hz). The capacitor is a 5 % C0G part, R94 1 %.")
print("   mV per A at          60    180    300    420    540 Hz")
for t in (0.94, 1.0, 1.06):
    print(f"   capacitor {100 * (t - 1):+4.0f} %  " + "".join(f"{abs(scale(60. * h, t)):7.2f}" for h in (1, 3, 5, 7, 9)))
check(abs(macro("WALL_FILTER_S") / tau - 1) < 0.005, f"the firmware corrects for {macro('WALL_FILTER_S') * 1e3:.3f} ms")
check(abs(macro("WALL_MV_PER_A") / abs(scale(60.0)) - 1) < 0.002, f"and divides by {macro('WALL_MV_PER_A')} mV per A, the figure at 60 Hz")
check(abs(macro("WALL_FS_HZ") / RATE - 1) < 1e-4, f"and takes the ADC's real {RATE:.1f} samples a second, not the 8000 asked for")

# ---------------------------------------------------------------- 2. the line current
CX, CB, LK = p("C1"), p("C5") + p("C6") + sum(p(f"C{n}") for n in range(38, 42)), p("L1")
if "--bus" in sys.argv: CB *= float(sys.argv[sys.argv.index("--bus") + 1])
assert p("C2") == CX
DT, N, W60 = 1e-6, 16667, 2 * np.pi / 16667
ADAPTER = ((3.0, 100e-6), (1.5, 150e-6))                                # its series resistance and capacitor: assumed, a common and a peaky one
MAINS = {"sine": (0, 0, 0), "flat 5 %": (.04, -.03, .01), "flat 8 %": (.065, -.045, .015), "peaked 5 %": (-.04, .03, -.01)}   # 3rd, 5th, 7th
_r = np.random.default_rng(1)
for j in range(4):                                                      # 8 % of distortion with any phases
    a = _r.random(3) + 0.2
    MAINS[f"8 % mix {j + 1}"] = tuple(0.08 * a / np.hypot.reduce(a) * np.exp(1j * _r.uniform(0, 2 * np.pi, 3)))


def line(V, n, I0, Lg, ad, h, cycles=4, P_AD=51.0):
    """One settled line cycle per case, in steps of 1 us: current through T2, the adapter's, the bus. Load current: I0 x (bus / crest) ^ n.
    P_AD: watts after the adapter's rectifier; 51 is about 55 at the plug."""
    m = len(V)
    Lg, (Ra, Ca) = np.asarray(Lg), np.array([ADAPTER[int(i)] for i in ad]).T
    ig, vx, il, vy, lag = np.zeros((5, m))
    vb, va, vp = np.full(m, 20.0), 1.3 * V, 1.3 * V
    crest = np.sqrt(2) * V / np.sqrt(1 + (abs(h) ** 2).sum(1))
    on, out = np.zeros(m, bool), np.zeros((3, N, m))
    for j in range(cycles * N):
        x = W60 * j
        vs = crest * (np.sin(x) + (abs(h) * np.sin(np.array([3, 5, 7]) * x + np.angle(h))).sum(1))
        ia = np.maximum(abs(vx) - 2 - va, 0) / Ra; va += DT / Ca * (ia - P_AD / va); ia *= np.sign(vx)
        ip = np.maximum(abs(vy) - 2 - vp, 0) / 8; vp += DT / 47e-6 * (ip - 10 / vp); ip *= np.sign(vy)   # the board's own 24 V supply, 10 W assumed
        ig += DT / Lg * (vs - 0.3 * ig - vx); it = ig - ia
        vx += DT / CX * (it - il); il += DT / LK * (vx - vy - 0.05 * il)
        s = np.where(vy >= 0, 1.0, -1.0); d = il - ip
        lag += DT / 60e-6 * (I0 * (vb / (np.sqrt(2) * V)) ** n - lag)   # the coil's current builds and dies in about 60 us
        load = np.where(vb > 0.5, lag, 0)
        dv = (s * d - load) / (CX + CB)
        on = (abs(vy) - 2 >= vb - 1e-9) & (CB * dv + load > 0)          # the bridge conducts: C2 and the bus move together
        vb = np.maximum(np.where(on, vb + DT * dv, vb - DT * load / CB), 0)
        vy = np.where(on, s * (vb + 2), vy + DT / CX * d)
        if j >= (cycles - 1) * N: out[:, j - (cycles - 1) * N] = it, ia, vb
    return out


EXP = {0.7: "V^1.7", 1.0: "V^2", 1.4: "V^2.4", 2.0: "V^3"}
CASES = [(v, n, a, l, d, m) for v, n, a, l, d, m in product((108., 120., 132.), EXP, (14.3,), (100e-6, 800e-6), (0, 1), MAINS)]
CASES += [(120., n, a, 100e-6, 0, m) for n, a, m in product(EXP, (7., 3.), MAINS)]
V, n_, amps, Lg, ad = (np.array([c[i] for c in CASES], float) for i in range(5))
H = np.array([MAINS[c[5]] for c in CASES], complex)
rms = lambda x: np.sqrt((x ** 2).mean(-2))
I0 = amps * np.sqrt(2)
it, ia, vb = line(V, n_, I0, Lg, ad, H, 3)
it, ia, vb = line(V, n_, I0 * amps / rms(it), Lg, ad, H)
true, cord, full = rms(it), rms(it + ia), amps > 14
A = abs(np.fft.rfft(it, axis=0)) / N * np.sqrt(2)
print(f"""
2. The line current. {CX * 1e6:.0f} uF each side of the choke ({LK * 1e6:.0f} uH stray), {CB * 1e6:.1f} uF on the bus: at 14.3 A the bus falls to {vb[:, full].min(0).min():.0f} to {vb[:, full].min(0).max():.0f} V at each zero, so the
   current follows the voltage like a resistor's. What bends it is the mains' own distortion and the pan. How power grows with voltage:
   V^2 is a linear pan. Iron driven into saturation takes about V^2.4 (inferred: its loss goes as current^1.5; at 30 degrees of lag that
   gives V^2.4). V^3 and V^1.7 are taken as the ends of the range. No pan was measured. The firmware has no burst or skip mode in use
   (n21_binding.c leaves burst_enabled off) and changes frequency by at most 0.4 % each half cycle, so half cycles do not differ much.
   Mains impedance 0.3 ohm with 100 or 800 uH; 800 stands for the bench's two transformers.""")
pf = np.fft.rfft(it, axis=0)[1].imag * -1 / N * np.sqrt(2) / true         # with clean mains: share of volts x amps that is power
print("   mains 120 V, 100 uH      pan   board A | 3rd   5th   7th   9th  11th, rest: % of 60 Hz | crest | power factor | adapter adds to the cord, A")
for i, c in enumerate(CASES):
    if c[0] == 120 and c[3] == 100e-6 and c[4] == 0 and (c[5][0] in "sfp" and (c[2] > 14 or c[5] == "sine" and c[1] in (1.0, 2.0))):
        r = A[:, i] / A[1, i] * 100
        print(f"   {c[5]:22s} {EXP[c[1]]:6s} {true[i]:6.2f}   |" + "".join(f"{r[h]:5.1f} " for h in (3, 5, 7, 9, 11)) + f"{np.hypot.reduce(r[12:]):5.1f}               | {abs(it[:, i]).max() / true[i]:5.2f} | {f'{pf[i]:.3f}' if c[5] == 'sine' else '    -':12s} | {cord[i] - true[i]:6.2f}")

# ---------------------------------------------------------------- 3. through the sensor into the firmware
RUN = r"""
#include "wall_current.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
/* stdin: points per cycle, cases, noise mV, fs_hz for the correction; then the tables. Out: lowest, mean, highest reading over start phases. */
static unsigned s = 1; static double u(void) { s = s * 1103515245u + 12345u; return (s >> 16 & 0x7fff) / 32768.0; }
int main(void)
{
    int m, n; float noise, fs;
    if (scanf("%d %d %f %f", &m, &n, &noise, &fs) != 4 || getchar() != '\n') return 1;
    float *t = malloc(sizeof *t * (m + 1));
    while (n--) {
        if (fread(t, sizeof *t, m, stdin) != (size_t)m) return 1;
        t[m] = t[0];
        double lo = 1e9, hi = 0, sum = 0; int c = 0;
        for (int ph = 0; ph < 4; ph++) {
            wall_t w = {0}; wall_unfilter_t f = {.fs_hz = fs}; double at = ph * 0.25;
            for (int k = 0; k < 90; k++) {
                wall_sum_t h = {0};
                for (double end = (k + 1) * RATE / 120 + 8e-4 * RATE * u(); at < end; at++) {          /* a half closes up to 0.8 ms late */
                    double x = at * 60 / RATE; x = (x - floor(x)) * m; int j = (int)x; double g = 0;
                    if (noise > 0) for (int q = 0; q < 12; q++) g += u() - 0.5;
                    wall_sum_add(&h, &f, (float)lrint(1540 + t[j] + (x - j) * (t[j + 1] - t[j]) + noise * g));
                }
                float a; if (wall_close(&w, &h, 0, &a) == WALL_OK && k > 40) { if (a < lo) lo = a; if (a > hi) hi = a; sum += a; c++; }
            }
        }
        printf("%.6f %.6f %.6f\n", lo, sum / c, hi);
    }
    return 0;
}
"""
TMP = tempfile.TemporaryDirectory()
(Path(TMP.name) / "run.c").write_text(RUN)
subprocess.run(["cc", "-O2", f"-DRATE={RATE}", "-I", str(FW / "include"), "-o", TMP.name + "/run", TMP.name + "/run.c", str(FW / "wall_current.c"), "-lm"], check=True)


def read(i, tol, noise=0.0, fs=0.0):
    """Amps the firmware reads, untrimmed: rows lowest, mean, highest. fs 1e-6 switches its correction off."""
    F = np.fft.rfft(i, axis=0)
    F *= scale(60.0 * np.arange(len(F)), tol)[:, None]; F[0] = 0
    mv = np.fft.irfft(F, N, axis=0)[::4]
    o = subprocess.run([TMP.name + "/run"], input=f"{len(mv)} {mv.shape[1]} {noise} {fs}\n".encode() + mv.T.astype("f4").tobytes(), capture_output=True, check=True).stdout
    return np.array(o.split(), float).reshape(-1, 3).T


x = np.arange(N) * W60
syn = np.stack([np.sin(x), np.sin(x) ** 3, np.sin(x) ** 5], 1); syn *= 15.05 / rms(syn)
cal = next(i for i, c in enumerate(CASES) if c == (120., 1.0, 14.3, 100e-6, 0, "sine"))      # the trim is taken on this one
TOL, DRIFT = (0.94, 1.0, 1.06), (0.99, 1.0, 1.01)                         # C0G 5 % and R94 1 %; then over 60 K: 0.3 % for C0G, 0.6 % for R94 (100 ppm/K)


def sweep(fs, DRIFT=DRIFT):
    """Relative error, lowest and highest over the start phases: (tolerance, drift, case); the last three cases are the synthetic shapes."""
    both, truth = np.concatenate([it, syn], 1), np.concatenate([true, rms(syn)])
    out = np.zeros((3, len(DRIFT), 2, len(truth)))
    for a, t in enumerate(TOL):
        trim = true[cal] / read(it[:, [cal]], t, fs=fs)[1, 0]
        for b, d in enumerate(DRIFT):
            r = read(both, t * d, fs=fs)
            out[a, b] = r[[0, 2]] * trim / truth - 1
    return out


OFF = 1e-6
old, new = sweep(OFF), sweep(0.0)
if "--break" in sys.argv: new = old
far = sweep(OFF if "--break" in sys.argv else 0.0, (1.02,))                                 # twice what the parts allow
kind = {"full load, V^1.7 to V^2.4": full & (n_ < 2), "full load, V^3": full & (n_ == 2), "7 A": amps == 7, "3 A": amps == 3}
kind = {k_: np.append(v, [False] * 3) for k_, v in kind.items()}
kind |= {f"stress: sine{s_}": np.arange(len(true) + 3) == len(true) + j for j, s_ in enumerate((" itself", " cubed", " to the fifth"))}
print(f"""
3. The firmware's reading against the true rms, in %. {full.sum()} cases at 14.3 A: 108, 120 and 132 V, the four pans, eight kinds of mains, two mains
   impedances, two adapters; four sampling phases, halves closed up to 0.8 ms late, whole millivolts. One trim, taken at 120 V on clean mains with
   a linear pan. "Capacitor": any C72 and R94 within 6 % together, trimmed as they are. "Drift": moved 1 % since the trim, all they can do.
                                 |        before the correction                  |        with it, as the firmware is now
                                 | capacitor           | and drift             | capacitor           | and drift""")
for name, m in kind.items():
    print(f"   {name:29s} |" + " |".join("".join(f" {e[..., 0, m].min() * 100:+7.2f} to {e[..., 1, m].max() * 100:+5.2f} " for e in (z[:, 1], z)).replace("  ", " ", 0) for z in (old, new)))
print("   15.05 A true rms, capacitor at nominal:  " + "; ".join(f"sine{s_} read {15.05 * (1 + old[1, 1, :, len(true) + j].mean()):.2f}, now {15.05 * (1 + new[1, 1, :, len(true) + j].mean()):.2f}" for j, s_ in enumerate(("", " cubed", " to the fifth"))) + " A")
real = np.append(full, [False] * 3)
span = lambda m: f"{far[:, 0, 0][:, m].min() * 100:+.2f} to {far[:, 0, 1][:, m].max() * 100:+.2f}"
print(f"""   Filter 2 % slower than when it was trimmed, twice what it can move, any capacitor, with the correction: full load, V^1.7 to V^2.4 {span(kind["full load, V^1.7 to V^2.4"])};
   V^3 {span(kind["full load, V^3"])}; sine to the fifth {span(kind["stress: sine to the fifth"])}. Within the 2 % allowed.""")
wave, low = -new[:, 1, 0][:, real].min() * 100, -new[:, :, 0][..., real].min() * 100
stress, stress_d = -new[:, 1, 0][:, -3:].min() * 100, -new[:, :, 0][..., -3:].min() * 100
CT = 0.3
err = macro("WALL_ERROR") * 100
print(f"""
4. What the {err:.1f} % allowance has to cover, reading too low, all added up:
   {wave:.2f}  waveform, with any capacitor in tolerance (part 3)
   {low - wave:.2f}  the filter 1 % slower than when it was trimmed: C0G and R94 over 60 K
   {CT:.2f}  the transformer, 12 to 15 A. Its data sheet: 0.097 V/A at 2 A and 0.100 at 20 A, 100 ohm load, 50/60 Hz only. The rest is inferred: README.md
   not in here: the wall meter's own error. MAINS-S57.md has it added to the figure that is entered""")
check(low + CT <= err, f"together {low + CT:.2f} %, within {err:.1f} %")
check(stress + CT <= err, f"the synthetic shapes: {stress + CT:.2f} % with any capacitor. With the 1 % drift as well {stress_d + CT:.2f} %")
check(100 * (GATE - 1) + wave + CT <= err, f"so 15 A waits for a comparison with the meter, cold and hot (MAINS-S57.md part 3): it may show {100 * (GATE - 1):.1f} % low at most; with the waveform and the transformer that is {100 * (GATE - 1) + wave + CT:.2f} %")
nz = [read(it[:, [cal]], 1.0, noise=s_)[1, 0] / read(it[:, [cal]], 1.0)[1, 0] - 1 for s_ in (4.0, 8.0)]
nz0 = [read(it[:, [cal]] * 0, 1.0, noise=s_)[1, 0] for s_ in (4.0, 8.0)]
print(f"   Noise on the ADC's samples only makes it read high: 4 and 8 mV rms give {100 * nz[0]:+.2f} and {100 * nz[1]:+.2f} % at 14.3 A, and {nz0[0]:.1f} and {nz0[1]:.1f} A with no current at all.")

# ---------------------------------------------------------------- 5. the cord
fi = np.flatnonzero(full)
add = (cord - true)[fi]
print(f"""
5. The cord: board and 15 V adapter together. The adapter takes its current in pulses at the crest, where the board's is highest too: it adds
   {add[(V[fi] == 120)].min():.2f} to {add[V[fi] == 120].max():.2f} A at 120 V and up to {add.max():.2f} A at 108 V to the cord's rms at 14.3 A, not the 55 W / 108 V = 0.51 A of a resistor. The firmware adds {OUTSIDE:.2f}.""")
worst = lambda z, o: (15 * cord[fi] / ((true[fi] * (1 + z[..., 0, :][..., fi]) * (1 - CT / 100) + o) * (1 + err / 100))).max()
hold = lambda z: 15 * cord[fi] / ((true[fi] * (1 + z[1, 1].mean(0)[fi]) + OUTSIDE) * (1 + err / 100))
held = worst(new, OUTSIDE)
print(f"   Held at 15 A by the firmware, the cord really carries {hold(new).min():.2f} to {hold(new).max():.2f} A with everything nominal, {held:.2f} A at worst\n   (capacitor, drift, transformer, lowest reading, all at once). Before the correction, and with 0.52 A for the adapter: {worst(old, 0.52):.2f} A.")
print(f"   With the filter 2 % slower than at the trim, all else at worst: {worst(far, OUTSIDE):.2f} A.")
print("   The adapter's own power decides the rest. At 108 V, with all the pans, mains and both adapters of part 2, it adds")
more = [i for i in range(len(true)) if full[i] and V[i] == 108]
clean = [CASES[i][5] == "sine" for i in more]
for w_ in (50.0, 56.3, 62.7):
    a, b, _ = line(V[more], n_[more], I0[more] * amps[more] / true[more], Lg[more], ad[more], H[more], P_AD=w_)
    plug = (b * np.sin(x)[:, None]).mean(0)[clean] * 108 * np.sqrt(2)
    extra = rms(a + b) - rms(a)
    print(f"     {plug.mean():3.0f} W from the wall: {extra.min():.2f} to {extra.max():.2f} A" + ("" if extra.max() <= OUTSIDE else f"    more than the {OUTSIDE:.2f} A allowed: the cord could carry {held + extra.max() - OUTSIDE:.2f} A"))
print("   So the allowance holds up to 55 W. The adapter is rated 4 A at 15 V, 60 W or about 69 W from the wall; whether the cooker ever takes that is not measured: OPEN.md H21.")
check(held <= 15.0, "never over 15.0 A true rms while held, if the filter moves 1 % at most and the adapter takes 55 W at most. The loop's own hunting comes on top: OPEN.md H14")
print("FAIL" if FAILED else "ALL PASS")
raise SystemExit(bool(FAILED))
