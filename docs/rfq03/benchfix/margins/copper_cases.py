# Temperature cases from the Joule maps. usage: copper_cases.py geo.json maps.npz
# Two input-current cases: 10 A rms (default cap, J1 cULus Group D) and 12.6 A rms (1,440 W at 120 V, PF 0.95).
import os, sys, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from electrothermal import *
import electrothermal as E
G = load(sys.argv[1]); maps = dict(np.load(sys.argv[2])); B = Board(G, maps)
AMB, LIMIT = 40.0, 105.0
I10, I14 = 10.0, 12.6

def worst(It, h, Iin=I10, **kw):
    out = None
    for supply in ("bulk", "film"):
        T, parts = B.solve(It, Iin, h, supply=supply, amb=AMB, **kw)
        if T is None: return None, None, supply
        if out is None or T.max() > out[0].max(): out = (T, parts, supply)
    return out

def allowed(h, Iin=I10, limit=LIMIT, **kw):
    T = worst(0.0, h, Iin, **kw)[0]
    if T.max() > limit: return 0.0
    lo, hi = 0.0, 40.0
    for _ in range(10):
        m = (lo + hi) / 2; T = worst(m, h, Iin, **kw)[0]
        lo, hi = (m, hi) if T is not None and T.max() <= limit else (lo, m)
    return lo

def peak(It, h, Iin):
    T = worst(It, h, Iin)[0]
    return "runaway" if T is None else f"{T.max():.0f}"

print(f"# ambient {AMB} C, copper limit {LIMIT} C, losses include AC factors and assumed part heat")
print("h_W/m2K_per_face\tairflow_assumption\tallowed_tank_A@10A_in\tallowed_tank_A@12.6A_in\tpeak@15A_tank,10A\tpeak@17A_tank,12.6A\tpeak@28A,10A")
A = {}
for h, lab in ((6, "still air, boxed"), (10, "still air, open bench"), (15, "weak fan, about 1 m/s"), (20, "fan, 2-3 m/s"), (25, "strong fan, 3-5 m/s, both faces")):
    A[h] = (allowed(h, I10), allowed(h, I14))
    print(f"{h}\t{lab}\t{A[h][0]:.1f}\t{A[h][1]:.1f}\t{peak(15, h, I10)}\t{peak(17, h, I14)}\t{peak(28, h, I10)}", flush=True)

print("\n# copper loss with no AC factor at 20 C, W (comparable to earlier DC estimates)")
for It, Iin in ((15, I10), (17, I14), (28, I14)):
    P, parts = B.joule(It, Iin, "bulk", ac=False); print(f"tank {It} A, input {Iin} A\t{P.sum():.1f}")

print("\n# sensitivity of allowed tank current, A (input 10 A)")
print("case\th10\th15\th25")
ROWS = {}
def row(name, **kw):
    ROWS[name] = [allowed(h, **kw) for h in (10, 15, 25)]
    print(name + "\t" + "\t".join(f"{v:.1f}" for v in ROWS[name]), flush=True)
row("base")
row("base, 12.6 A input", Iin=I14)
row("limit 90 C", limit=90.0)
row("limit 120 C", limit=120.0)
row("no AC factor", ac=False)
row("no part heat", part_scale=0.0)
row("part heat x2", part_scale=2.0)
def patched(name, **k):
    old = {n: getattr(E, n) for n in k}
    for n, v in k.items(): setattr(E, n, v)
    row(name)
    for n, v in old.items(): setattr(E, n, v)
patched("all bus current from C5/C6", DC_FRAC=0.0)
patched("AC tank 1.6 ripple 2.5", F_TANK=1.6, F_RIPPLE=2.5)
patched("copper 10 % thinner", F_TANK=E.F_TANK / 0.9, F_RIPPLE=E.F_RIPPLE / 0.9)
# what a change would buy: parallel copper approximated as scaling the loss of the named paths
saved = dict(maps)
def scaled(name, prefixes, k, **kw):
    for n in list(B.maps):
        if n.startswith(prefixes): B.maps[n] = saved[n] * k
    row(name, **kw)
    for n in list(B.maps): B.maps[n] = saved[n]
FOUR = ("sw_a", "sw_b", "busp", "hvret")
scaled("fix A: sw_a and sw_b doubled", ("sw_a", "sw_b"), 0.5)
scaled("fix B: sw, bus_p, hv_ret doubled", FOUR, 0.5)
scaled("fix B, 12.6 A input", FOUR, 0.5, Iin=I14)
scaled("fix C: straps, 80 % off the same paths", FOUR, 0.2)

print("\n# board temperature under parts, C")
refs = ("R5", "R10", "R12", "R18", "R20", "U1", "U2", "U3", "U37", "U26", "C126", "C128", "C38", "J13", "L1", "F1")
print("input_A\ttank_A\th\tpeak\t" + "\t".join(refs))
PT = {}
for Iin, It, h in ((I10, 13, 15), (I10, 15, 15), (I10, 15, 25), (I14, 17, 15), (I14, 17, 25), (I14, 19, 25)):
    T = worst(It, h, Iin)[0]
    PT[(Iin, It, h)] = {r: float(T[int(B.F[r]["y"]), int(B.F[r]["x"])]) for r in refs}
    print(f"{Iin}\t{It}\t{h}\t{T.max():.0f}\t" + "\t".join(f"{PT[(Iin, It, h)][r]:.0f}" for r in refs))

print("\n# hottest spots at 28 A tank, 12.6 A input, h=15")
T, p, sup = worst(28, 15, I14)
Z = T.copy()
for _ in range(8):
    y, x = np.unravel_index(Z.argmax(), Z.shape)
    owner = max(p, key=lambda k: (maps[k] * currents(k, 28, I14)[0] ** 2 * currents(k, 28, I14)[1])[max(y-2,0):y+3, max(x-2,0):x+3].sum())
    print(f"({x},{y})\t{T[y,x]:.0f} C\tlocal copper mostly {owner}")
    Z[max(0, y - 18):y + 18, max(0, x - 18):x + 18] = 0
T, p, sup = worst(15, 15, I10)
print("\n# loss by path at 15 A tank, 10 A input, h=15, W (hot)")
for k, v in p.items(): print(f"{k}\t{v:.2f}")
print(f"total\t{sum(p.values()):.2f}")

# the statements in README.md
assert A[15][0] >= 15.0 and A[25][0] >= 19.0, A            # 10 A input: 15 A weak fan, 19 A strong fan
assert A[15][1] >= 14.0 and A[25][1] >= 17.0, A            # 1,440 W case
assert max(ROWS["fix B, 12.6 A input"]) < 28, ROWS          # doubling the four paths does not reach 28 A
assert PT[(I10, 15, 15)]["U3"] <= 90 and max(PT[(I14, 17, 25)][r] for r in ("R10", "R12", "R18", "R20")) <= 100, PT
print("\nASSERT ok")
