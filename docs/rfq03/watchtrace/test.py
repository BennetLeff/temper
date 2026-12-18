"""Synthetic controls plus comparison with the published C readback cases."""
from copy import deepcopy
from itertools import combinations_with_replacement, product
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from evaluate import read, evaluate, timing, TIMEOUT, PULSE, cache_status

base = read("example.json")
edges = base["events_ns"]
assert evaluate(base)["timing"] == "within"
assert evaluate(base)["p14"] == ["fresh_high", "expired"]
assert evaluate(dict(base, p14=[]))["timeout_ns"] == (1_999_999_800, 2_000_000_200)
count = 0
for line in Path("../reelreview/readback.tsv").read_text().splitlines()[1:8]:
    age, valid, high, fresh, ok = map(int, line.split())
    status = cache_status([age, bool(valid), bool(high)])
    assert status.startswith("fresh_") == bool(fresh)
    assert (status == "fresh_high") == bool(ok)
    count += 1
assert count == 7
print("U659 reproduced seven P14 cache cases. At 50001 us the cached HIGH expires independently of RESET.")


def pulse(delay, duration, radius=0):
    assertion = 40_000_000 + delay
    release = assertion + duration
    return dict(base, events_ns=edges[:4] + [
        ["last_wdi_fall", 40_000_000, 40_000_000],
        ["reset_fall", assertion-radius, assertion+radius],
        ["reset_rise", release, release],
        ["end", release+1, release+1]])


for delay, duration, radius, expected in [
        (900, 120, 0, "within"), (1600, 200, 0, "within"),
        (2000, 200, 0, "within"), (2500, 300, 0, "within"),
        (899, 200, 0, "outside"), (2501, 200, 0, "outside"),
        (1500, 119, 0, "outside"), (1500, 301, 0, "outside"),
        (900, 150, 1, "uncertain"), (2500, 200, 1, "uncertain"),
        (1800, 120, 1, "uncertain"), (1800, 300, 1, "uncertain")]:
    report = evaluate(pulse(delay*1_000_000, duration*1_000_000, radius))
    assert report["timing"] == expected, report
print("U660 verified inclusive timing limits, 1600 and 2000 ms, and eight outside or uncertain cases.")

# Both one-dimensional comparisons overlap the specification, but no
# shared assertion time can satisfy both requirements.
conflict = evaluate(pulse(900_000_000, 119_900_000, 1_000_000))
assert conflict["timing"] == "outside" and conflict["feasible_assertion_ns"] is None
assert conflict["timeout_ns"] == (899_000_000, 901_000_000)
assert conflict["pulse_ns"] == (118_900_000, 120_900_000)

# Enumerate actual possible edge triples in small integer neighborhoods
# at all four combinations of the inclusive TI limits.
count = 0
states = set()
spans = list(combinations_with_replacement(range(-2, 3), 2))
for delay, duration in product(TIMEOUT, PULSE):
    for a, b, c in product(spans, repeat=3):
        ranges = [(x+t, y+t) for (x, y), t in zip((a, b, c), (10, 10+delay, 10+delay+duration))]
        ok = []
        total = 0
        for f, r, e in product(*(range(x, y+1) for x, y in ranges)):
            total += 1
            if TIMEOUT[0] <= r-f <= TIMEOUT[1] and PULSE[0] <= e-r <= PULSE[1]:
                ok.append(r)
        expected = "outside" if not ok else ("within" if len(ok) == total else "uncertain")
        result = timing(*ranges)
        assert result["timing"] == expected
        assert result["feasible_assertion_ns"] == ((min(ok), max(ok)) if ok else None)
        count += 1
        states.add(expected)
assert count == 13500 and len(states) == 3
print("U660 matched 13500 interval triples to direct enumeration. Disjoint RESET requirements rejected.")

# Exercise the CLI itself to ensure errors cannot look like successful screens.
def run(path, text, expected):
    path.write_text(text, encoding="utf-8")
    proc = subprocess.run([sys.executable, "-IB", "evaluate.py", str(path)],
                          capture_output=True, text=True)
    result = json.loads(proc.stdout)
    assert proc.returncode == (0 if expected == "within" else 1), result
    assert result["timing"] == expected, result
    assert not proc.stderr
    return result


fixture_changes = [
    ("part", "TPS3823-33"), ("ambient_mC", 26000), ("load_ohm", 999999), ("load_pF", 60),
    ("vdd_min_mV", 3199), ("vdd_min_mV", 3135), ("vdd_max_mV", 5501),
    ("mr_min_permille", 699), ("wdi_low_max_permille", 301),
    ("wdi_high_min_permille", 699), ("wdi_max_ns_per_V", 101)]
unqualified = [dict(base, conditions={**base["conditions"], k:v}) for k,v in fixture_changes]
narrow = deepcopy(base)
narrow["events_ns"][3][1:] = [39_999_800, 39_999_801]  # 99 ns guaranteed
unqualified.append(deepcopy(narrow))
narrow["events_ns"][3][2] -= 1
assert evaluate(narrow)["timing"] == "within"
gap = deepcopy(base)
gap["events_ns"][3][1:] = [910_000_000, 910_000_000]
gap["events_ns"][4][1:] = [919_999_900, 919_999_900]
unqualified.append(gap)

def changed(i, field, value):
    data = deepcopy(base)
    data["events_ns"][i][field] = value
    return data


invalid = [
    dict(base, independent_clock=False), dict(base, wdi_nonfloating=False),
    dict(base, pins=dict(base["pins"], reset_n="P14")),
    dict(base, complete=False), dict(base, complete=1), dict(base, events_ns=[]),
    dict(base, source="assumed"), dict(base, p14=[[5, 1, 1]]),
    dict(base, events_ns=edges[:-2]+edges[-1:]), dict(base, events_ns=edges[:-1]),
    dict(base, events_ns=edges[:5]+edges[-1:], p14=[[0, True, False]]),
    dict(base, events_ns=edges[:5]+[["wdi_rise", 50_000_000, 50_000_000]]+edges[5:]),
    dict(base, events_ns=edges[:5]+[["reset_fall", 90_000_000, 90_000_000],
                                    ["reset_rise", 91_000_000, 91_000_000]]+edges[5:]),
    changed(0, 0, "begin"), changed(1, 1, 0), changed(1, 1, -1), changed(1, 2, True),
    changed(2, 2, 10), changed(2, 0, "wdi_rise"), changed(5, 0, "p14_low"),
    changed(6, 0, "reset_fall"), changed(7, 2, 2.26e9), dict(base, unknown=True),
]
with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp) / "input.json"
    run(path, json.dumps(base), "within")
    run(path, json.dumps(pulse(899_999_999, 200_000_000)), "outside")
    run(path, json.dumps(pulse(900_000_000, 200_000_000, 1)), "uncertain")
    for case in unqualified:
        result = run(path, json.dumps(case), "unqualified")
        assert result["holds"] and "timeout_ns" not in result
    for case in invalid:
        run(path, json.dumps(case), "invalid")
    run(path, '{"complete": false,'+json.dumps(base)[1:], "invalid")
    run(path, "{", "invalid")
print(f"U661 rejected {len(unqualified)} unqualified and {len(invalid)+2} malformed or incomplete records.")
