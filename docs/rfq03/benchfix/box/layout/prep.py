"""KiCad's Python: footprint geometry and nets for the placer. argv: box.xml, box dir, KiCad footprint dir, out.txt"""
import sys, pcbnew
import xml.etree.ElementTree as ET
xml, box, stock, out = sys.argv[1:]
root = ET.parse(xml).getroot()
nets = {}
for n in root.iter("net"):
    nm = n.get("name").lstrip("/")
    if not nm.startswith("unconnected"):
        for p in n.findall("node"):
            nets[p.get("ref"), p.get("pin")] = nm
fixed = {  # x, y, KiCad rotation
    "P1": (9, 10, 0), "P12": (30, 9, 0), "K1": (48, 32, 0), "P8": (50, 9, 0), "P9": (77, 9, 0), "P4": (113.5, 9, 0), "P10": (144, 9, 0),
    "P5": (13, 109, 0), "P2": (40, 109, 0), "P3": (74, 109, 0), "P7": (104, 111, 90), "P6": (124.5, 110, 90), "P11": (149, 110, 90)}
for i, o in enumerate(("U3", "U4", "U5", "U7", "U9")):
    fixed[o] = (94 + 15 * i, 41, 270)
for i in range(12):
    fixed[f"LED{i + 1}"] = (172, 50 + 4.6 * i, 0)
FIELD = {"FIELD+", "FIELD-", "FIELD_IN", "COIL_A+", "COIL_B+", "SINK_A", "SINK_B", "NC_A", "NC_B", "K3_CHAIN", "K3_ON", "BENCH_PLUG", "TEST_PLUG",
         "K3_LED", "BENCH_LED", "TEST_LED", "UV_LED", "UV_K", "UV_REF", "OV_LED", "OV_K", "OV_REF"}
P = {}
for c in root.iter("comp"):
    ref = c.get("ref"); lib, name = c.findtext("footprint").split(":")
    fp = pcbnew.FootprintLoad((box if lib == "temper_box" else stock) + f"/{lib}.pretty", name)
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    cy = fp.GetCourtyard(pcbnew.F_CrtYd).BBox()
    pads = [(p.GetNumber(), p.GetPosition().x / 1e6, p.GetPosition().y / 1e6) for p in fp.Pads() if p.GetNumber()]
    P[ref] = dict(box=[cy.GetLeft() / 1e6, cy.GetTop() / 1e6, cy.GetRight() / 1e6, cy.GetBottom() / 1e6], pads=pads, val=c.findtext("value"))
num = lambda r: int("".join(ch for ch in r if ch.isdigit()))
ics = sorted([r for r in P if r[0] == "U" and any(nets.get((r, p[0])) == "3V3" for p in P[r]["pads"]) and len(P[r]["pads"]) >= 8], key=num)
caps = sorted([r for r in P if r[0] == "C" and P[r]["val"] == "100n" and {nets.get((r, "1")), nets.get((r, "2"))} == {"3V3", "GND"}], key=num)
child = {}
for u, c in zip(ics, caps[-len(ics):]):  # one bypass above each package, 3V3 end toward the supply pin
    b = P[u]["box"]; child[c] = (u, 0.6, b[1] - 0.85, 180)
f = open(out, "w")
for i, (x, y) in enumerate(((4, 20), (176, 4), (4, 96), (176, 116), (97, 9), (91, 111))):  # mounting posts
    f.write(f"X H{i + 1} -3.6 -3.6 3.6 3.6 {x} {y} 0\n")
import re
SHORT = re.compile(r"(.*_IN|RC_.*|T_.*|V3_[UO]V|BUS_[PN])$")  # filter nodes: capacitor, resistor and gate belong together
for r in sorted(P, key=lambda r: (r.rstrip("0123456789"), num(r))):
    if r in child: continue
    mem = [(r, 0, 0, 0)] + [(c, *v[1:]) for c, v in child.items() if v[0] == r]
    bx, pins = None, []
    for m, dx, dy, rot in mem:
        s = -1 if rot == 180 else 1; q = P[m]["box"]
        xs = sorted((dx + s * q[0], dx + s * q[2])); ys = sorted((dy + s * q[1], dy + s * q[3]))
        bx = [min(bx[0], xs[0]), min(bx[1], ys[0]), max(bx[2], xs[1]), max(bx[3], ys[1])] if bx else [xs[0], ys[0], xs[1], ys[1]]
        for n, x, y in P[m]["pads"]:
            w = nets.get((m, n))
            if w and w not in ("GND", "3V3"): pins.append((w, dx + s * x, dy + s * y))
            if w == "24V" and m in ("PS1", "C1", "C2"): pins += [("24V@PS1", dx + s * x, dy + s * y)] * 1
            if w == "3V3" and m in ("PS1", "C3", "C4", "U1"): pins.append(("3V3@PS1", dx + s * x, dy + s * y))
    ns = {w for w, _, _ in pins}
    pins += [(f"{w}#{k}", x, y) for w, x, y in pins if SHORT.match(w) and r[0] != "P" for k in (2, 3)]
    region = "F" if ns & FIELD else "B"
    if r in fixed:
        x, y, rot = fixed[r]
        if r != "K1" and not r.startswith(("U", "LED")):  # connectors: centre of the outline at the given point
            import math
            c, s = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}[rot]
            mx, my = (bx[0] + bx[2]) / 2, (bx[1] + bx[3]) / 2; x, y = x - (mx * c + my * s), y - (-mx * s + my * c)
        f.write(f"X {r} {bx[0]:.3f} {bx[1]:.3f} {bx[2]:.3f} {bx[3]:.3f} {x:.3f} {y:.3f} {rot}\n")
    else:
        f.write(f"{region} {r} {bx[0]:.3f} {bx[1]:.3f} {bx[2]:.3f} {bx[3]:.3f} 0 0 0\n")
    for w, x, y in pins: f.write(f"p {w} {x:.3f} {y:.3f}\n")
    for m, dx, dy, rot in mem[1:]: f.write(f"c {m} {dx:.3f} {dy:.3f} {rot}\n")
f.close(); print(len(P), "parts,", len(child), "bypass caps tied to their package")
