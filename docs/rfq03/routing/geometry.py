"""Project pinned KiCad shapes into GEOS distance records for the Rust check."""

import gzip
import json
import sys
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon

assert shapely.__version__ == "2.2.0"


def shape(p):
    if p["kind"] == "track":
        return LineString([p["start"], p["end"]]), p["width_mm"] / 2
    if p["kind"] == "via":
        return Point(p["centre"]), p["diameter_mm"] / 2
    assert p["kind"] in {"pad", "zone"}
    return Polygon(p["shell"], p["holes"]), 0


def copper(path):
    with gzip.open(path) as f:
        result = json.load(f)
    assert result["kicad_version"] == "10.0.4"
    result.pop("board_sha256")
    route = []
    rest = []
    for p in result["primitives"]:
        if p["kind"] == "track" and p["net"] == "blw_lr":
            route.append(p)
        else:
            rest.append(p)
    result["primitives"] = rest
    return result, route


base, _ = copper(Path("base/copper.json.gz"))
for name in sys.argv[1:]:
    board, route = copper(Path(name) / "copper.json.gz")
    assert board == base, "non-route geometry changed"
    foreign = []
    for p in board["primitives"]:
        if p["layer"] != "B.Cu" or p["net"] == "blw_lr":
            continue
        geometry, radius = shape(p)
        assert geometry.is_valid
        foreign.append((p, geometry, radius))
    for track in route:
        assert track["layer"] == "B.Cu"
        line, radius = shape(track)
        gaps = {}
        for p, geometry, other in foreign:
            group = p["net"] if p["net"] in {"blw_l", "n_filt"} else "other"
            gap = line.distance(geometry) - radius - other
            gaps[group] = min(gaps.get(group, float("inf")), gap)
        print(name, *track["start"], *track["end"], track["width_mm"],
              gaps["blw_l"], gaps["n_filt"], gaps["other"])
