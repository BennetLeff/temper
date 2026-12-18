"""Read pinned PCB, catalog and quote formats. Keep each revision's references separate."""

import csv
import io
import json
import math
import re
import sys
import zipfile
from pathlib import Path

ps, trial, original, output = map(Path, sys.argv[1:])
mfg = ps / "validation-results/08-manufacturing-package/native-21"
order = mfg / "owner-items/order"
pcb = json.loads(Path("boards.json").read_text())
geo = json.loads(Path("registered.json").read_text())
fit = json.loads(Path("fit.json").read_text())
cat = {p["name"]: p for p in json.loads((original / "catalog.json").read_text())}
ledger = json.loads((ps / "native-21/verification/datasheet-ledger/ledger-report.json").read_text())
envelopes = json.loads((ps / "validation-plan/enclosure-fit/native21-envelopes.json").read_text())
jobs = {"r8": "R8", "ui": "UI", "tab": "Tab", "s57": "U61", "stage15b": "Stage15b"}
rows = []


def add(section, board, item, state, evidence, need):
    fields = [section, board, item, state, evidence, need]
    assert all(isinstance(v, str) and v.strip() and not set("\n\t\r") & set(v) for v in fields), (
        fields
    )
    rows.append(fields)


def read(path, sep="\t"):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f, delimiter=sep))


def indexed(data, key):
    table = {key(r): r for r in data}
    assert len(table) == len(data), "duplicate identity"
    return table


def explode(data, field):
    return indexed(
        [dict(r, ref=ref.strip()) for r in data for ref in r[field].split(",")], lambda r: r["ref"]
    )


def pads(job, ref):
    return indexed(
        [
            {"pin": int(n), "net": net, "x": x, "y": y}
            for n, net, x, y in pcb[job]["refs"][ref]["pads"]
            if n.isdecimal()
        ],
        lambda p: p["pin"],
    )


def refs(job):
    return {ref for ref, fp in pcb[job]["refs"].items() if not fp["excluded"]}


def natural(s):
    return re.sub(r"\d+", lambda n: n[0].zfill(6), s)


def label(fp):
    return ", ".join(fp["models"]) or "no linked model"


