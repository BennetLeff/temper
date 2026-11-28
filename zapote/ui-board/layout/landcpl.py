#!/usr/bin/env python3
"""Land-pattern and CPL geometry against JLC/EasyEDA footprint records (method of the controller's C53 gates:
zapote/controller/layout/fab.py cpl_rotation_gate, evidence/fab-loose-ends/cpl-rotation/audit.py geometry(),
tools/check_land_patterns.py), extended to the bottom side and to JLC's footprint origin.

Frames: every coordinate here is KiCad's (mm, y down); a rotation is counter-clockwise as seen on screen, which is
also counter-clockwise in the CPL's y-up frame. The CPL's Mid Y is -y.

1. Land fit (library level). JLC's numbered pads (record from evidence/layout/jlc-pads, y down) are centred and turned
   in 90 degree steps onto ours; the best step c must win clearly and fit to <= LAND_RMS_MM. c is the CPL offset: JLC places
   its own footprint, so our rotation needs + c. PIN_MAP names the parts whose JLC pad numbers differ from ours.
2. JLC origin. JLC puts its footprint origin (the Pro record's (0, 0)) on the CPL Mid X/Y, so the CPL point is that origin
   carried into our footprint frame, not our footprint origin or a pad box (controller C53 set 11 B1).
3. Bottom side. The CPL gives top-view X/Y; JLC views the bottom mirrored about the Y axis and turns its natural footprint
   counter-clockwise by the CPL rotation in that view. Under that model the bottom rotation is (180 - theta) + c, theta being
   KiCad's orientation of the flipped footprint; this is the convention of Bouni/kicad-jlcpcb-tools fabrication.py
   (_rotation_for_match: "bottom angles need to be mirrored on Y-axis", then + correction), read 2026-11-28 at commit
   cbb21abb80f1271948f5551fbbd24475c42762ba (file sha256 66c64aa4...). rebuild() checks every CPL row by placing JLC's
   pads from the row alone with this model and requiring each to land on our pad of the same number, on the CPL's side.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

UNIT = Path(__file__).resolve().parents[1]
RECORDS = UNIT / "evidence/layout/jlc-pads/jlc_pads.json"
LAND_RMS_MM = 0.30            # controller check_land_patterns.py LIMIT_MM
REBUILD_TOL_MM = 0.25         # a rebuilt JLC pad centre must sit this close to our pad centre of the same number
# our pad number -> JLC pad numbers, for parts whose JLC record numbers pads differently
PIN_MAP = {
    "C2798957": {"1": {"3", "4"}, "2": {"1", "2"}},   # KSC223G: our rows "1" (y -2) and "2" (y +2); JLC numbers 4 pads
    "C160409": {"MP": {"11", "12"}},                   # SM10B-SRSS-TB: our two mount pads "MP"; JLC numbers them 11, 12
}


def records() -> dict:
    return json.loads(RECORDS.read_text())


def rot(p, c):
    """Rotate (x, y) [y down] counter-clockwise on screen by c degrees."""
    a = math.radians(c)
    x, y = p
    return (x * math.cos(a) + y * math.sin(a), -x * math.sin(a) + y * math.cos(a))


def jlc_pads(rec) -> list[dict]:
    """Copper pads of a JLC record (top-layer SMD, layer 1, and multi-layer THT, layer 11/12)."""
    return [p for p in rec["pads"] if p["layer"] in ("1", "11", "12")]


def _groups(pads, key="n"):
    g: dict[str, list] = {}
    for p in pads:
        if p[key]:
            g.setdefault(str(p[key]), []).append((p["x"], p["y"]))
    return g


def pairs(kpads: list[dict], jpads: list[dict], code: str):
    """Common pad groups as {our number: ([our centres], [JLC centres])}."""
    pm = PIN_MAP.get(code, {})
    k = _groups(kpads)
    j = _groups(jpads)
    out = {}
    for n, kc in k.items():
        js = pm.get(n, {n})
        jc = [xy for m in sorted(js) for xy in j.get(m, [])]
        if jc:
            out[n] = (kc, jc)
    mapped = {m for n in out for m in pm.get(n, {n})}
    unmatched_j = sorted(set(j) - mapped)
    unmatched_k = sorted(set(k) - set(out))
    return out, unmatched_k, unmatched_j


def _centroid(pts):
    return (sum(x for x, _ in pts) / len(pts), sum(y for _, y in pts) / len(pts))


def fit(kpads: list[dict], rec: dict, code: str):
    """Best 90-degree step c taking JLC's footprint onto ours. Returns dict with c, rms by step, status, and the JLC
    origin expressed in our footprint frame (unrotated, unflipped)."""
    jp = jlc_pads(rec)
    pr, uk, uj = pairs(kpads, jp, code)
    res = {"unmatched_ours": uk, "unmatched_jlc": uj, "groups": len(pr)}
    if len(pr) < 2:
        res.update(c=None, status=f"too few common pad numbers ({len(pr)})")
        return res
    # group centroids, so a group of several pads (a KSC row) compares as one point first
    kc = {n: _centroid(a) for n, (a, _) in pr.items()}
    jc = {n: _centroid(b) for n, (_, b) in pr.items()}
    k0, j0 = _centroid(list(kc.values())), _centroid(list(jc.values()))
    rms = {}
    for c in (0, 90, 180, 270):
        s = 0.0
        for n in pr:
            rx, ry = rot((jc[n][0] - j0[0], jc[n][1] - j0[1]), c)
            s += (rx - (kc[n][0] - k0[0])) ** 2 + (ry - (kc[n][1] - k0[1])) ** 2
        rms[c] = math.sqrt(s / len(pr))
    order = sorted(rms, key=rms.get)
    best, second = order[0], order[1]
    res["rms_by_step_mm"] = {str(k): round(v, 3) for k, v in rms.items()}
    if rms[best] > LAND_RMS_MM:
        res.update(c=None, status=f"misfit: best RMS {rms[best]:.2f} mm > {LAND_RMS_MM}")
        return res
    if rms[second] < rms[best] + 0.25:
        res.update(c=None, status=f"ambiguous: RMS {rms[best]:.2f} vs {rms[second]:.2f} mm")
        return res
    # every individual JLC pad of a mapped group must land on one of our pads of that group (sizes ignored)
    worst = 0.0
    for n, (a, b) in pr.items():
        for xy in b:
            rx, ry = rot((xy[0] - j0[0], xy[1] - j0[1]), best)
            p = (rx + k0[0], ry + k0[1])
            worst = max(worst, min(math.dist(p, q) for q in a))
    res["worst_pad_mm"] = round(worst, 3)
    if worst > LAND_RMS_MM + 0.2:
        res.update(c=None, status=f"a JLC pad lands {worst:.2f} mm from our nearest pad of its group")
        return res
    ox, oy = rot((0.0 - j0[0], 0.0 - j0[1]), best)
    res.update(c=best, status="ok", rms_mm=round(rms[best], 3), jlc_origin_in_ours=(round(ox + k0[0], 4), round(oy + k0[1], 4)))
    return res


# ----------------------------------------------------------------------------- placed parts (pcbnew)
def library_pads(fp) -> list[dict]:
    """Our footprint's pads in its own frame (unrotated, as on the top side), numbered pads only for THT.
    For a flipped footprint the local frame is the library's (pcbnew mirrors on flip; undo it)."""
    import pcbnew
    out = []
    theta = fp.GetOrientationDegrees()
    o = fp.GetPosition()
    flipped = fp.IsFlipped()
    for p in fp.Pads():
        if not p.GetNumber():
            continue
        d = (pcbnew.ToMM(p.GetPosition().x - o.x), pcbnew.ToMM(p.GetPosition().y - o.y))
        x, y = to_local(d, theta, flipped)
        out.append({"n": p.GetNumber(), "x": round(x, 4), "y": round(y, 4)})
    return out


