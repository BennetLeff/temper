"""Cross-check the intended edit against KiCad board, IPC-D-356, placement and fabrication data."""
from difflib import SequenceMatcher
from fractions import Fraction
from math import hypot
from pathlib import Path
import re
import runpy

# Reuse the pinned polygon-cache and timestamp-only filters, including their counts.
read = runpy.run_path(str(Path(__file__).resolve().parents[1] / "biasroute/compare.py"))
skeleton, stripped = read["skeleton"], read["stripped"]
before, after = Path("before"), Path("after")
lands = {"D2": (206170000, 207570000), "D4": (212470000, 213870000)}


def edit(src, dst):
    for tag, xs in [("at", [206.87, 213.17]), ("end", [206.17, 212.47]), ("start", [207.57, 213.87])]:
        for x in xs:
            old = f"({tag} {x} 25.432)".encode()
            assert src.count(old) == 1
            src = src.replace(old, old.replace(b"25.432", b"25.512"))
    assert src == dst


def placements():
    for name, old, new, count in [
        ("pos.csv", b",-25.432000,", b",-25.512000,", 2),
        ("positions.tsv", b"\t25.432\n", b"\t25.512\n", 2),
        ("lands.tsv", b"\t25.432000\t", b"\t25.512000\t", 4),
        ("pins.net", b"Y-010013X", b"Y-010044X", 4),
    ]:
        src, dst = [(p / name).read_bytes() for p in (before, after)]
        assert src.count(old) == count and src.replace(old, new) == dst, name
        if name == "pins.net":
            # IPC coordinates are rounded to tenths of a mil.
            ids = [line[20:28] for line in dst.splitlines() if new in line]
            assert ids == [f"{ref}    -{pin}".encode() for ref in lands for pin in (1, 2)]
    for name in ("controller.kicad_sch", "controller.kicad_dru", "controller.kicad_pro"):
        assert (before / name).read_bytes() == (after / name).read_bytes()


def xy(command):
    m = re.fullmatch(rb"X(\d+)Y-(\d+)D01\*\n", command)
    assert m
    return int(m[1]), int(m[2])


def deviation(paths):
    # Project both polylines onto the common endpoint chord. The distance at
    # equal positions is piecewise convex, so test every breakpoint exactly.
    (x, y), (w, h) = paths[0][0], paths[0][-1]
    dx, dy = w - x, h - y
    assert paths[1][0] == (x, y) and paths[1][-1] == (w, h) and (dx or dy)
    slopes = []
    for path in paths:
        profile = [((a-x)*dx + (b-y)*dy, (a-x)*dy - (b-y)*dx) for a, b in path]
        assert all(u < v for (u, _), (v, _) in zip(profile, profile[1:]))
        slopes.append(profile)

    def offset(profile, t):
        for (u, a), (v, b) in zip(profile, profile[1:]):
            if u <= t <= v:
                return a + Fraction((b-a)*(t-u), v-u)
        raise AssertionError(t)

    worst = max(abs(offset(slopes[0], t) - offset(slopes[1], t))
                for profile in slopes for t, _ in profile)
    return worst**2 / (dx**2 + dy**2)


def pours(old, new):
    # Only D01 polygon vertices may differ after the first G36.
    local = remote = 0
    worst = Fraction()
    for tag, i, j, a, b in SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag == "equal":
            continue
        assert i > 0 and a > 0
        paths = [list(map(xy, old[i-1:j+1])), list(map(xy, new[a-1:b+1]))]
        if all(205000000 <= x <= 215000000 and 23000000 <= y <= 26500000
               for path in paths for x, y in path):
            local += 1
        else:
            remote += 1
            worst = max(worst, deviation(paths))
    assert (local, remote) == (4, 13), (local, remote)
    print(f"B.Cu refill outside the two diode sites, maximum matched distance {float(worst)**0.5:.6f} nm")
    assert worst <= 4


def flashes(old, new, tracks):
    for x1, x2 in lands.values():
        pairs = [(x1, 3), (x2, 3)]
        if tracks:
            pairs.extend([(x1, 1), (x2, 2)])
        for x, op in pairs:
            cmd = f"X{x}Y-25432000D0{op}*\n".encode()
            assert old.count(cmd) == 1
            old[old.index(cmd)] = cmd.replace(b"25432000", b"25512000")
    assert old == new


def artwork():
    for suffix in ("In1_Cu.g1", "In2_Cu.g2", "In3_Cu.g3", "In4_Cu.g4",
                   "F_Cu.gtl", "F_Paste.gtp", "F_Mask.gts", "PTH.drl", "NPTH.drl",
                   "B_Cu.gbl", "B_Mask.gbs", "B_Paste.gbp"):
        src, dst = [stripped(p / "plots" / ("controller-" + suffix)) for p in (before, after)]
        if suffix == "B_Cu.gbl":
            n = src.index(b"G36*\n")
            assert dst.index(b"G36*\n") == n
            flashes(src[:n], dst[:n], True)
            pours(src[n:], dst[n:])
        elif suffix.startswith("B_"):
            flashes(src, dst, False)
        else:
            assert src == dst, suffix


def lengths():
    # The projection reader checks eight signal branches and their dedicated
    # via links. Report the two changed ground lengths here.
    for name, ax, bx, by in [("D2", 207.57, 207.03, 24.993), ("D4", 213.87, 212.47, 24.22)]:
        values = []
        for phase, ay in ((before, 25.432), (after, 25.512)):
            segment = (f'(start {ax} {ay})\n\t\t(end {bx} {by})\n\t\t(width 0.4)\n'
                       '\t\t(layer "B.Cu")\n\t\t(net "selv_gnd")').encode()
            assert (phase / "controller.kicad_pcb").read_bytes().count(segment) == 1
            values.append(hypot(ax-bx, ay-by))
        print(f"{name} ground length {values[0]:.6f} to {values[1]:.6f} mm")


def reject(fn, *args):
    try:
        fn(*args)
    except AssertionError:
        return
    raise AssertionError("mutation escaped")


src, dst = (skeleton(p / "controller.kicad_pcb") for p in (before, after))
assert dst == skeleton(after / "patched.pcb")
edit(src, dst)
placements()
artwork()
lengths()
for token in (b"at 213.17", b"end 206.17", b"start 213.87"):
    reject(edit, src, dst.replace(token + b" 25.512", token + b" 25.432"))
