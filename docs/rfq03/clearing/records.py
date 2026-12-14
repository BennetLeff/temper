"""Transport CSV and JSON fields to the Rust evidence check."""

import csv
import gzip
import json
import sys
from pathlib import Path

ps = Path(sys.argv[1])
vr = ps / "validation-results"
pkg = vr / "08-manufacturing-package/native-21"
c59 = vr / "11-candidates/c59-drain-feed"


def row(*values):
    print(*values, sep="\t")


for name, source in (("BOM", "bom-jlcpcb-order.csv"), ("CPL", "cpl-jlcpcb-order.csv")):
    with (pkg / "fab" / source).open(encoding="utf-8-sig", newline="") as handle:
        for item in csv.DictReader(handle):
            for ref in item["Designator"].split(","):
                row(name, ref, item.get("Manufacturer Part Number", "-"))
for layer in json.loads((ps / "native-21/stackup.json").read_text())["layers"]:
    if layer["type"] == "copper":
        row("STACK", layer["name"], layer["thickness_mm"])
with gzip.open("native-21/verification/native21s57-all-copper.json.gz") as copper:
    source = json.load(copper)
    row("ARCHIVE", len(source["primitives"]), source["kicad_version"])
    for p in source["primitives"]:
        if p["kind"] == "via":
            row("VIA", p["net"], *p["centre"], p["drill_mm"], p["layer"])
        elif p["kind"] == "pad" and p["ref"].startswith("R5."):
            row(
                "PAD",
                p["ref"],
                p["net"],
                *p["centre"],
                p["layer"],
                *(x for v in p["shell"] for x in v),
            )
folder = Path("validation-results/02-protection-timing/shoot-through-f1")
hole = json.loads((folder / "s57_necks_hole.json").read_text())
row("MIN", hole["F1_clearing_I2t"], hole["min_ratio_single_layer"])
for p in hole["segments"]:
    row("SEG", p["net"], p["from"], p["to"], int(p["needs_via_field"]))
    for layer, line in p["per_layer"].items():
        if line:
            row("NECK", p["to"], layer, line["neck_mm"], line["I2t"], line["ratio"])
for p in json.loads((ps / folder / "s57_necks.json").read_text())["segments"]:
    if "via_field_actual_drills" in p:
        field = p["via_field_actual_drills"]
        row(
            "FIELD",
            p["net"],
            field["count"],
            field["I2t"],
            p["via_field_I2t_equal_sharing"],
            p["via_field_count_within_6mm_of_SMD_terminal"],
        )
matrix = json.loads((vr / "12-decisions/f1-data/f1_decision.json").read_text())
row(
    "G4",
    matrix["inputs"]["neck_min_A2s"],
    matrix["inputs"]["f2_clearing_A2s"],
    matrix["inputs"]["i_cont"],
)
for key, candidate in matrix["candidates"].items():
    gates = candidate["gates"]
    row(
        "MATRIX",
        key.split()[0],
        candidate["copper_ratio"],
        gates["G4_copper"],
        gates["G5_F2_selectivity"],
        gates["G2_carrying"],
    )
for item in json.loads((c59 / "fuse-vs-neck.json").read_text())["rows"]:
    row(
        "C59",
        item["fuse"].split()[0],
        item["clearing_I2t"],
        item["carry_A"],
        item["G4_copper"],
    )
melt = json.loads((c59 / "ccmr020-melt.json").read_text())
row(
    "MELT",
    *melt["melt_range_A2s"],
    melt["G5_need_A2s"],
    melt["carry_A_0p75_rule"]["50"],
    melt["carry_A_0p75_rule"]["61"],
)
