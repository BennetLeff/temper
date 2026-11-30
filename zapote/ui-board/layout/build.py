#!/usr/bin/env python3
"""Build, place and route the UI board and the sensor tab from the frozen netlist (layout source; no autorouter).

    KIKIT_PY layout/build.py            (from zapote/ui-board; KIKIT_PY = ~/.local/share/temper/kikit-venv/bin/python,
                                          KiCad 10's Python with numpy and shapely)

Inputs: frozen/default.net (connectivity, tstamps), frozen/resolved-components.json (footprint, MPN),
layout/world.py (frame, outlines, holes, placement, stack-up), tools/floorplan.py (datums, through world.py).
Outputs (pcb/): ui.kicad_pcb, tab.kicad_pcb (+ .kicad_pro, .kicad_dru), libs/ (vendored footprints), fp-lib-table,
evidence/layout/route-log.json. Each board holds the parts of world.P for that board; the harness J8-J9 joins them
(1:1), which layout/gates.py checks against the netlist.
"""
from __future__ import annotations

import json
import math
import re
import shutil
import sys
import uuid
from pathlib import Path

import pcbnew
from shapely.geometry import Point, Polygon, box
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
UNIT = HERE.parent
sys.path.insert(0, str(HERE))
import world as W  # noqa: E402
import router as RT  # noqa: E402
import models3d  # noqa: E402  (envelope 3D models, 2026-11-30)

PCB = UNIT / "pcb"
STOCK = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints")
EV = UNIT / "evidence/layout"


def fmm(v):
    return pcbnew.FromMM(float(v))


def V(x, y):
    return pcbnew.VECTOR2I(fmm(x), fmm(y))


def uid(s):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "temper-ui-board/" + s))


# ------------------------------------------------------------------ netlist
def parse_netlist():
    text = (UNIT / "frozen/default.net").read_text()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\).*?\(sheetpath \(names "[^"]*::([^"]+)"\) \(tstamps "([^"]+)"\)', text, re.S):
        comps[m.group(1)] = {"path": m.group(2), "tstamp": m.group(3)}
    nets = {}
    _, _, nets_text = text.partition("(nets")
    for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)(?=\n\s*\(net \(code|\Z)', nets_text, re.S):
        nets[m.group(1)] = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2))
    attrs = {c["address"].split("::", 1)[1]: c["attributes"]
             for c in json.loads((UNIT / "frozen/resolved-components.json").read_text())["components"]}
    for r, c in comps.items():
        c["fp"] = attrs[c["path"]]["footprint"]
        c["mpn"] = attrs[c["path"]]["mpn"]
    return comps, nets


def lib_dir(lib):
    if lib == "Temper_UI":
        return HERE / "footprints" / "Temper_UI.pretty"
    return STOCK / f"{lib}.pretty"


# ------------------------------------------------------------------ project
def write_project(name):
    # KiCad project template: a copy of zapote/power-stage-120v/native-20/section.kicad_pro, kept in the unit so a
    # checkout of zapote/ui-board alone rebuilds; build() overwrites its rules with world.py's
    tmpl = json.loads((HERE / "project-template.kicad_pro").read_text())
    tmpl["meta"]["filename"] = f"{name}.kicad_pro"
    ds = tmpl["board"]["design_settings"]
    ds["rules"].update({
        "min_clearance": W.CLEAR, "min_track_width": 0.15, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3,
        "min_via_annular_width": 0.15, "min_hole_clearance": W.HOLE_CLEAR, "min_hole_to_hole": 0.5,
        "min_copper_edge_clearance": W.EDGE_CLEAR, "min_text_height": 0.8, "min_text_thickness": 0.12,
        "min_silk_clearance": 0.0, "min_connection": 0.15, "min_resolved_spokes": 2, "solder_mask_to_copper_clearance": 0.0})
    ds["track_widths"] = [0.0, W.TRACK, W.SUPPLY_TRACK]
    ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": W.VIA_D, "drill": W.VIA_DRILL}]
    ds["drc_exclusions"] = []
    base = tmpl["net_settings"]["classes"][0]
    c = dict(base)
    c.update({"name": "Default", "track_width": W.TRACK, "clearance": W.CLEAR, "via_diameter": W.VIA_D, "via_drill": W.VIA_DRILL,
              "priority": 2147483647})
    tmpl["net_settings"]["classes"] = [c]
    tmpl["net_settings"]["netclass_patterns"] = []
    tmpl["net_settings"]["netclass_assignments"] = None
    tmpl["sheets"] = [[uid(f"{name}/root"), "Root"]]
    tmpl["boards"] = []
    (PCB / f"{name}.kicad_pro").write_text(json.dumps(tmpl, indent=2) + "\n")
    (PCB / f"{name}.kicad_dru").write_text("(version 1)\n")


