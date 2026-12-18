"""Locate the back-side solids in both U90 poses. Read only disposable STEP exports."""

import csv
import math
import sys
from pathlib import Path

from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Trsf, gp_Vec

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "harness"))
import scene as s  # noqa: E402


def shift(obj, dy):
    tr = gp_Trsf()
    tr.SetTranslation(gp_Vec(0, -dy, 0))
    return BRepBuilderAPI_Transform(obj, tr, False).Shape()


floor = "enclosure_bottom_chassis_with_locator_tangs"
supports = {n for n in s.env if n.startswith("electronics_controller_snap_support_")}
env = {n: b for n, b in s.env.items() if not n.startswith("R8.")}
assert len(supports) == 6 and len(env) == 212 and s.hot <= env.keys()


# The eight parts are above the flat sheet, clear of the through holes. The wider recess stops at Z9.5.
def nearby(obj, objects):
    # Prune using conservative STEP bounding boxes, with slack for catalog rounding.
    box = s.bounds(obj)
    best = math.inf
    key = ""
    for d, n in sorted((s.gap(box, env[n]), n) for n in objects):
        if d > best + 0.002:
            break
        v = s.g["to_part"](obj, n, best + 0.002)
        assert v + 0.003 >= d, (n, d, v)
        if v < best:
            best, key = v, n
    assert key
    return best, key


def evaluate(positions, step, report):
    with positions.open() as f:
        parts = {
            r["part"]: (float(r["X"]), float(r["Y"])) for r in csv.DictReader(f, delimiter="\t")
        }
    assert len(parts) == 8
    raw = s.g["named"](step, (20, -96, 0, 226, -20, 1.51))
    assert raw.keys() == s.r8.keys()
    new = {ref: s.g["shifted"](sh) for ref, sh in raw.items()}
    boxes = {ref: s.bounds(sh) for ref, sh in new.items()}
    for ref, b in boxes.items():
        if ref in parts:
            x, y = parts[ref]
            assert (
                math.dist(((b[0] + b[3]) / 2, (b[1] + b[4]) / 2), (x - 58, 110 - y)) < 1e-6
                and b[5] < 23
            )
        else:
            assert math.dist(b, s.bounds(s.r8[ref])) < 1e-5, ref

    lines = ["part\tpose\tmetric\tmm\tneighbor"]
    for ref in sorted(parts):
        obj = new[ref]
        b = boxes[ref]

        def row(case, metric, gap, other, ref=ref):
            assert math.isfinite(gap)
            lines.append(f"{ref}\t{case}\t{metric}\t{gap:.6f}\t{other}")

        row("both", "rear_depth", 23 - b[2], "PCB")
        row("both", "header", s.distance(obj, new["J3"]), "J3")
        row("both", "part", *min((s.distance(obj, new[n]), n) for n in parts if n != ref))
        row("both", "edge", 90 - b[4], "R8")
        row("both", "post", *nearby(obj, supports))
        row(
            "both",
            "pcb_other",
            *min(
                (s.distance(obj, new[n]), n)
                for n in new
                if n not in parts and n not in {"BOARD", "J3"} and s.gap(b, boxes[n]) < 10
            ),
        )
        for dy, pose in ((0, "original"), (2.5, "forward")):
            moved = shift(obj, dy)
            v = s.g["to_part"](moved, floor)
            assert abs(v - (b[2] - 11)) < 1e-5
            row(pose, "floor", v, floor)
            for n in supports:
                box = s.env[n]
                x, y = [(box[i] + box[i + 3]) / 2 for i in (0, 1)]
                for uy in (y, y - dy):
                    assert s.gap(s.bounds(moved), (x - 2, uy - 2, 8.968, x + 2, uy + 2, 11)) > v
            row(pose, "assembly", *nearby(moved, env.keys() - {floor} - supports))
            row(pose, "power", *nearby(moved, s.hot))
    # Full-height C53 housing and U87 plug withdrawal after moving all eight bodies.
    bb = boxes["J3"]
    for case, mate in (
        ("fixed", new["J3"]),
        ("full_height", s.box(152, 86, 24.6, 12.4, 5.75, 9.8)),
        (
            "expanded",
            s.box(
                (bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, 24.51 + 9.8 - 7.75 - 0.5, 13.3, 6.7, 38.75
            ),
        ),
    ):
        gap, key = min(
            (s.distance(mate, obj), n)
            for n, obj in new.items()
            if n not in {"BOARD", "J3"} and s.gap(s.bounds(mate), boxes[n]) <= 10
        )
        lines.append(f"J3\tboth\t{case}\t{gap:.6f}\t{key}")
    Path(report).write_text("\n".join(lines) + "\n")
    print("Re-registered all R8 objects. Tested eight underside packages in two positions.")


evaluate(here.parent / "placement/reverse.tsv", "control.step", "control-fit.tsv")
evaluate(Path("positions.tsv"), "reverse.step", "fit.tsv")
