"""What 10 % less light through a dirty lens costs, K of pan, emissivity and glass temperature known exactly. python3 dirt.py > out/dirt.txt   C"""
import numpy as np
from radio import Band
b = Band("3.4-4.2"); A = lambda x: np.array(float(x))
for st, sh, Ts in (("heating", (.66, .60, .56, .54), 40.), ("holding", (.95, .94, .93, .92), 55.)):       # as in signals.py
    for T in (100., 200.):
        Tg = [A(25 + (T - 25) * k) for k in sh]; r = []
        for e in (.15, .3, .6, .95): s = b.signal(A(e), A(T), Tg, A(Ts)); r.append(f"{e:.2f}: {float(b.invert(.9 * s, A(e), Tg, A(Ts))) - T:+4.0f}")
        print(f"  {st}, pan {T:.0f} C, emissivity " + "  ".join(r))
