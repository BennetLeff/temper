"""Screen the first U21 timeout after a final falling WDI edge, entirely offline."""
import json
import sys
from pathlib import Path

TIMEOUT = (900_000_000, 2_500_000_000)
PULSE = (120_000_000, 300_000_000)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), "duplicate JSON field")
    return data


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique)


def fields(data, names):
    require(type(data) is dict and set(data) == set(names.split()), "incorrect fields")


def integer(value):
    require(type(value) is int and value >= 0, "expected nonnegative integer")
    return value


def cache_status(row):
    require(type(row) is list and len(row) == 3, "invalid snapshot")
    age, valid, high = row
    integer(age)
    require(type(valid) is bool and type(high) is bool, "invalid P14 flags")
    if not valid:
        return "invalid"
    if age > 50_000:
        return "expired"
    return "fresh_high" if high else "fresh_low"


def difference(later, earlier):
    return (later[0] - earlier[1], later[1] - earlier[0])


def within(observed, allowed):
    return allowed[0] <= observed[0] and observed[1] <= allowed[1]


def timing(fall, assertion, release):
    timeout = difference(assertion, fall)
    pulse = difference(release, assertion)
    # A single physical RESET falling edge must satisfy both limits.
    first = max(assertion[0], fall[0] + TIMEOUT[0], release[0] - PULSE[1])
    last = min(assertion[1], fall[1] + TIMEOUT[1], release[1] - PULSE[0])
    if first > last:
        result = "outside"
    elif within(timeout, TIMEOUT) and within(pulse, PULSE):
        result = "within"
    else:
        result = "uncertain"
    return dict(timing=result, timeout_ns=timeout, pulse_ns=pulse,
                feasible_assertion_ns=None if last < first else (first, last))


def conditions(data):
    fields(data, "part ambient_mC load_ohm load_pF vdd_min_mV vdd_max_mV mr_min_permille "
                 "wdi_low_max_permille wdi_high_min_permille wdi_max_ns_per_V")
    require(type(data["part"]) is str, "invalid part")
    for name, value in data.items():
        if name != "part":
            integer(value)
    require(data["vdd_min_mV"] <= data["vdd_max_mV"], "reversed VDD bounds")
    require(max(data["mr_min_permille"], data["wdi_high_min_permille"],
                data["wdi_low_max_permille"]) <= 1000, "unsupported logic ratio")
    return [reason for reason, ok in (
        ("device", data["part"] == "TPS3823A-33"),
        ("fixture", (data["ambient_mC"], data["load_ohm"], data["load_pF"]) ==
         (25_000, 1_000_000, 50)),
        ("supply", 3200 <= data["vdd_min_mV"] and data["vdd_max_mV"] <= 5500),
        ("manual reset", data["mr_min_permille"] >= 700),
        ("input levels", data["wdi_low_max_permille"] <= 300 and
         data["wdi_high_min_permille"] >= 700),
        ("input slew", 0 < data["wdi_max_ns_per_V"] <= 100),
    ) if not ok]


def evaluate(data):
    fields(data, "source complete independent_clock wdi_nonfloating pins conditions events_ns p14")
    require(data["pins"] == {"wdi": "U21.4", "reset_n": "U21.1", "mr_n": "U21.3",
                             "vdd": "U21.5"}, "require direct U21 channels")
    require(data["independent_clock"] is True, "require an independent clock")
    require(data["wdi_nonfloating"] is True, "floating WDI can disable the watchdog")
    require(data["source"] in ("synthetic", "recorded"), "unknown source")
    require(data["complete"] is True, "missing continuous capture")
    require(type(data["p14"]) is list, "invalid P14 list")
    cache = [cache_status(row) for row in data["p14"]]
    held = conditions(data["conditions"])
    events = data["events_ns"]
    require(type(events) is list and len(events) >= 6, "incomplete physical trace")
    names, times = [], []
    for row in events:
        require(type(row) is list and len(row) == 3, "invalid event")
        name, lo, hi = row
        require(integer(lo) <= integer(hi), "reversed event interval")
        require(not times or times[-1][1] < lo, "ambiguous event order")
        names.append(name)
        times.append((lo, hi))
    require(names[0] == "begin_low_reset_high", "missing known initial state")
    require(names[-5:] == ["wdi_rise", "last_wdi_fall", "reset_fall",
                          "reset_rise", "end"], "incomplete or disturbed timeout")
    prefix = names[1:-5]
    require(prefix == ["wdi_rise", "wdi_fall"] * (len(prefix) // 2),
            "unexpected physical edge")
    wdi = times[:-3]
    if min(difference(b, a)[0] for a, b in zip(wdi, wdi[1:])) < 100 or \
            difference(times[-3], wdi[-1])[0] < 100:
        held.append("WDI width")
    # Any earlier gap long enough to overlap a possible timeout confounds
    # attribution of the first observed pulse. Include the initial quiet span.
    falls = wdi[::2]
    if any(difference(b, a)[1] >= TIMEOUT[0] for a, b in zip(falls, falls[1:])):
        held.append("ambiguous preceding feed interval")
    result = dict(source=data["source"], p14=cache, holds=held)
    if held:
        result["timing"] = "unqualified"
    else:
        result.update(timing(*times[-4:-1]))
    return result


def main(args):
    try:
        require(len(args) == 1, "expected a single trace JSON path")
        report = evaluate(read(args[0]))
    except (OSError, ValueError, RecursionError) as err:
        report = dict(timing="invalid", reason=str(err))
    print(json.dumps(report, sort_keys=True))
    return 0 if report["timing"] == "within" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
