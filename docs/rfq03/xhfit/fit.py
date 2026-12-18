"""Offline XH checks. Board coordinates and dimensions are in mm."""
import argparse
import csv
import hashlib
import math
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / 'j3posts'
GUARD = .000001
COUNTS = {'J3': 4, 'J7': 12, 'J9': 4, 'J10': 3, 'J12': 3, 'J15': 5}
INSERT = 'post bore_x bore_y min_diameter post_x post_y width height error'.split()
REAR = 'post left right top bottom error'.split()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sources():
    for entry in (HERE / 'inputs.sha256').read_text().splitlines():
        digest, file = entry.split()
        require(hashlib.sha256((HERE / file).read_bytes()).hexdigest() == digest, file)
    rows = {ref: [] for ref in COUNTS}
    for line in (SRC / 'holes').read_text().splitlines():
        ref, i, x, y, direction = line.split()
        pins = rows[ref]
        p = complex(int(x), int(y)) / 1e6
        require(len(pins) + 1 == int(i), 'pin order')
        require(not pins or p - pins[-1] == int(direction) * 2.5, 'pitch')
        pins.append(p)
    require({k: len(v) for k, v in rows.items()} == COUNTS, 'pin count')
    with (SRC / 'sections.tsv').open() as data:
        parts = list(csv.DictReader(data, delimiter='\t'))
    require(len(parts) == 31, 'section count')
    for rec, (post, p) in zip(parts, pins_of(rows)):
        require(post == rec['post'] and p == complex(float(rec['x']), float(rec['y'])), post)
        ref, n = post.split('.')
        bend = .300 if int(n) in (1, COUNTS[ref]) else 0
        require(abs(float(rec['dy_at_z0.095']) - float(rec['dy_at_z0.900'])) == bend, post)
        require(f'{math.hypot(.64, .64 + bend):.6f}' == rec['min_rigid_diameter'], post)
    return rows


def pins_of(rows):
    return [(f'{ref}.{i}', p) for ref, pins in rows.items() for i, p in enumerate(pins, 1)]


def ideal(rows):
    print('header\tspan_mm\tyaw_cap_deg\td_at_half_degree_mm\tdiagonal_deficit_mm')
    for ref, pins in rows.items():
        span = abs(pins[-1] - pins[0])
        max_error = math.sqrt(.475**2 - .320**2) - .320
        cap = 2 * math.asin(max_error / span)

        def diameter(theta):
            return math.hypot(.64 + span * (1 - math.cos(theta)), .64 + span * math.sin(theta))

        lo, hi = 0, cap
        require(diameter(lo) < .95 < diameter(hi), 'yaw bracket')
        for _ in range(60):
            mid = (lo + hi) / 2
            if diameter(mid) > .95:
                hi = mid
            else:
                lo = mid
        delta = math.hypot(.035, .035)
        deficit = delta * math.cos(cap) / 2 - (.475 - .320 * math.sqrt(2))
        require(delta < .05 and deficit > 0, 'midpoint counterexample')
        print(f'{ref}\t{span:.1f}\t{math.degrees(lo):.6f}\t{diameter(math.pi / 360):.6f}\t{deficit:.9f}')


def candidates(disks):
    # A nonempty intersection of disks contains a disk center or a
    # boundary intersection. Every proposed point is independently retested.
    for i, (p, r) in enumerate(disks):
        yield p
        for q, s in disks[:i]:
            d = abs(q - p)
            if d == 0 or d > r+s or d < abs(r-s):
                continue
            x = (d*d + r*r - s*s) / (2*d)
            y = math.sqrt(max(0, r*r - x*x))
            for v in (y, -y):
                yield p + (q-p) * complex(x, v) / d


def insertion(records):
    disks = []
    for x, y, diameter, px, py, width, height, error in records:
        require(min(diameter, width, height) > 0 and error >= 0, 'invalid insertion envelope')
        radius = diameter / 2 - error
        if radius <= GUARD:
            return None
        for dx in (-width/2, width/2):
            for dy in (-height/2, height/2):
                disks.append((complex(x - px - dx, y - py - dy), radius))
    # Shrink the working disks slightly to avoid reporting tangency.
    inner = [(c, r - 2*GUARD) for c, r in disks]
    if min(r for _, r in inner) <= 0:
        return None
    # The mean of feasible candidates stays in every disk by convexity.
    viable = [p for p in candidates(inner) if all(abs(p-c) <= r-GUARD for c, r in disks)]
    if not viable:
        return None
    t = sum(viable) / len(viable)
    slack = min(r - abs(t-c) for c, r in disks) - GUARD
    if slack > 0:
        return t, slack
    return None


def gaps(box):
    left, right, top, bottom, error = box
    require(left < right and top < bottom and error >= 0, 'invalid rear envelope')
    theta = math.pi / 360
    w, h = .800001 + .400001*theta, .400001 + .800001*theta
    result = {}
    for line in (SRC / 'shifted/anchors').read_text().splitlines():
        part, x, y, rotation = line.split()
        if part == 'J3':
            continue
        require(float(rotation) in (0, 180), 'SMD rotation')
        x, y = int(x) / 1e6, int(y) / 1e6
        dx = max(0, x - w - right, left - x - w)
        dy = max(0, y - h - bottom, top - y - h)
        result[part] = math.hypot(dx, dy) - .100 - error - GUARD
    require(len(result) == 8, 'SMD count')
    return result


def screen(rows, file, rear):
    wanted = REAR if rear else INSERT
    pins = [k for k, _ in pins_of(rows) if not rear or k.startswith('J3.')]
    if file == 'template':
        print(*wanted, sep='\t')
        for name in pins:
            print(name + '\t' * (len(wanted)-1))
        return True
    with Path(file).open() as data:
        reader = csv.reader(data, delimiter='\t')
        require(next(reader, []) == wanted, 'column names')
        values = {}
        for row in reader:
            require(len(row) == len(wanted) and row[0] not in values, 'duplicate or malformed row')
            numbers = list(map(float, row[1:]))
            require(all(math.isfinite(v) and abs(v) <= 1000 for v in numbers), 'value outside board range')
            values[row[0]] = numbers
        require(set(values) == set(pins), 'missing or unexpected post')
    passed = True
    if rear:
        print('post\tnearest\tgap_mm\tresult')
        for post in pins:
            distances = gaps(values[post])
            limiting = min(distances, key=distances.get)
            gap = distances[limiting]
            passed &= gap >= 1
            print(post, limiting, f'{gap:.9f}', 'CLEAR' if gap >= 1 else 'HOLD', sep='\t')
    else:
        print('header\tdx_mm\tdy_mm\treserve_mm\tresult')
        for ref, n in COUNTS.items():
            fit = insertion([values[f'{ref}.{i}'] for i in range(1, n+1)])
            if fit is None:
                print(ref, '-', '-', '-', 'NO_WITNESS', sep='\t')
                passed = False
            else:
                t, reserve = fit
                print(ref, f'{t.real:.12f}', f'{t.imag:.12f}', f'{reserve:.9f}', 'WITNESS', sep='\t')
    return passed


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--insert', metavar='TSV')
    group.add_argument('--rear', metavar='TSV')
    args = parser.parse_args()
    try:
        headers = sources()
        if args.insert is None and args.rear is None:
            ideal(headers)
        elif not screen(headers, args.insert or args.rear, args.rear is not None):
            raise SystemExit(1)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
