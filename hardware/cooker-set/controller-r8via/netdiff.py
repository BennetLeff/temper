"""Every net that differs between R1 and R2, pin by pin, off the two board files. python3 netdiff.py OLD.kicad_pcb NEW.kicad_pcb"""
import re, sys
from collections import defaultdict


def pins(path):
    out = {}
    for f in open(path).read().split("\n\t(footprint ")[1:]:
        f = f.split("\n\t)")[0]
        r = re.search(r'"Reference" "([^"]+)"', f)[1]
        for a in re.split(r'\n\t\t\(pad ', f)[1:]:
            n, m = re.match(r'"([^"]*)"', a)[1], re.search(r'\(net "([^"]*)"\)', a)
            if n: out[(r, n)] = m[1] if m else ""
    return out


A, B = pins(sys.argv[1]), pins(sys.argv[2])
nc = lambda n: n == "" or n.startswith("unconnected-")
nets = lambda P: {n: {f"{r}.{q}" for (r, q), m in P.items() if m == n} for n in set(P.values()) if not nc(n)}
a, c = nets(A), nets(B)
key = lambda s: [int(t) if t.isdigit() else t for t in re.split(r"(\d+)", s)]
print(f"R1: {len({r for r, _ in A})} parts with pads, {len(a)} nets. R2: {len({r for r, _ in B})}, {len(c)} nets.")
for n in sorted(set(a) | set(c), key=lambda n: (n in a and n in c, key(n))):
    x, y = a.get(n, set()), c.get(n, set())
    if x == y: continue
    tag = "NEW " if not x else "GONE" if not y else "    "
    if y and x: print(f"{tag} {n}: " + (" less " + " ".join(sorted(x - y, key=key)) if x - y else "") + (" plus " + " ".join(sorted(y - x, key=key)) if y - x else ""))
    else: print(f"{tag} {n}: " + " ".join(sorted(x or y, key=key)))
print("same in both:", sum(a[n] == c.get(n) for n in a), "nets")
