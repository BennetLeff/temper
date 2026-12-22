"""Router output to the relaxer's text form. argv: in.srj.json routes.json out.txt padding"""
import json, sys
d, r, pad = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), float(sys.argv[4])
nets = {}; nid = lambda n: nets.setdefault(n, len(nets) + 1)
L = {"top": 1, "bottom": 2}
with open(sys.argv[3], "w") as f:
    for o in d["obstacles"]:
        c = o["center"]; w, h = o["width"] / 2, o["height"] / 2
        f.write(f'O {c["x"] - w} {c["y"] - h} {c["x"] + w} {c["y"] + h} {sum(L[l] for l in o["layers"])} {nid(o["connectedTo"][0]) if o["connectedTo"] else 0}\n')
    for t in r["traces"]:
        n = nid(t["connection_name"]); last = None
        for s in t["route"]:
            if s["route_type"] == "via":
                f.write(f'V {s["x"]} {s["y"]} {n}\n'); last = (s["x"], s["y"], s["to_layer"])
            else:
                p = (s["x"], s["y"], s["layer"])
                if last and last[2] == p[2] and last[:2] != p[:2]: f.write(f'T {last[0]} {last[1]} {p[0]} {p[1]} {L[p[2]]} {max(0.2, round(s["width"] - pad, 3))} {n}\n')
                last = p
    for k, v in nets.items(): f.write(f"N {v} {k}\n")