def shell_board(name):
    b = pcbnew.CreateEmptyBoard()
    b.SetCopperLayerCount(4)
    tmp = PCB / f"_{name}_shell.kicad_pcb"
    pcbnew.SaveBoard(str(tmp), b)
    t = tmp.read_text()
    for lid, ln in ((4, "In1.Cu"), (6, "In2.Cu")):
        a = f'({lid} "{ln}" signal)'
        if a not in t:
            raise SystemExit(f"shell board has no {a}")
        t = t.replace(a, f'({lid} "{ln}" power)')
    t = t.replace("\t(setup\n", "\t(setup\n" + W.STACKUP, 1)
    out = PCB / f"{name}.kicad_pcb"
    out.write_text(t)
    tmp.unlink()
    for f in PCB.glob(f"_{name}_shell.*"):
        f.unlink()
    return pcbnew.LoadBoard(str(out))


# ------------------------------------------------------------------ geometry
def outline_poly(name):
    if name == "ui":
        u0, v0, u1, v1 = W.UI_OUTLINE_UV
    else:
        u0, v0, u1, v1 = W.TAB_OUTLINE_UV
    (x0, y1), (x1, y0) = W.k(u0, v0), W.k(u1, v1)
    poly = box(x0, y0, x1, y1)
    if name == "ui":
        cu0, cu1, cv0, cv1 = W.UI_CUTOUT
        (a0, b1), (a1, b0) = W.k(cu0, cv0), W.k(cu1, cv1)
        poly = poly.difference(box(a0, b0, a1, b1))
        for nu, nv in W.NOTCHED:
            r = next(h[2] for h in W.UI_HOLES if (h[0], h[1]) == (nu, nv)) / 2
            cx, cy = W.k(nu, nv)
            slot = unary_union([box(x0 - 1, cy - r, cx, cy + r), Point(cx, cy).buffer(r, 64)])
            poly = poly.difference(slot)
    return poly


def draw_outline(b, name):
    """Edge.Cuts: outer rectangle (with the E1 notch) and the cut-out, as segments and an arc."""
    def seg(a, c):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_SEGMENT)
        s.SetStart(V(*a))
        s.SetEnd(V(*c))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(fmm(0.1))
        b.Add(s)

    def arc(st, mid, en):
        s = pcbnew.PCB_SHAPE(b)
        s.SetShape(pcbnew.SHAPE_T_ARC)
        s.SetArcGeometry(V(*st), V(*mid), V(*en))
        s.SetLayer(pcbnew.Edge_Cuts)
        s.SetWidth(fmm(0.1))
        b.Add(s)
    if name == "ui":
        u0, v0, u1, v1 = W.UI_OUTLINE_UV
    else:
        u0, v0, u1, v1 = W.TAB_OUTLINE_UV
    (x0, y1), (x1, y0) = W.k(u0, v0), W.k(u1, v1)
    if name == "ui":
        nu, nv = W.E1_NOTCH
        r = next(h[2] for h in W.UI_HOLES if (h[0], h[1]) == (nu, nv)) / 2
        cx, cy = W.k(nu, nv)
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, cy + r)]
        for a, c in zip(pts, pts[1:]):
            seg(a, c)
        seg((x0, cy + r), (cx, cy + r))
        arc((cx, cy + r), (cx + r, cy), (cx, cy - r))
        seg((cx, cy - r), (x0, cy - r))
        seg((x0, cy - r), (x0, y0))
        cu0, cu1, cv0, cv1 = W.UI_CUTOUT
        (a0, b1_), (a1, b0_) = W.k(cu0, cv0), W.k(cu1, cv1)
        pts = [(a0, b0_), (a1, b0_), (a1, b1_), (a0, b1_), (a0, b0_)]
        for a, c in zip(pts, pts[1:]):
            seg(a, c)
    else:
        pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        for a, c in zip(pts, pts[1:]):
            seg(a, c)


