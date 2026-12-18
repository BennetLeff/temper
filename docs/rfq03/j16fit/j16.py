raw = s.g["named"]("joined.step", (20, -96, 0, 226, -20, 1.51))
assert set(raw) == set(s.r8) | {"J16"}
model = {ref: s.g["shifted"](part) for ref, part in raw.items()}
boxes = {ref: s.bounds(part) for ref, part in model.items()}
assert len(model) == 345
lines = ["case\tpose\tgroup\tclearance_mm\tnearest"]


def record(name, pose, scope, hit, r):
    d, n = hit
    assert math.isfinite(d)
    lines.append(f"{name}\t{pose}\t{scope}\t{d - r:.6f}\t{n}")


def probe(name, obj, r=0):
    bounds = s.bounds(obj)
    hits = [
        (s.distance(obj, part), ref)
        for ref, part in model.items()
        if ref not in {"J16", "BOARD"} and s.gap(bounds, boxes[ref]) < 20
    ]
    assert min(hits)[0] < 20
    record(name, "both", "local", min(hits), r)
    record(name, "both", "supports", nearby(obj, supports), r)
    for dy, pose in [(0, "original"), (2.5, "forward")]:
        body = shift(obj, dy)
        for group, scope in [
            ("assembly", env.keys() - supports - {floor}),
            ("power", s.hot),
            ("shell", {"enclosure_P4_U_wrapper"}),
            ("coax", {"harness_WiFi_coax"}),
        ]:
            record(name, pose, group, nearby(body, scope), r)


probe("header", model["J16"])
for row in Path("cases.tsv").read_text().splitlines():
    name, kind, *values = row.split()
    values = list(map(float, values))
    if kind == "box":
        probe(name, s.box(*values))
    else:
        assert kind == "line" and len(values) == 106
        probe(name, s.wire(list(zip(values[1::3], values[2::3], values[3::3]))), values[0])
Path("clearance.tsv").write_text("\n".join(lines) + "\n")
assert math.dist(boxes["J16"], (160.35, 35.3246, 24.595, 166.1, 40.275, 28.795)) < 1e-4
