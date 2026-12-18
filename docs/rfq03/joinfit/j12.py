# Appended to the pinned R43 loader and bounding box filter.
def board(path):
    model = s.g["named"](path, (20, -96, 0, 226, -20, 1.51))
    assert model.keys() == s.r8.keys() and len(model) == 344
    return {ref: s.g["shifted"](part) for ref, part in model.items()}


before = board("../../rescue/overlay/cad/reverse.step")
after = board("joined.step")
for ref, body in before.items():
    a, b = s.bounds(body), s.bounds(after[ref])
    dx = -0.100 if ref == "J12" else 0
    assert max(abs(y - x - (dx if i in (0, 3) else 0)) for i, (x, y) in enumerate(zip(a, b))) < 1e-5, ref

lines = ["board\tobject\tpose\tscope\tgap_mm\tnearest"]


def row(kind, case, pose, scope, value, other):
    assert math.isfinite(value)
    lines.append(f"{kind}\t{case}\t{pose}\t{scope}\t{value:.6f}\t{other}")


for kind, model in (("rescue", before), ("joined", after)):
    boxes = {ref: s.bounds(shape) for ref, shape in model.items()}
    bb = boxes["J12"]
    x, y = (bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2
    # U91 rectangular plug sweep. Radius increments are per face.
    for request in Path("cases.tsv").read_text().splitlines():
        case, *values = request.split()
        body = model["J12"] if not values else s.box(x, y, *map(float, values))
        limits = s.bounds(body)
        neighbors = [
            (s.distance(body, obj), ref)
            for ref, obj in model.items()
            if ref not in {"J12", "BOARD"} and s.gap(limits, boxes[ref]) < 5
        ]
        closest = min(neighbors)
        assert closest[0] < 4.99
        row(kind, case, "both", "controller", *closest)
        if case in ("header", "lift", "expanded"):
            for dy, pose in ((0, "original"), (2.5, "forward")):
                moved = shift(body, dy)
                row(kind, case, pose, "power", *nearby(moved, s.hot))
                row(kind, case, pose, "assembly", *nearby(moved, env.keys() - supports - {floor}))
            row(kind, case, "both", "support", *nearby(body, supports))
Path("clearance.tsv").write_text("\n".join(lines) + "\n")