def add_hole(b, ref, u, v, d):
    """A non-plated drilled hole as a board-only footprint (not in the schematic, BOM or CPL)."""
    fp = pcbnew.FOOTPRINT(b)
    fp.SetReference(ref)
    fp.SetFPID(pcbnew.LIB_ID("Temper_UI_holes", f"NPTH_{d:g}mm"))
    fp.SetValue(f"NPTH {d:g} mm")
    b.Add(fp)
    p = pcbnew.PAD(fp)
    p.SetAttribute(pcbnew.PAD_ATTRIB_NPTH)
    p.SetShape(pcbnew.F_Cu, pcbnew.PAD_SHAPE_CIRCLE)
    p.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE)
    p.SetDrillSize(V(d, d))
    p.SetSize(pcbnew.F_Cu, V(d, d))
    ls = pcbnew.LSET()
    for L in (pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.F_Mask, pcbnew.B_Mask):
        ls.AddLayer(L)
    p.SetLayerSet(ls)
    p.SetNumber("")
    fp.Add(p)
    fp.Reference().SetVisible(False)
    fp.Value().SetVisible(False)
    fp.SetBoardOnly(True)
    fp.SetExcludedFromBOM(True)
    fp.SetExcludedFromPosFiles(True)
    hl = PCB / "libs" / "Temper_UI_holes.pretty"
    hl.mkdir(parents=True, exist_ok=True)
    if not (hl / f"NPTH_{d:g}mm.kicad_mod").exists():
        pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(hl), fp)
    fp.SetPosition(V(*W.k(u, v)))
    return fp


def keepout(b, name, geom, layers=("F.Cu", "In1.Cu", "In2.Cu", "B.Cu")):
    z = pcbnew.ZONE(b)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for ln in layers:
        ls.AddLayer(b.GetLayerID(ln))
    z.SetLayerSet(ls)
    z.SetZoneName(name)
    z.SetDoNotAllowTracks(True)
    z.SetDoNotAllowVias(True)
    z.SetDoNotAllowZoneFills(True)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    o = z.Outline()
    o.NewOutline()
    for x, y in list(geom.exterior.coords)[:-1]:
        o.Append(fmm(x), fmm(y))
    b.Add(z)


def plane(b, net, layer, outline, prio):
    z = pcbnew.ZONE(b)
    z.SetLayer(b.GetLayerID(layer))
    z.SetNet(b.FindNet(net))
    z.SetAssignedPriority(prio)
    z.SetZoneName(f"{layer}_{net}")
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(fmm(0.3))
    z.SetThermalReliefSpokeWidth(fmm(0.4))
    z.SetLocalClearance(fmm(W.PLANE_CLEAR))
    z.SetMinThickness(fmm(0.25))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    o = z.Outline()
    o.NewOutline()
    for x, y in list(outline.exterior.coords)[:-1]:
        o.Append(fmm(x), fmm(y))
    b.Add(z)


