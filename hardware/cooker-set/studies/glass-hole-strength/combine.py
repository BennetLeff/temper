"""Changes put together. Middle strength of a fine-ground edge taken as 100 MPa, m 10, x 1.3 for speed. ~2 min"""
import sys; sys.dont_write_bytecode = True
from helps import *
from strength import pfail
gc = lambda R2, t2: dict(dbl=(R2, t2, 93e3, 1000.0, 2.6e-9))
CS = [("4 mm, as drawn", {}), ("5 mm", dict(t=5.0)), ("6 mm", dict(t=6.0)), ("4 mm + ring of the same glass, 44 across, 4 thick, cemented", gc(22, 4)), ("5 mm + the same ring, 5 thick", dict(t=5.0, **gc(22, 5))), ("6 mm + ring at r 21 held 50 N/mm by the jet plate", dict(t=6.0, sup=(21.0, 50)))]
def two(c):
    s = Ringed(nth=64, n1=22, n2=14, **c[1]); f = lambda **k: drop(s, dt=2e-5, **k); r = [f(m=1.8e-3, h=150.0, R=50.0), f(m=1e-3, h=150.0, R=60.0), f(m=1.8e-3, h=150.0, R=60.0, xc=72.0, tilt=10.0, kc=2e5), f(m=1e-3, h=150.0, R=60.0, xc=72.0, tilt=10.0, kc=2e5), f(m=1.8e-3, h=50.0, R=50.0)]
    return [x["rim"] for x in r], r[0]["sink"]
if __name__ == "__main__":
    with Pool(2) as p: R = p.map(two, CS, chunksize=1)
    print("hole's rim, MPa (chance to break, fine-ground edge, middle figures)\n" + " " * 62 + "1.8 kg flat 150 | 1 kg flat 150 | 1.8 kg edge at 12 | 1 kg edge at 12 | 1.8 kg flat 50 | glass sinks mm, first case")
    for c, (r, w) in zip(CS, R): print(f"{c[0]:60s} " + " | ".join(f"{x:5.0f} ({100 * pfail(x, 130, 10):3.0f} %)" for x in r) + f" | {w:.2f}")
    print("same, ordinary drilled or ground edge, middle figures 63 x 1.3, m 11")
    for c, (r, w) in zip(CS, R): print(f"{c[0]:60s} " + " | ".join(f"{x:5.0f} ({100 * pfail(x, 82, 11):3.0f} %)" for x in r))
