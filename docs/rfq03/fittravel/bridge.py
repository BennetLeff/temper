"""Transport U674 geometry to the Rust search and replay any returned witness."""

import copy
import csv
import json
import subprocess
import sys
from argparse import ArgumentParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "fitjoint"))
import joint  # noqa: E402 - load the pinned U674 module under -I

pose = joint.pose
check = joint.check
UNIT = pose.U // pose.PM


def down(n):
    return n // UNIT


def up(n):
    return -down(-n)


def solve(binary, data, report, rear):
    # Validate the supplied insertion proof before using any geometry.
    initial, original, before, _ = joint.analyze(data, report, rear)
    pins = pose.read(data)["J3"]
    local = joint.profiles(rear)
    anchors = joint.anchors()
    pivot = tuple((pins[0][k] + pins[-1][k]) // 2 for k in (3, 4))
    seed = dict(original, dy_pm=0)
    m, disks = pose.disks(pose.corners(pins), 1, joint.F(seed["q"]))
    rows = [(down(joint.WX), down(joint.WY), seed["dx_pm"])]
    for x, y in anchors.values():
        check(x % UNIT == y % UNIT == 0, "noninteger component center")
        rows.append((down(x), down(y)))
    for x, y, r in disks:
        rows.append(tuple(n // (m * UNIT) for n in (x, y, r)))
    for pin, row in zip(joint.PINS, pins, strict=True):
        bx, by, d, _, _, w, h, error = row
        left, right, top, bottom, err = local[pin]
        rows.append(
            (
                down(bx),
                down(by),
                up(d // 2 - error),
                down(min(w, h) // 2),
                down(min(-left, right, -top, bottom)),
                down(err),
            )
        )
        left, right, top, bottom, err = joint.projection(row, local[pin], pivot, seed)
        rows.append((down(left), up(right), down(top), up(bottom), up(err)))
    request = "".join(" ".join(map(str, row)) + "\n" for row in rows)
    reply = subprocess.check_output([binary], input=request, text=True).splitlines()
    check(len(reply) in (1, 2), "invalid result length")
    upper, pin, index = map(int, reply[0].split())
    check(1 <= pin <= len(joint.PINS) and 0 <= index < len(anchors), "invalid limiter")
    key = (joint.PINS[pin - 1], list(anchors)[index])
    check(down(before[key]) <= upper, "bound contradicts input pose")
    result = {"initial": initial, "upper_pm": upper, "limiter": "/".join(key)}
    if len(reply) == 2:
        ty, reserve = map(int, reply[1].split())
        check(reserve >= 0, "bad reserve")
        proof = copy.deepcopy(report)
        cert = proof["headers"]["J3"]
        cert.update(dy_pm=ty, reserve_pm=pose.reserve(m, disks, seed["dx_pm"], ty))
        status, _, gaps, _ = joint.analyze(data, proof, rear)
        check(status == "WITNESS" and upper >= pose.PM, "unverified candidate")
        check(
            cert["reserve_pm"] >= 1000 + reserve and down(min(gaps.values())) >= pose.PM + reserve,
            "overstated reserve",
        )
        return dict(
            result,
            status=status,
            extra_pm=reserve,
            proof=proof,
            minimum_rear_pm=down(min(gaps.values())),
        )
    if initial == "WITNESS":
        # Integer rounding can lose a tangency. Preserve a known exact witness.
        return dict(
            result,
            status=initial,
            proof=report,
            extra_pm=0,
            minimum_rear_pm=down(min(before.values())),
        )
    return dict(result, status="EXCLUDED" if upper < pose.PM or initial == "EXCLUDED" else "HOLD")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("binary", type=Path)
    p.add_argument("bores", type=Path)
    p.add_argument("proof", type=Path)
    p.add_argument("rear", type=Path)
    args = p.parse_args()
    try:
        report = json.loads(args.proof.read_bytes())
        data = args.bores.read_bytes()
        pose.run(data, joint.WINDOW, 256, report)
        result = solve(args.binary.resolve(), data, report, args.rear.read_bytes())
    except (
        KeyError,
        ArithmeticError,
        ValueError,
        OSError,
        TypeError,
        AttributeError,
        IndexError,
        subprocess.CalledProcessError,
        csv.Error,
    ) as exc:
        p.error(str(exc))
    print(json.dumps(result, sort_keys=True))
    return int(result["status"] != "WITNESS")


if __name__ == "__main__":
    sys.exit(main())