# ------------------------------------------------------------------ placement
def layer_bbox(fp, layers):
    xs, ys = [], []
    for g in fp.GraphicalItems():
        if g.GetLayer() in layers:
            bb = g.GetBoundingBox()
            xs += [bb.GetLeft(), bb.GetRight()]
            ys += [bb.GetTop(), bb.GetBottom()]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def anchor_point(fp, mode):
    if mode == "origin":
        p = fp.GetPosition()
        return pcbnew.ToMM(p.x), pcbnew.ToMM(p.y)
    if mode == "pads":
        ps = [p for p in fp.Pads() if p.GetNumber()]
        return (sum(pcbnew.ToMM(p.GetPosition().x) for p in ps) / len(ps), sum(pcbnew.ToMM(p.GetPosition().y) for p in ps) / len(ps))
    bb = layer_bbox(fp, (pcbnew.F_Fab, pcbnew.B_Fab))
    return pcbnew.ToMM((bb[0] + bb[2]) / 2), pcbnew.ToMM((bb[1] + bb[3]) / 2)


def place(fp, face, u, v, rot, anchor, snap=False):
    """Pose a footprint. snap: shift by <= 0.05 mm so pad 1's centre sits on the router's 0.1 mm grid (parts whose
    position is not a datum); the fine-pitch pads then leave on a grid column."""
    if face == W.REAR and not fp.IsFlipped():
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.SetOrientationDegrees(float(rot))
    tx, ty = W.k(u, v)
    ax, ay = anchor_point(fp, anchor)
    p = fp.GetPosition()
    fp.SetPosition(pcbnew.VECTOR2I(int(p.x + fmm(tx - ax)), int(p.y + fmm(ty - ay))))
    if snap:
        p1 = sorted(fp.Pads(), key=lambda q: (q.GetNumber() != "1", q.GetNumber()))[0].GetPosition()
        x, y = pcbnew.ToMM(p1.x), pcbnew.ToMM(p1.y)
        dx, dy = round(x / 0.1) * 0.1 - x, round(y / 0.1) * 0.1 - y
        p = fp.GetPosition()
        fp.SetPosition(pcbnew.VECTOR2I(int(p.x + fmm(dx)), int(p.y + fmm(dy))))


def pad_xy(fp, num):
    ps = [p for p in fp.Pads() if p.GetNumber() == num]
    return (sum(pcbnew.ToMM(p.GetPosition().x) for p in ps) / len(ps), sum(pcbnew.ToMM(p.GetPosition().y) for p in ps) / len(ps))


def orient_ok(ref, fp):
    if ref == "J3":
        # pin n over module pin n: pin 1 at the drawing's pin-1 position (FP.stacker_pins, NHD rev 7 drawing)
        a, z = pad_xy(fp, "1"), pad_xy(fp, "20")
        want1 = W.k(*W.FP.stacker_pins()[0])
        return math.dist(a, want1) < 0.01 and abs(z[1] - a[1]) < 0.01
    if ref == "J7":
        a, z = pad_xy(fp, "1"), pad_xy(fp, "12")
        return a[0] - z[0] > 20 and abs(z[1] - a[1]) < 0.01
    if ref in ("J8", "J9"):
        s = [pad_xy(fp, str(n)) for n in range(1, 11)]
        sc = (sum(x for x, _ in s) / 10, sum(y for _, y in s) / 10)
        m = pad_xy(fp, "MP")
        dx = m[0] - sc[0]
        return (dx > 1.0) if ref == "J8" else (dx < -1.0)
    raise KeyError(ref)


def courtyard(fp):
    lay = (pcbnew.B_CrtYd,) if fp.IsFlipped() else (pcbnew.F_CrtYd,)
    bb = layer_bbox(fp, lay)
    x0, y0, x1, y1 = [pcbnew.ToMM(v) for v in bb]
    for p in fp.Pads():
        pb = p.GetBoundingBox()
        x0, y0 = min(x0, pcbnew.ToMM(pb.GetLeft())), min(y0, pcbnew.ToMM(pb.GetTop()))
        x1, y1 = max(x1, pcbnew.ToMM(pb.GetRight())), max(y1, pcbnew.ToMM(pb.GetBottom()))
    return box(x0, y0, x1, y1)


