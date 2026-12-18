"""Read only KiCad 10.0.4 absolute metric flashes and separate drill files, in nm."""

import hashlib
import re
import runpy
from decimal import Decimal
from pathlib import Path
from typing import NamedTuple


def nm(text):
    result = Decimal(text) * 1000000
    assert int(result) == result
    return int(result)


class Shape(NamedTuple):
    w: int
    h: int
    r: int


class Flash(NamedTuple):
    face: str
    ref: str
    x: int
    y: int
    shape: Shape


def aperture(kind, data):
    args = [nm(v) for v in data.split("X")]
    if kind == "RoundRect":
        r, *corners, rotation = args
        assert rotation == 0 and r >= 0 and len(corners) == 8
        x, y = abs(corners[0]), abs(corners[1])
        assert x > 0 and y > 0
        pts = list(zip(corners[::2], corners[1::2], strict=True))
        assert set(pts) == {(i * x, j * y) for i in [-1, 1] for j in [-1, 1]}
        assert all(a == c or b == d for (a, b), (c, d) in zip(pts, pts[1:] + pts[:1], strict=True))
        return Shape(2 * (x + r), 2 * (y + r), r)
    if kind == "C":
        (d,) = args
        assert d > 0 and d % 2 == 0
        return Shape(d, d, d // 2)
    w, h = args
    assert kind in ("O", "R") and min(w, h) > 0 and min(w, h) % 2 == 0
    return Shape(w, h, 0 if kind == "R" else min(w, h) // 2)


def flashes(file, face, layer):
    side = {"F": "Top", "B": "Bot"}[face]
    role, polarity = {"Mask": ("Soldermask", "Negative"), "Paste": ("Paste", "Positive")}[layer]
    header, data = file.read_text().split("G04 APERTURE LIST*\n")
    assert len(header.splitlines()) == 12
    for item in (
        "%TF.GenerationSoftware,KiCad,Pcbnew,10.0.4*%",
        "%TF.SameCoordinates,Original*%",
        f"%TF.FileFunction,{role},{side}*%",
        f"%TF.FilePolarity,{polarity}*%",
        "%FSLAX46Y46*%",
        "%MOMM*%",
        "%LPD*%",
        "G01*",
    ):
        assert header.splitlines().count(item) == 1, item
    defs, body = data.split("G04 APERTURE END LIST*\n")
    if defs:
        note, macro, defs = defs.partition("%AMRoundRect*\n")
        assert note == "G04 Aperture macros list*\n" and macro
        end = defs.index("*%\n") + 3
        assert (
            hashlib.sha256((macro + defs[:end]).encode()).hexdigest()
            == "3ce3c9e231b1aae0349b463ca344247ded3c9fe3331cf72e6d178717f5d44693"
        )
        assert defs[end:].startswith("G04 Aperture macros list end*\n")
        defs = defs[end:].split("\n", 1)[1]
    tools = {}
    for line in defs.splitlines():
        match = re.fullmatch(r"%ADD(\d+)(RoundRect|R|O|C),([.\dX-]+)\*%", line)
        assert match and match[1] not in tools, line
        tools[match[1]] = aperture(match[2], match[3])
    result = []
    selected = ref = None
    assert body.endswith("M02*\n")
    for line in body[:-5].splitlines():
        if line == "%TD*%":
            ref = None
        elif match := re.fullmatch(r"D(\d+)\*", line):
            selected = tools[match[1]]
        elif match := re.fullmatch(r"%TO.C,([A-Z0-9]+)\*%", line):
            ref = match[1]
        else:
            match = re.fullmatch(r"X(\d+)Y-(\d+)D03\*", line)
            assert match and ref and selected, ("unsupported flash", line)
            result.append(Flash(face, ref, int(match[1]), int(match[2]), selected))
    assert ref is None
    return result


def drills(file, plating):
    kind = {"Plated": "PTH", "NonPlated": "NPTH"}[plating]
    header, body = file.read_text().split("%\n")
    assert header.splitlines()[0] == "M48" and len(header.splitlines()) == 8 + 2 * (
        6 if kind == "PTH" else 2
    )
    assert header.splitlines()[2] == "; FORMAT={-:-/ absolute / metric / decimal}"
    assert header.splitlines()[4] == "; #@! TF.GenerationSoftware,Kicad,Pcbnew,10.0.4"
    assert f"; #@! TF.FileFunction,{plating},1,6,{kind}\nFMAT,2\nMETRIC\n" in header
    specs = header.split("\nMETRIC\n")[1].splitlines()
    tools = {}
    for i in range(0, len(specs), 2):
        attr, tool = specs[i : i + 2]
        role = attr.split(",")[-1]
        assert attr == f"; #@! TA.AperFunction,{plating},{kind},{role}"
        assert role in ("ViaDrill", "ComponentDrill")
        key, d = tool.split("C")
        assert key not in tools and re.fullmatch(r"T\d+", key)
        assert (role == "ViaDrill") == (nm(d) == 300000) and (
            role != "ViaDrill" or kind == "PTH"
        ), "fill selector"
        tools[key] = (role, nm(d))
    assert body.startswith("G90\nG05\n") and body.endswith("M30\n")
    hits = {}
    selected = None
    for line in body.splitlines()[2:-1]:
        if line in tools:
            selected = tools[line]
            continue
        match = re.fullmatch(r"X([\d.]+)Y-([\d.]+)", line)
        assert match and selected, line
        pos = nm(match[1]), nm(match[2])
        assert pos not in hits, "duplicate drill"
        hits[pos] = selected
    return hits


def decode():
    normalize = runpy.run_path(str(Path(__file__).resolve().parents[1] / "mounts/artwork.py"))[
        "normalized"
    ]
    suffixes = ("F_Mask.gts", "B_Mask.gbs", "F_Paste.gtp", "B_Paste.gbp", "PTH.drl", "NPTH.drl")
    with Path("plots.tsv").open("x") as plots:
        print("board", "file", "sha256_without_time", sep="\t", file=plots)
        for name in ("R8", "trial", "moved", "j7"):
            with Path(name + ".art").open("x") as out:
                for suffix in suffixes:
                    path = Path(name, "art", "controller-" + suffix)
                    data = normalize(path)
                    if name == "R8":
                        assert data == normalize(Path("archive", path.name)), path.name
                    print(name, suffix, hashlib.sha256(data).hexdigest(), sep="\t", file=plots)
                    if suffix.endswith(".drl"):
                        kind = "Plated" if suffix == "PTH.drl" else "NonPlated"
                        for (x, y), (role, diameter) in drills(path, kind).items():
                            print(role, kind, x, y, diameter, sep="\t", file=out)
                    else:
                        face, layer = path.stem.split("-")[1].split("_")
                        for f in flashes(path, face, layer):
                            print(layer, face, f.ref, f.x, f.y, *f.shape, sep="\t", file=out)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("readback requires assertions")
    decode()