def qrows(path):
    with q.open(path) as f:
        return list(csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig")))


def footprint(job, ref, state, evidence, need):
    fp = pcb[job]["refs"][ref]
    add("Footprints", jobs[job], ref, state, f"{fp['value']} · {fp['face']} · {evidence}", need)


assert len(pcb) == 5 and not any(fp["dnp"] for b in pcb.values() for fp in b["refs"].values())
for job, b in pcb.items():
    for ref in set(b["refs"]) - refs(job):
        footprint(
            job, ref, "Feature", "Excluded from BOM", "Check board feature and access separately."
        )
for ref in refs("stage15b"):
    fp = pcb["stage15b"]["refs"][ref]
    footprint(
        "stage15b", ref, "Inventory", label(fp), "Selected board only. No U61 evidence transferred."
    )

# Quote records are per distinct placement. Quantity multipliers belong only to the RFQ.
body = order / "body-rfq03"


def key(r):
    return (r["Job"], r["Ref"])


models = indexed(read(body / "bodies.tsv"), key)
edge = indexed(read(body / "review.tsv"), key)
sensitivity = read(body / "sensitivity.tsv")
sensitive = {key(r) for r in sensitivity}
assert len(edge) == 27 and len(sensitive) == 3 and not set(edge) & sensitive
assert set(models) == {(j, r) for j in ("r8", "ui", "tab") for r in refs(j)}
assert set(edge) == {k for k, v in models.items() if float(v["STEP_gap_mm"]) < 2.5}
balances = indexed(read(trial / "panel/availability.tsv"), lambda r: r["Code"])
with zipfile.ZipFile(order / "quote-jlc/Temper-RFQ03-QUOTE-ONLY.zip") as q:
    assert len(q.namelist()) == len(set(q.namelist()))
    assert q.read("requirements.tsv") == (trial / "parts/requirements.tsv").read_bytes()
    req = read(trial / "parts/requirements.tsv")
    assert len(req) == 119
    for job, count in (("r8", 3), ("ui", 2), ("tab", 4)):
        stem = f"{job}/REVIEW-" + ("" if job == "r8" else job + "-")
        bom = explode(qrows(stem + "bom.csv"), "Designator")
        cpl = indexed(qrows(stem + "cpl.csv"), lambda r: r["Designator"])
        lines = explode([r for r in req if r["Job"] == job], "Refs")
        assert set(bom) == set(cpl) == set(lines) == refs(job)
        for ref, line in lines.items():
            k = (job, ref)
            b = models[k]
            code = line["Code"]
            assert line["JLC_model"] == bom[ref]["Comment"] and code == bom[ref]["LCSC Part #"]
            assert int(line["Build_count"]) == count
            assert cpl[ref]["Layer"] == b["Face"] == pcb[job]["refs"][ref]["face"]
            state, need = "Screened", "Confirm placement, solder and assembly variation."
            if k in edge:
                state, need = "Review", "Resolve panel clearance and separation tooling."
            elif k in sensitive:
                state, need = "Review", "Check maximum dimensions and inward edge shift."
            if int(balances[code]["Balance_before_loss"]) < 0:
                state, need = (
                    "Blocked",
                    "Recheck exact stock and allocation. Prior observation only.",
                )
            info = f"{code} · {line['Drawing_MPN']} · {b['Model_source']} STEP · {float(b['STEP_gap_mm']):.3f} mm to {b['Nearest_side'].lower()} edge"
            footprint(job, ref, state, info, need)
    pins = list(csv.DictReader(io.StringIO(q.read("pins.tsv").decode()), delimiter="\t"))
    assert len(indexed(pins, lambda p: (p["job"], p["connector"], p["pin"]))) == 87
    for p in pins:
        pad = pads(p["job"], p["connector"])[int(p["pin"])]
        assert (
            pad["net"] == p["net"]
            and abs(pad["x"] - float(p["X_mm"])) <= 0.000501
            and abs(pad["y"] - float(p["Y_down_mm"])) <= 0.000501
        )
for (job, ref), rec in edge.items():
    add(
        "Edge limits",
        jobs[job],
        ref,
        "Review",
        f"{rec['Face']} · {rec['Nearest_side']} · nominal {float(rec['STEP_gap_mm']):.3f} mm",
        "Obtain panel and tool positions against the 2.5 mm project screen.",
    )
for r in sensitivity:
    add(
        "Edge limits",
        jobs[r["Job"]],
        r["Ref"] + " · " + r["Basis"],
        "Review",
        f"Nominal {float(r['Nominal_STEP_mm']):.3f} mm · centered maximum {float(r['Centered_part_mm']):.3f} mm · with 0.20 mm shift {float(r['Centered_minus_0.2_mm']):.3f} mm",
        "Replace assumed edge shift with actual registration and placement bounds.",
    )

# A linked model string is not evidence of a solid in the exported STEP.
fab = mfg / "fab"
master = explode(read(fab / "bom-jlcpcb.csv", ","), "Designator")
assembly = explode(read(fab / "bom-jlcpcb-order.csv", ","), "Designator")
positions = indexed(read(fab / "cpl-jlcpcb-order.csv", ","), lambda r: r["Designator"])
assert set(positions) == set(master) == refs("s57") and set(master) - set(assembly) == {
    "BR1",
    "RV1",
    "F1",
}
details = ledger["entries_detail"]
hist = indexed(
    [dict(item, ref=ref, mpn=mpn) for mpn, item in details.items() for ref in item["designators"]],
    lambda r: r["ref"],
)
assert set(hist) == set(master) and len(details) == 95
step = set(geo["power"]) - {"BOARD"}
assert not step & set(envelopes) and step | set(envelopes) == set(master)
for ref, row in master.items():
    fp = pcb["s57"]["refs"][ref]
    assert positions[ref]["Layer"] == fp["face"]
    mpn = row["Manufacturer Part Number"]
    e = hist[ref]
    if ref in assembly:
        assert assembly[ref]["Manufacturer Part Number"] == mpn
    if ref not in assembly:
        state, need = (
            "Excluded",
            "Reserved in geometry. Keep outside the historical assembly scope.",
        )
    elif ref in envelopes:
        state, need = "Review", "Verify the physical body, position and mating limits."
    elif re.search("provisional|envelope", label(fp), re.I) or ref in {"PS2", "C1", "C2"}:
        state, need = "Review", "Validate the substitute shape against the ordered package."
    else:
        state, need = "Screened", "Confirm actual package, installed dimensions and clearance."
    if e["mpn"] != mpn:
        assert ref in ("J3", "J11")
        need = "Resolve header suffix, housing, holes and latch profile."
    shape = (
        f"{envelopes[ref]:g} mm fallback box"
        if ref in envelopes
        else f"{geo['power'][ref]} STEP solid(s)"
    )
    footprint(
        "s57", ref, state, f"{mpn} · {shape} · {label(fp)} · prior ledger {e['status']}", need
    )
for mpn, entry in details.items():
    refs_ = ", ".join(entry["designators"])
    gaps = entry["gaps"]
    layout = entry["unchecked_layout"]
    pending = (
        "Review the individual gap and layout records for this historical part."
        if gaps or layout
        else "Recheck revision, lot and assumptions before use."
    )
    for i, gap in enumerate(gaps, 1):
        add("Ledger gaps", "U61", f"{mpn} #{i}", "Review", refs_, " ".join(gap.split()))
    add(
        "Prior ledger",
        entry["class"],
        mpn,
        "Review" if entry["status"] == "PARTIAL" else "Recorded",
        f"{refs_} · {entry['status']} · gaps {len(gaps)} · unchecked layout items {len(layout)}",
        pending,
    )
    for i, gap in enumerate(layout):
        add("Layout checks", "U61", mpn + " #" + str(i + 1), "Review", refs_, " ".join(gap.split()))


# Cross-board pin comparisons are deliberately separate for the two power boards.
def cleaned(net):
    return {"V3V3": "v3v3", "GND": "selv_gnd"}.get(net, net)


for left, lref, right, rref, num in [
    ("stage15b", "J4", "r8", "J4", 16),
    ("s57", "J4", "r8", "J4", 16),
    ("r8", "J7", "ui", "J7", 12),
    ("ui", "J8", "tab", "J9", 10),
]:
    lhs = pads(left, lref)
    rhs = pads(right, rref)
    assert set(lhs) == set(rhs) == set(range(1, num + 1))
    for pin in sorted(lhs):
        a, b = lhs[pin]["net"], rhs[pin]["net"]
        assert a and b
        mismatch = cleaned(a) != cleaned(b)
        assert mismatch == (left == "stage15b" and pin == 1)
        add(
            "Pin pairs",
            jobs[left] + " / " + jobs[right],
            f"{lref}.{pin} to {rref}.{pin}",
            "Blocked" if mismatch else "Screened",
            a + " → " + b,
            "Keep disconnected. Supply versus logic feedback."
            if mismatch
            else "Verify the actual harness contact order and function.",
        )
# Include every named connector, even when the archive has no corresponding wire.
for job in jobs:
    for ref in sorted(pcb[job]["refs"]):
        if not re.fullmatch("J[0-9]+", ref):
            continue
        if job == "stage15b" and ref in ("J2", "J5", "J7", "J8", "J9", "J10"):
            # Each legacy post has four physical holes on the same electrical pin.
            holes = [p for p in pcb[job]["refs"][ref]["pads"] if p[0].isdecimal()]
            assert (
                len(holes) == 4
                and len({(n, net) for n, net, *_ in holes}) == 1
                and holes[0][0] == "1"
            )
            nets = {1: {"net": holes[0][1] + " (four holes)"}}
        else:
            nets = pads(job, ref)
        pinlist = " · ".join(f"{n} {nets[n]['net'] or 'unassigned'}" for n in sorted(nets))
        quoted = sum(v["job"] == job and v["connector"] == ref for v in pins)
        if quoted:
            assert quoted == len(nets)
        text = "Outside RFQ" if job in ("s57", "stage15b") else f"{quoted} in quote pin sheet"
        add(
            "Connector nets",
            jobs[job],
            ref,
            "Inventory",
            f"{len(nets)} numbered · {text} · {pinlist}",
            "Confirm mating harness, keyed orientation and continuity.",
        )


def centre(box):
    return [(box[k] + box[k + 3]) / 2 for k in range(3)]


landings = {}
old_routes = indexed(
    json.loads((original / "evidence/harness/harness-list.json").read_text())["routes"],
    lambda r: r["route"],
)
changed_ends = set()
assert len(old_routes) == 25

for name, side, pt, od, target, gap, ref, newgap in geo["ends"]:
    old = old_routes[name]["end_" + side + "_point"]
    delta = math.dist(pt, old)
    if delta > 0.1:  # coordinates in the old list were rounded to tenths
        changed_ends.add((name, side))
        purpose = (
            "Installed coil bead supersedes the listed carrier point."
            if name == "harness_NTC_coil_to_thermal_sense"
            else "Revised in the isolated J3 and J11 guide study."
        )
        add(
            "Route changes",
            "R43 / U61",
            name.removeprefix("harness_") + " · " + side.upper(),
            "Review",
            f"{delta:.2f} mm from listed center · {old} → {[round(v, 3) for v in pt]}",
            purpose + " Regenerate the harness drawing before use.",
        )
    state = "Screened"
    note = "Geometric landing only. Confirm intended contact and retention."
    if target.startswith("harness_"):
        state, note = (
            "Review",
            "Check breakout to the cartridge cable. A splice is not a header landing.",
        )
    elif gap > od / 2 + 3:
        state, note = "Blocked", "Resolve the modeled gap at this end."
    if ref:
        assert ref not in landings
        landings[ref] = (name, pt, target, newgap, od)
        if ref in ("J9", "J12"):
            state, note = "Blocked", "Replace legacy harness data. See the R8 connector comparison."
        elif ref in ("J4", "U4"):
            state, note = (
                "Review",
                "Confirm the plug or antenna jack. The exported bounds omit the cable termination.",
            )
    extra = f" · R8 {ref} body {newgap:.3f} mm" if ref else ""
    add(
        "Route ends",
        "R43 / U61",
        f"{name.removeprefix('harness_')} · {side.upper()}",
        state,
        f"{target} · center to solid {gap:.3f} mm · OD {od:g} mm{extra}",
        note,
    )
assert changed_ends == {
    ("harness_NTC_coil_to_thermal_sense", "a"),
    ("harness_TCO_J3p1_to_sink_TCO", "a"),
    ("harness_TCO_glass_TCO_to_J3p2", "b"),
    ("harness_mains_J11_to_PS3_AC", "a"),
}
assert {(r[0], r[1]) for r in geo["ends"]} == {(n, side) for n in old_routes for side in ("a", "b")}
expected = {r for r in refs("r8") if re.fullmatch(r"J\d+", r)}
assert expected - set(landings) == {"J14", "J15"} and set(landings) - expected == {"U4"}
for ref in expected:
    record = models["r8", ref]
    x = (float(record["STEP_left_mm"]) + float(record["STEP_right_mm"])) / 2 - 58
    y = 110 - (float(record["STEP_top_Ydown_mm"]) + float(record["STEP_bottom_Ydown_mm"])) / 2
    pins_now = len(pads("r8", ref))
    base = f"R8 {pins_now} pins · STEP center ({x:.3f}, {y:.3f}) mm"
    if ref not in landings:
        purpose = {"J14": "bay sensor", "J15": "face fan"}[ref]
        add(
            "R8 connectors",
            "R8",
            ref,
            "Blocked",
            base + " · no R43 route",
            "Model the " + purpose + " lead, restraint and motion.",
        )
        continue
    name, pt, target, newgap, od = landings[ref]
    prior = cat[target]
    oldx, oldy, _ = centre(prior["bbox"])
    old_count = int(re.search(r"B(\d+)[BP]-", prior["part_number"])[1]) if ref != "J4" else 16
    state, need = "Screened", "Verify fitted profile, flex and retention."
    if ref == "J4":
        state, need = (
            "Review",
            "Check the mated right-angle plug. The R8 export models only the header envelope.",
        )
    elif old_count != pins_now:
        state = "Blocked"
        need = {
            "J9": "Update the food probe lead for four contacts and the 180° orientation.",
            "J12": "Include the third contact and verify the drain termination.",
        }[ref]
    if ref == "J9":
        assert pcb["r8"]["refs"][ref]["angle"] == 180
        assert math.isclose(pads("r8", ref)[1]["x"] - 58, 47.25)
        assert [n["net"] for n in sorted(pads("r8", ref).values(), key=lambda pad: pad["x"])] == [
            "rtd2_force_n",
            "rtd2_sense_n_ext",
            "rtd2_sense_p_ext",
            "rtd2_force_p",
        ]
        assert math.isclose(x - oldx, 76.5) and math.isclose(pt[0], oldx)
    elif ref == "J12":
        assert pads("r8", ref)[3]["net"] == "selv_gnd"
    dx = x - oldx
    add(
        "R8 connectors",
        "R8",
        ref,
        state,
        f"{base} · R43 {old_count} pins · ΔX {dx:+.3f} mm"
        if ref != "J4"
        else base + " · R43 includes the plug",
        need,
    )

for name, method in geo["scope"].items():
    p = cat[name]
    changed = name in geo["changed"]
    state = {"screened": "Screened", "replaced": "Replaced", "reference": "Excluded"}[method]
    text = (
        f"{p['kind']} · "
        + ("rebuilt in trial" if changed else "original R43")
        + " · "
        + (p["part_number"] or "no catalog part number")
    )
    if changed:
        text = f"{p['kind']} · rebuilt in trial · historical part numbers withheld"
    note = {
        "screened": "R8 static screen only. Validate the actual part and attachment.",
        "replaced": "Historical controller proxy removed for the R8 overlay only.",
        "reference": "Reference geometry excluded from the R8 screen.",
    }[method]
    add("Enclosure", p["group"], name, state, text, note)
for ref, name, why in fit["interfaces"]:
    add(
        "Intended contacts",
        "U61",
        ref + " / " + name,
        "Review",
        why,
        "Check seating, permitted contact region and assembly loads.",
    )
for hit in fit["hits"]:
    add(
        "Fit findings",
        "U61",
        hit["ref"] + " / " + hit["part"],
        "Blocked",
        f"{hit['distance_mm']:.3f} mm · below 1 mm in donor fit check",
        "Resolve actual solids and placement. Bounding overlap alone cannot establish interference.",
    )
for ref, name, d in geo["close"]:
    add(
        "R8 proximity",
        "R8",
        ref + " / " + name,
        "Review",
        f"{d:.5f} mm · below 1 mm in controller overlay",
        "Check the contact region, mating geometry or tolerance before relying on this fit.",
    )
for ref, (nominal, expanded) in geo["corridors"].items():
    add(
        "Access columns",
        "R8",
        ref,
        "Review" if expanded else "Screened",
        f"30 mm lift · nominal hits {len(nominal)} · 1 mm wider on each side {len(expanded)} hits",
        "Check the mated plug, wire exit, bend and insertion path separately.",
    )


def nearest_body(job, ref, diameter):
    # Conservative plan distance from a circular hole to both faces' STEP bounds.
    [(_, _, x, y)] = pcb[job]["refs"][ref]["pads"]
    choices = []
    for (board, name), geom in models.items():
        if board == job:
            dx = max(float(geom["STEP_left_mm"]) - x, 0, x - float(geom["STEP_right_mm"]))
            dy = max(
                float(geom["STEP_top_Ydown_mm"]) - y, 0, y - float(geom["STEP_bottom_Ydown_mm"])
            )
            choices.append((math.hypot(dx, dy) - diameter / 2, name, geom["Face"]))
    return min(choices)


# Preserve every warning on the unmodified projects, including those resolved in a trial.
expanded = json.loads((trial / "coverage/expanded.json").read_text())
changes = json.loads((trial / "coverage/centers.json").read_text())
for (job, name), report, change in zip(
    [("r8", "controller"), ("ui", "ui"), ("tab", "tab")], expanded, changes, strict=True
):
    original = json.loads((trial / f"native/reports/{name}-original-1.json").read_text())
    assert report["source"] == name + ".kicad_pcb" and report["ignored_checks"] == []
    assert report["unconnected_items"] == report["schematic_parity"] == []
    markers = report["violations"]
    for rule in original["ignored_checks"]:
        count = sum(m["type"] == rule["key"] for m in markers)
        add(
            "Rule coverage",
            jobs[job],
            rule["key"],
            "Review" if count else "Screened",
            f"Default ignored · enabled in 10.99.0 · {count} warnings",
            "Review individual markers."
            if count
            else "Retain this check when reviewing new artwork.",
        )
    expected_holes = dict(change["holes"])
    remaining = change["affected"].copy()
    for marker in markers:
        obj = marker["items"][0]
        assert marker["severity"] == "warning"
        if marker["type"] == "missing_courtyard":
            ref = obj["description"].removeprefix("Footprint ")
            diameter = expected_holes.pop(ref) / 1e6
            gap_mm, other, face = nearest_body(job, ref, diameter)
            assert pcb[job]["refs"][ref]["excluded"]
            add(
                "DRC warnings",
                jobs[job],
                ref,
                "Review",
                f"Missing courtyard · {diameter:g} mm non-plated hole · rim to {other} ({face}) STEP box in plan {gap_mm:.4f} mm",
                "Check clearance to the installed hardware, supports and tools. The trial leaves this warning visible.",
            )
        else:
            assert marker["type"] == "track_not_centered_on_via"
            via, net, layer, offset, at, width, dia, drill = remaining.pop(obj["uuid"])
            assert via == marker["items"][1]["uuid"]
            action = (
                "Remove collapsed segment"
                if obj["uuid"] in change["deleted"]
                else "Center track end"
            )
            add(
                "DRC warnings",
                jobs[job],
                net + " · " + obj["uuid"][:8],
                "Review",
                f"Off-center track · {layer} · {offset:.6f} mm from via at {at} mm · width {width / 1e6:g} mm",
                action
                + " in the trial. Review the revised copper and repeat checks in the source project before adoption.",
            )
    assert not expected_holes and not remaining

for r in read(trial / "coverage/assumptions.tsv"):
    add("Assumptions", r["Scope"], r["Item"], r["Status"], r["Evidence"], r["Action"])
rows.sort(key=lambda r: (r[0], r[1], natural(r[2])))
with output.open("w", encoding="utf-8", newline="") as stream:
    stream.write("Area\tScope\tItem\tStatus\tEvidence\tNext check\n")
    for row in rows:
        stream.write("\t".join(row) + "\n")