def span(pads):
    xs = [pcbnew.ToMM(p.GetPosition().x) for p, _, _ in pads]
    ys = [pcbnew.ToMM(p.GetPosition().y) for p, _, _ in pads]
    return (max(xs) - min(xs)) + (max(ys) - min(ys))


def bite_areas(name):
    u0, v0, u1, v1 = W.UI_OUTLINE_UV if name == "ui" else W.TAB_OUTLINE_UV
    d, hw = W.BITE_KEEPOUT_DEPTH, W.BITE_KEEPOUT_WIDTH / 2
    out = []
    for edge, pos in W.BITE_SITES[name].items():
        for s in pos:
            if edge == "top":
                a, c = (s - hw, v1 - d), (s + hw, v1 + 1)
            elif edge == "bottom":
                a, c = (s - hw, v0 - 1), (s + hw, v0 + d)
            elif edge == "left":
                a, c = (u0 - 1, s - hw), (u0 + d, s + hw)
            else:
                a, c = (u1 - d, s - hw), (u1 + 1, s + hw)
            (x0, y1), (x1, y0) = W.k(*a), W.k(*c)
            out.append(box(x0, y0, x1, y1))
    return out


# ------------------------------------------------------------------ silk reference designators (review m9)
REF_H, REF_T, REF_GAP = 1.0, 0.16, 0.25     # JLC silk guidance: text >= 1 mm, stroke >= 0.153 mm


def place_refs(b, fps, outline):
    """Put each reference designator on its part's silk layer where it fits: beside the courtyard, clear of every pad
    and hole by 0.2 mm (mask openings), of the board edge by 0.5 mm, of other parts' courtyards on that side and of
    every other silk item. Parts with no free spot keep their reference on the fab layer only. Returns (placed, skipped)."""
    inner = outline.buffer(-0.5)
    pads = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
    for fp in fps.values():
        for p in fp.Pads():
            bb = p.GetBoundingBox()
            g = box(*[pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]).buffer(0.2)
            if p.GetDrillSize().x > 0 or p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.F_Mask):
                pads[pcbnew.F_SilkS].append(g)
            if p.GetDrillSize().x > 0 or p.IsOnLayer(pcbnew.B_Cu) or p.IsOnLayer(pcbnew.B_Mask):
                pads[pcbnew.B_SilkS].append(g)
    silk = {pcbnew.F_SilkS: [], pcbnew.B_SilkS: []}
    for fp in fps.values():
        for it in fp.GraphicalItems():
            if it.GetLayer() in silk:
                bb = it.GetBoundingBox()
                silk[it.GetLayer()].append(box(*[pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]).buffer(0.15))
    for d in b.GetDrawings():
        if d.GetLayer() in silk:
            bb = d.GetBoundingBox()
            silk[d.GetLayer()].append(box(*[pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom())]).buffer(0.15))
    crt = {ref: courtyard(fp) for ref, fp in fps.items()}
    placed, skipped = [], []
    for ref in sorted(fps):
        fp = fps[ref]
        lay = pcbnew.B_SilkS if fp.IsFlipped() else pcbnew.F_SilkS
        f = fp.Reference()
        f.SetLayer(lay)
        f.SetTextSize(pcbnew.VECTOR2I(fmm(REF_H), fmm(REF_H)))
        f.SetTextThickness(fmm(REF_T))
        f.SetVisible(True)
        f.SetTextAngleDegrees(0)
        f.SetKeepUpright(True)
        cy = crt[ref]
        x0, y0, x1, y1 = cy.bounds
        cx, cyy = (x0 + x1) / 2, (y0 + y1) / 2
        f.SetPosition(V(cx, cyy))
        bb = f.GetBoundingBox()
        w = pcbnew.ToMM(bb.GetWidth())
        h = pcbnew.ToMM(bb.GetHeight())
        cands = []
        for k_ in range(0, 6):
            g = REF_GAP + 0.6 * k_
            cands += [(cx, y0 - g - h / 2), (cx, y1 + g + h / 2), (x0 - g - w / 2, cyy), (x1 + g + w / 2, cyy)]
        obst = [o for r2, o in crt.items() if r2 != ref and fps[r2].IsFlipped() == fp.IsFlipped()] + pads[lay] + silk[lay]
        done = False
        for (px, py) in cands:
            tb = box(px - w / 2, py - h / 2, px + w / 2, py + h / 2)
            if not inner.contains(tb) or any(tb.intersects(o) for o in obst):
                continue
            f.SetPosition(V(px, py))
            silk[lay].append(tb.buffer(0.2))
            placed.append(ref)
            done = True
            break
        if not done:
            f.SetVisible(False)
            f.SetPosition(V(cx, cyy))
            skipped.append(ref)
    return placed, skipped


