"""Translation and yaw of a single rigid envelope per XH row. Offline only."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
from fractions import Fraction as F
from hashlib import sha256
import io
import json
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'xhfit'))
import fit

# Integer units retain the half-widths of decimal inputs with up to 20 places.
U = 10**21
PM = 10**9                        # picometres per mm, for witness serialization
GUARD = U // 10**6                # 1 nm, only subtracted from positive witnesses
ALL = [(1, F(-1), F(1)), (-1, F(-1), F(1))]
check = fit.require


def number(token):
    check(len(token) <= 48, 'long number')
    x = Decimal(token)
    check(x.is_finite() and x.copy_abs() <= 1000 and -20 <= x.as_tuple().exponent <= 20,
          'nonfinite or unsupported precision/range')
    return int(F(x)*U)


def read(data):
    keys = [name for name, _ in fit.pins_of(fit.sources())]
    lines = csv.reader(io.StringIO(data.decode()), delimiter='\t')
    check(next(lines, []) == fit.INSERT, 'use U640 insertion template')
    values = {}
    for rec in lines:
        check(len(rec) == len(fit.INSERT) and rec[0] not in values, 'duplicate or malformed row')
        row = list(map(number, rec[1:]))
        check(min(row[2], row[5], row[6]) > 0 and row[7] >= 0, 'invalid envelope')
        values[rec[0]] = row
    check(sorted(values) == sorted(keys), 'missing or unexpected post')
    return {ref: [values[f'{ref}.{i+1}'] for i in range(n)] for ref, n in fit.COUNTS.items()}


def corners(row):
    # Rotate around the midpoint of the first and last post-envelope centers.
    px, py = ((row[0][k]+row[-1][k])//2 for k in (3, 4))
    return [(bx-px, by-py, x-px+sx*w//2, y-py+sy*h//2, d//2-err)
            for bx, by, d, x, y, w, h, err in row for sx in (-1, 1) for sy in (-1, 1)]


def disks(points, sign, q, width=F(0)):
    # R = sign * [[a,-b],[b,a]] / m. Center motion over this cell is
    # bounded by width * L1(offset), since the rotation speed is <= 2.
    u, v = q.as_integer_ratio()
    m, a, b = u*u+v*v, sign*(v*v-u*u), sign*2*u*v
    den = width.denominator
    num = width.numerator*m
    return m, [(m*bx-a*x+b*y, m*by-b*x-a*y,
                m*r+(num*(abs(x)+abs(y))+den-1)//den)
               for bx, by, x, y, r in points]


def le_zero(a, b, z):
    """Exactly test a + b sqrt(z) <= 0 for integer inputs and z >= 0."""
    if b > 0:
        return a <= 0 and a*a >= b*b*z
    return a <= 0 or a*a <= b*b*z


def common(ds, shrink=0):
    """Find a center or pairwise circle intersection in every closed disk."""
    circles = [(x, y, r-shrink) for x, y, r in ds]
    for i, (x, y, r) in enumerate(circles):
        if r < 0 or any((x-h)**2+(y-k)**2 > (r+s)**2 for h, k, s in circles[:i]):
            return None
    for x, y, _ in circles:
        if all((x-h)**2+(y-k)**2 <= r*r for h, k, r in circles):
            return (x, y, 0, 0, 0, 1)
    # Candidate ((X + u sqrt(z))/D, (Y + v sqrt(z))/D).
    for i, (x, y, r) in enumerate(circles):
        for h, k, s in circles[:i]:
            dx, dy = h-x, k-y
            d = dx*dx+dy*dy
            if not d:
                continue
            D, t = 2*d, d+r*r-s*s
            z = 4*d*r*r-t*t
            if z < 0:
                continue
            X, Y = D*x+t*dx, D*y+t*dy
            for u, v in ((-dy, dx), (dy, -dx)):
                for cx, cy, cr in circles:
                    f, g = X-cx*D, Y-cy*D
                    if not le_zero(f*f+g*g+z*d-(cr*D)**2, 2*(u*f+v*g), z):
                        break
                else:
                    return X, Y, u, v, z, D
    return None


def reserve(m, ds, tx, ty):
    # Lower bound at exactly the reported translation, rounded down in pm.
    slack = []
    for x, y, r in ds:
        d = (tx*U*m-x*PM)**2+(ty*U*m-y*PM)**2
        distance = 0 if d == 0 else isqrt(d-1)+1
        slack.append((r*PM-distance)//(m*U))
    return min(slack)


def witness(sign, q, m, ds, point):
    # Improve radial reserve at this particular yaw, then recheck rounded pose.
    lo, hi = 2*GUARD*m, min(r for _, _, r in ds)
    while hi-lo > GUARD*m:
        mid = (lo+hi)//2
        candidate = common(ds, mid)
        if candidate is None:
            hi = mid
        else:
            point, lo = candidate, mid
    x, y, u, v, z, d = point
    tx, ty = ((a+b*isqrt(z))*PM//(d*m*U) for a, b in ((x,u),(y,v)))
    slack = reserve(m, ds, tx, ty)
    check(slack >= 1000, 'translation rounding')
    return dict(status='WITNESS', sign=sign, q=str(q), dx_pm=tx, dy_pm=ty, reserve_pm=slack)


def classify(points, sign, lo, hi):
    q = (lo+hi)/2
    m, ds = disks(points, sign, q)
    point = common(ds, 2*GUARD*m)
    if point is not None:
        return witness(sign, q, m, ds, point)
    _, outer = disks(points, sign, q, hi-lo)
    if common(outer) is None:
        return 'EXCLUDED'
    # Any better pose in this interval would give at least 2 nm reserve
    # at its midpoint. Report an upper bound rounded upward in pm.
    motion = max(a[2]-b[2] for a, b in zip(outer,ds))
    # The two opposite corners of any post must fit in one bore.
    # Their separation is independent of rotation and translation.
    diagonal_bound = min(p[4]-isqrt((p[2]-r[2])**2+(p[3]-r[3])**2)//2
                         for p,r in zip(points[::4],points[3::4]))
    if diagonal_bound < 0:
        return "EXCLUDED"
    limit = min(motion+2*GUARD*m, m*diagonal_bound)
    return max(1,(limit*PM+m*U-1)//(m*U))


def solve(points, domain, budget):
    cells = list(domain)
    leaves = []
    for sign, lo, hi in cells:  # breadth first, children appended in pairs
        result = classify(points, sign, lo, hi)
        if isinstance(result, dict):
            return result
        if result != 'EXCLUDED' and result > 3000 and len(cells)+2 <= budget:
            q = (lo+hi)/2
            cells.extend([(sign,lo,q), (sign,q,hi)])
        else:
            leaves.append([sign,str(lo),str(hi),result])
    upper = max((c[-1] for c in leaves if c[-1] != 'EXCLUDED'), default=0)
    return dict(status='UNRESOLVED' if upper else 'EXCLUDED', upper_pm=upper, cells=leaves)


def verify(points, domain, report):
    """Check the serialized pose or interval cover without trusting search order."""
    if report['status'] == 'WITNESS':
        sign, q = report['sign'], F(report['q'])
        check(any(sign == s and l <= q <= h for s,l,h in domain), 'pose outside requested domain')
        m, ds = disks(points, sign, q)
        tx, ty = report['dx_pm'], report['dy_pm']
        check(all(type(n) is int for n in (sign,tx,ty)), 'integer pose')
        check(reserve(m,ds,tx,ty) == report['reserve_pm'] >= 1000, 'bad reserve')
        return
    cover = {s: [] for s,_,_ in domain}
    upper = 0
    for s,l,h,b in report['cells']:
        lo, hi = F(l), F(h)
        check(type(s) is int and s in cover and lo <= hi, 'bad interval')
        check(classify(points,s,lo,hi) == b, 'bad interval certificate')
        if b != 'EXCLUDED':
            upper = max(upper,b)
        cover[s].append((lo,hi))
    for s, start, end in domain:
        check(cover[s], 'empty chart')
        for l, h in sorted(cover[s]):
            check(l == start, 'gap or overlap')
            start = h
        check(start == end, 'missing end')
    check(report['upper_pm'] == upper and
          report['status'] == ('UNRESOLVED' if upper else 'EXCLUDED'), 'bad conclusion')


def run(data, domain, budget, supplied=None):
    groups = read(data)
    digest = sha256(data).hexdigest()
    if supplied is None:
        rows = {k:solve(corners(row), domain, budget) for k,row in groups.items()}
    else:
        check(supplied['input_sha256'] == digest, 'input changed')
        rows = supplied['headers']
        check(rows.keys() == groups.keys(), 'header mismatch')
    for k,row in groups.items():
        verify(corners(row), domain, rows[k])
    return dict(input_sha256=digest, headers=rows)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('tsv', type=Path)
    p.add_argument('--window', nargs=2, metavar=('Q_MIN','Q_MAX'))
    p.add_argument('--budget', type=int, default=256)
    p.add_argument('--verify', type=Path)
    args = p.parse_args()
    try:
        domain = ALL
        if args.window:
            a,b = (F(number(t), U) for t in args.window)
            check(-1 <= a <= b <= 1, 'half-angle tangent range')
            domain = [(1,a,b)]
        check(len(domain) <= args.budget <= 8192, 'invalid cell budget')
        proof = json.loads(args.verify.read_bytes()) if args.verify else None
        if args.verify:
            check(isinstance(proof, dict), 'bad certificate')
        out = run(args.tsv.read_bytes(), domain, args.budget, proof)
        if not args.verify:
            print(json.dumps(out, sort_keys=True, separators=(',',':')))
        else:
            print('All six row certificates verified.')
        if any(v['status'] != 'WITNESS' for v in out['headers'].values()):
            raise SystemExit(1)
    except (OSError, ValueError, ArithmeticError, KeyError, InvalidOperation,
            TypeError, AttributeError, csv.Error) as exc:
        p.error(str(exc))
