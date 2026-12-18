"""Check non-board obstacles along a straight withdrawal. Dimensions in mm."""

import json
from pathlib import Path

from build123d import Box, Pos, import_step

assert Path(".scratch").exists()
parts = {row["name"]: row for row in json.loads(Path("catalog.json").read_text())}
assert len(parts) == 228
own = {
    "J11": {"harness_mains_J11_to_PS3_AC"},
    "J3": {"harness_TCO_J3p1_to_sink_TCO", "harness_TCO_glass_TCO_to_J3p2"},
}
for ref, wires in own.items():
    mate = f"electronics_native21_{ref}_mate"
    x, y, z, X, Y, Z = parts[mate]["bbox"]
    assert z == 27.5 and Z == 44
    sweep = Pos((x + X) / 2, (y + Y) / 2, (z + Z + 30) / 2) * Box(X - x, Y - y, Z + 30 - z)
    # The board and component envelopes have their own checks. The two wires at
    # J3 and the lead at J11 move with their respective connectors.
    omit = wires | {mate, "electronics_native21_board", "electronics_native21_components_ENVELOPE"}
    assert omit <= parts.keys()
    broad = (x - 2, y - 2, z - 2, X + 2, Y + 2, Z + 32)
    for name, row in parts.items():
        if name in omit or row["kind"] == "reference":
            continue
        b = row["bbox"]
        if all(b[k + 3] >= broad[k] and b[k] <= broad[k + 3] for k in range(3)):
            distance = sweep.distance(import_step(row["file"]))
            print(ref, name, round(distance, 3), flush=True)
            assert distance >= 1.0, (ref, name, distance)