# ------------------------------------------------------------------ main build
def build(name, comps, nets, log):
    refs = sorted(r for r in comps if W.board_of(r) == name)
    write_project(name)
    b = shell_board(name)
    b.GetDesignSettings().SetBoardThickness(fmm(W.THICKNESS))
    pin_net = {(r, p): n for n, nodes in nets.items() for r, p in nodes if r in refs}
    for n in sorted(set(pin_net.values())):
        b.Add(pcbnew.NETINFO_ITEM(b, n))
    root = uid(f"{name}/root")
    fps = {}
    libs = set()
    for ref in refs:
        c = comps[ref]
        lib, fpn = c["fp"].split(":", 1)
        dst = PCB / "libs" / f"{lib}.pretty"
        dst.mkdir(parents=True, exist_ok=True)
        src = lib_dir(lib) / f"{fpn}.kicad_mod"
        shutil.copy2(src, dst / f"{fpn}.kicad_mod")
        libs.add(lib)
        fp = pcbnew.FootprintLoad(str(dst), fpn)
        if fpn in W.PAD_WIDTH_OVERRIDE or fpn in W.DRILL_OVERRIDE:
            # the vendored copy carries the change too (pcb/libs is the project's library, not KiCad's)
            for p in fp.Pads():
                if fpn in W.PAD_WIDTH_OVERRIDE:
                    s = p.GetSize(pcbnew.F_Cu)
                    p.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(s.x, fmm(W.PAD_WIDTH_OVERRIDE[fpn])))
                if fpn in W.DRILL_OVERRIDE and p.GetDrillSize().x > 0:
                    p.SetDrillSize(V(W.DRILL_OVERRIDE[fpn], W.DRILL_OVERRIDE[fpn]))
            pcbnew.PCB_IO_MGR.FindPlugin(pcbnew.PCB_IO_MGR.KICAD_SEXP).FootprintSave(str(dst), fp)
            fp = pcbnew.FootprintLoad(str(dst), fpn)
        models3d.attach(fp, f"{lib}:{fpn}")   # parts with no model get their tracked envelope (models3d.py)
        fp.SetReference(ref)
        fp.SetFPID(pcbnew.LIB_ID(lib, fpn))
        fp.SetValue(c["mpn"])
        fp.Value().SetVisible(False)
        fp.SetField("MPN", c["mpn"])
        fp.SetField("SourceInstance", c["path"])
        fp.GetField("MPN").SetVisible(False)
        fp.GetField("SourceInstance").SetVisible(False)
        fp.SetPath(pcbnew.KIID_PATH(f"/{root}/{c['tstamp']}"))
        b.Add(fp)
        for pad in fp.Pads():
            n = pin_net.get((ref, pad.GetNumber()))
            if n:
                pad.SetNet(b.FindNet(n))
        fps[ref] = fp
    # ---- placement
    for ref in refs:
        _, face, u, v, rot, anchor = W.P[ref]
        if ref == "U8":
            u, v = W.tmag_package_centre()
        fp = fps[ref]
        if rot is None:
            for r in (0, 90, 180, 270):
                place(fp, face, u, v, r, anchor)
                if orient_ok(ref, fp):
                    break
            else:
                raise SystemExit(f"{ref}: no rotation meets '{W.ORIENT[ref]}'")
        else:
            place(fp, face, u, v, rot, anchor, snap=ref not in W.DATUM_PARTS)
        fp.Reference().SetVisible(False)
    # overlaps: courtyards on the same side; a through-hole pin inside a part's courtyard on the other side
    bad = []
    rs = list(refs)
    for i, a in enumerate(rs):
        for c_ in rs[i + 1:]:
            fa, fc = fps[a], fps[c_]
            if fa.IsFlipped() == fc.IsFlipped():
                if courtyard(fa).intersection(courtyard(fc)).area > 1e-6:
                    bad.append((a, c_))
                continue
            for f1, f2 in ((fa, fc), (fc, fa)):
                cy = courtyard(f2).buffer(0.3)
                if any(p.GetDrillSize().x > 0 and cy.contains(Point(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
                       for p in f1.Pads()):
                    bad.append((f1.GetReference(), f2.GetReference(), "THT pin under"))
    if bad:
        raise SystemExit(f"{name}: courtyards overlap: {bad}")
    # ---- outline, holes, keep-outs
    draw_outline(b, name)
    outline = outline_poly(name)
    holes = W.UI_HOLES if name == "ui" else W.TAB_HOLES
    hard = []
    for k_, (u, v, d, ko, kind) in enumerate(holes, 1):
        if name == "ui" and (u, v) in W.NOTCHED:
            pass                           # the notch is part of the outline: no drilled hole
        else:
            add_hole(b, f"H{k_}", u, v, d)
        g = Point(*W.k(u, v)).buffer(ko, 48)
        keepout(b, f"H{k_}_keepout", g)
        hard.append(g)
    # panel breakaway sites: no track, via or plane within BITE_KEEPOUT_DEPTH of a mouse-bite tab (review m8)
    for k_, g in enumerate(bite_areas(name) if W.BITE_KEEPOUT else [], 1):
        keepout(b, f"BITE{k_}_keepout", g)
        hard.append(g)
    # ---- planes
    for lname, net in W.PLANES.items():
        plane(b, net, lname, box(*outline.bounds), 1)
    # ---- route
    r = RT.Router(b, outline, hard, log=log)
    r.paint_pads(fps.values())
    stats = {"fanout_fail": [], "route_fail": []}
    plane_layer = {W.V3: "In1.Cu", W.GND: "In2.Cu"}
    for net in (W.GND, W.V3):
        for p, fp, lis in r.pads.get(net, []):
            if p.GetDrillSize().x > 0:
                continue                    # THT: joins the plane directly
            n_ = 2 if (fp.GetReference(), p.GetNumber()) in W.POWER_PADS else 1
            if not r.fanout(net, p, lis, n_):
                stats["fanout_fail"].append(f"{fp.GetReference()}.{p.GetNumber()}")
    sig = sorted((n for n in r.pads if n not in (W.GND, W.V3) and n), key=lambda n: (len(r.pads[n]), n))
    snap = r.snapshot()
    order = list(sig)
    best = None
    for attempt in range(4):            # rip up everything and reroute with the failed nets moved to the front
        r.restore(snap)
        failed = []
        for net in order:
            if not r.route_net(net):
                failed.append(net)
        log(f"  {name} attempt {attempt + 1}: failed {failed}")
        if best is None or len(failed) < len(best[0]):
            best = (failed, r.snapshot(), attempt + 1)
        if not failed:
            break
        order = failed + [n for n in order if n not in failed]
    failed, keep, n_att = best
    stats["route_fail"] = failed
    stats["attempts"] = attempt + 1
    stats["kept_attempt"] = n_att
    # once everything routes, try a few other fixed net orders; one replaces the first routing only if it has no more
    # signal vias and no more signal track and fewer of one (deterministic; DECISIONS U34: changes after review are Pareto)
    def cost(snap_):
        _, tr, vi = snap_[0], snap_[1], snap_[2]
        sig_v = sum(1 for n_, _ in vi if n_ not in (W.GND, W.V3))
        sig_l = sum(math.dist(a_, c_) for n_, _, a_, c_, _ in tr if n_ not in (W.GND, W.V3))
        return (sig_v, round(sig_l, 3))
    if not failed:
        base = list(order)
        trials = {"as_routed": (cost(keep), keep)}
        alts = {"reversed": base[::-1],
                "most_pins_first": sorted(sig, key=lambda n: (-len(r.pads[n]), n)),
                "longest_span_first": sorted(sig, key=lambda n: (-span(r.pads[n]), n))}
        for nm, od in alts.items():
            r.restore(snap)
            if all(r.route_net(net) for net in od):
                s_ = r.snapshot()
                trials[nm] = (cost(s_), s_)
        # an alternative replaces the first routing only if it is no worse on both counts and better on one (Pareto)
        c0 = trials["as_routed"][0]
        dom = [k_ for k_, v in trials.items() if v[0][0] <= c0[0] and v[0][1] <= c0[1] and v[0] != c0]
        pick = min(dom, key=lambda k_: trials[k_][0]) if dom else "as_routed"
        stats["order_trials"] = {k_: list(v[0]) for k_, v in trials.items()}
        stats["order_kept"] = pick
        keep = trials[pick][1]
        log(f"  {name} order trials {stats['order_trials']} -> {pick}")
    r.restore(keep)
    r.emit()
    # ---- text
    t = pcbnew.PCB_TEXT(b)
    t.SetText({"ui": "TEMPER UI L1  front = fascia", "tab": "TEMPER SENSOR TAB L1"}[name])
    t.SetLayer(pcbnew.B_SilkS)
    t.SetMirrored(True)
    x0, y0, x1, y1 = outline.bounds
    t.SetPosition(V((x0 + x1) / 2 + (-40 if name == "ui" else 8), y1 - 2.2 if name == "ui" else y0 + 2.5))
    t.SetTextSize(pcbnew.VECTOR2I(fmm(1.2), fmm(1.2)))
    t.SetTextThickness(fmm(0.18))
    b.Add(t)
    placed, skipped = place_refs(b, fps, outline)
    stats["silk_refs_placed"] = len(placed)
    stats["silk_refs_skipped"] = skipped
    filler = pcbnew.ZONE_FILLER(b)
    filler.Fill(b.Zones())
    pcbnew.SaveBoard(str(PCB / f"{name}.kicad_pcb"), b)
    return stats, libs


def main():
    pcbnew.KIID.SeedGenerator(20261128)   # deterministic item UUIDs, so a rebuild saves identical files
    PCB.mkdir(exist_ok=True)
    EV.mkdir(parents=True, exist_ok=True)
    comps, nets = parse_netlist()
    missing = sorted(set(comps) - set(W.P))
    if missing:
        raise SystemExit(f"parts with no placement: {missing}")
    log = []
    out = {}
    all_libs = {"Temper_UI_holes"}
    if (PCB / "libs").exists():
        shutil.rmtree(PCB / "libs")         # vendored afresh each build
    for name in ("ui", "tab"):
        stats, libs = build(name, comps, nets, lambda s: (log.append(s), print(s)))
        all_libs |= libs
        out[name] = stats
        print(name, json.dumps(stats))
    (PCB / "fp-lib-table").write_text("(fp_lib_table\n  (version 7)\n" + "".join(
        f'  (lib (name "{lb}") (type "KiCad") (uri "${{KIPRJMOD}}/libs/{lb}.pretty") (options "") (descr ""))\n'
        for lb in sorted(all_libs)) + ")\n")
    (EV / "route-log.json").write_text(json.dumps({"boards": out, "log": log}, indent=1) + "\n")
    if any(v["fanout_fail"] or v["route_fail"] for v in out.values()):
        raise SystemExit("routing incomplete")


if __name__ == "__main__":
    main()