def to_board(local, theta, flipped):
    """Offset on the board of a point given in the library frame (KiCad: flip = mirror y, then rotate by theta)."""
    x, y = local
    if flipped:
        y = -y
    return rot((x, y), theta)


def to_local(d, theta, flipped):
    x, y = rot(d, -theta)
    return (x, -y) if flipped else (x, y)


def cpl_row(fp, rec, code, offset):
    """(X, Y [KiCad frame], side, rotation) for a placed footprint, from JLC's origin and our applied offset."""
    import pcbnew
    f = fit(library_pads(fp), rec, code)
    if f["c"] is None:
        raise ValueError(f"{fp.GetReference()} {code}: {f['status']}")
    theta = fp.GetOrientationDegrees() % 360
    flipped = fp.IsFlipped()
    dx, dy = to_board(f["jlc_origin_in_ours"], theta, flipped)
    x = pcbnew.ToMM(fp.GetPosition().x) + dx
    y = pcbnew.ToMM(fp.GetPosition().y) + dy
    r = ((180 - theta) + offset) % 360 if flipped else (theta + offset) % 360
    return x, y, ("Bottom" if flipped else "Top"), r, f


def rebuild(row, rec, code, board_pads):
    """Place JLC's pads from a CPL row alone (X, Y in KiCad frame, side, rotation) with the model of the module
    docstring and compare with our placed pads: {number: [(x, y, side)]}. Returns a list of problems."""
    x0, y0, side, r = row
    pm = PIN_MAP.get(code, {})
    inv = {m: n for n, ms in pm.items() for m in ms}
    errs = []
    for p in jlc_pads(rec):
        ox, oy = rot((p["x"], p["y"]), r)
        if side == "Bottom":
            ox = -ox                                    # back from JLC's mirrored bottom view to the top view
        q = (x0 + ox, y0 + oy)
        ours = inv.get(p["n"], p["n"])
        cands = board_pads.get(ours, [])
        if not cands:
            errs.append(f"JLC pad {p['n']} has no pad '{ours}' of ours")
            continue
        d, s = min((math.dist(q, (c[0], c[1])), c[2]) for c in cands)
        tht = p["layer"] in ("11", "12")
        if d > REBUILD_TOL_MM:
            errs.append(f"JLC pad {p['n']} lands {d:.2f} mm from our pad {ours}")
        elif not tht and s != side:
            errs.append(f"JLC pad {p['n']} lands on our pad {ours} but on the {s} side, CPL says {side}")
    return errs
