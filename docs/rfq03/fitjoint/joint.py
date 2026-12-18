"""Evaluate one J3 pose for both bore insertion and installed rear clearance."""
import argparse
import csv
import hashlib
import io
import json
from math import isqrt
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'fitpose'))
import pose
from pose import U, PM, F, fit, check, number

FIELDS = 'post left_dx right_dx top_dy bottom_dy error'.split()
PINS = [f'J3.{i}' for i in range(1, 5)]
# U640 component rotation screen. Round pi/360 upward.
WX = 800001*10**15 + 400001*8726647*10**6
WY = 400001*10**15 + 800001*8726647*10**6
LIMIT = U
# Limit the candidate to the small U658 diagnostic window.
WINDOW = [(1, F('-.00436'), F('.00436'))]


def profiles(data):
    lines = csv.reader(io.StringIO(data.decode()), delimiter='\t')
    check(next(lines, []) == FIELDS, 'use the post-relative profile template')
    result = {}
    for row in lines:
        check(len(row) == 6 and row[0] not in result, 'duplicate or malformed row')
        a,b,c,d,e = map(number,row[1:])
        check(a < 0 < b and c < 0 < d and e >= 0, 'profile must bound its initial post center')
        result[row[0]] = (a,b,c,d,e)
    check(set(result) == set(PINS), 'exactly four J3 profiles required')
    return result


def anchors():
    parts = {}
    for line in (fit.SRC/'shifted/anchors').read_text().splitlines():
        ref,x,y,angle = line.split()
        if ref != 'J3':
            check(F(angle) in (0,180), 'SMD orientation')
            parts[ref] = (int(x)*10**15,int(y)*10**15)
    check(len(parts)==8, 'anchor count')
    return parts


def projection(row, envelope, pivot, cert):
    # Exactly the U656 chart and pivot. Rotate the envelope and its offset
    # as one rigid object. Round the resulting bounding box outwards.
    _,_,_,x,y,_,_,_ = row
    left,right,top,bottom,err = envelope
    px,py = pivot
    tx,ty = (cert[k]*(U//PM) for k in ('dx_pm','dy_pm'))
    u,v = F(cert['q']).as_integer_ratio()
    a,b,m = v*v-u*u, 2*u*v, u*u+v*v
    pts = [(a*dx-b*dy, b*dx+a*dy)
           for dx in (x+left-px,x+right-px) for dy in (y+top-py,y+bottom-py)]
    xx,yy = zip(*pts)
    return (px+tx+min(xx)//m, px+tx-((-max(xx))//m),
            py+ty+min(yy)//m, py+ty-((-max(yy))//m), err)


def lower(box, smd):
    l,r,t,b,err = box
    x,y = smd
    dx = max(0,x-WX-r,l-x-WX)
    dy = max(0,y-WY-b,t-y-WY)
    return isqrt(dx*dx+dy*dy)-U//10-err-pose.GUARD


def upper(row, envelope, smd):
    # Every admissible insertion pose limits the displacement of the post
    # center from its bore. A disk inside the installed rectangle supplies
    # four board-axis extremal points, independent of the pose's yaw.
    x,y,diameter,_,_,width,height,error = row
    l,r,t,b,err = envelope
    half = min(width,height)//2
    radius = diameter//2-error
    check(radius**2 >= 2*half**2 and radius>0, 'contradictory insertion')
    offset = isqrt(radius**2-half**2-1)+1-half
    reach = min(-l,r,-t,b)
    sx,sy = smd
    worst = []
    for dx,dy in ((0,reach),(0,-reach),(reach,0),(-reach,0)):
        # Use only the unexpanded component rectangle. This can only
        # overestimate the U640 projection gap. Ignore its numerical guard.
        ax = max(0,abs(x+dx-sx)+offset-8*U//10)
        ay = max(0,abs(y+dy-sy)+offset-4*U//10)
        worst.append(isqrt(ax*ax+ay*ay)+1-U//10-err)
    return min(worst)


def analyze(data, report, rear, candidate=None):
    row = pose.read(data)['J3']
    check(report['input_sha256']==hashlib.sha256(data).hexdigest(), 'changed insertion data')
    cert = report['headers']['J3']
    check(cert['status']=='WITNESS','J3 insertion witness required')
    points = pose.corners(row)
    pose.verify(points,WINDOW,cert)
    if candidate is not None:
        q,tx,ty = (F(number(z),U) for z in candidate)
        check((tx*PM).denominator==(ty*PM).denominator==1,'pm translation resolution')
        tx,ty = int(tx*PM),int(ty*PM)
        m,disks = pose.disks(points,1,q)
        cert = dict(sign=1, q=str(q), dx_pm=tx, dy_pm=ty, status='WITNESS',
                    reserve_pm=pose.reserve(m,disks,tx,ty))
        pose.verify(points,WINDOW,cert)
    local = profiles(rear)
    parts = anchors()
    pivot = tuple((row[0][k]+row[-1][k])//2 for k in (3,4))
    gaps,bounds = {},{}
    for pin, rec in zip(PINS,row):
        box = projection(rec,local[pin],pivot,cert)
        prior = fit.gaps(tuple(n/U for n in box))
        for ref, part in parts.items():
            key = (pin,ref)
            gaps[key] = lower(box,part)
            bounds[key] = upper(rec,local[pin],part)
            check(gaps[key]<=bounds[key], 'inconsistent bounds')
            check(-1e-12 <= prior[ref]-gaps[key]/U < 2e-9, 'U640 discrepancy')
    status = 'WITNESS' if min(gaps.values())>=LIMIT else (
        'EXCLUDED' if min(bounds.values())<LIMIT else 'HOLD')
    return status,cert,gaps,bounds


def mm(n,up=False):
    # Conservative displayed precision, also for negative numbers.
    picometres = -((-n*PM)//U) if up else n*PM//U
    return ('-' if picometres<0 else '')+f'{abs(picometres)//PM}.{abs(picometres)%PM:09d}'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--template',action='store_true')
    parser.add_argument('bores',type=Path,nargs='?')
    parser.add_argument('proof',type=Path,nargs='?')
    parser.add_argument('profile',type=Path,nargs='?')
    parser.add_argument('--candidate',nargs=3,metavar=('Q','DX_MM','DY_MM'))
    args = parser.parse_args()
    if args.template:
        if any([args.bores,args.proof,args.profile,args.candidate]):
            parser.error('use --template on its own')
        print(*FIELDS,sep='\t')
        for pin in PINS:
            print(pin + '\t'*(len(FIELDS)-1))
        return 0
    if not all([args.bores,args.proof,args.profile]):
        parser.error('provide the bore table, pose report and relative profiles')
    try:
        status,cert,gaps,bounds = analyze(args.bores.read_bytes(),
            json.loads(args.proof.read_bytes()),args.profile.read_bytes(),args.candidate)
    except (ValueError,ArithmeticError,KeyError,TypeError,AttributeError,OSError,csv.Error) as exc:
        parser.error(str(exc))
    print('post\tpart\tpose_lower_mm\tall_pose_upper_mm')
    for key in gaps:
        print(*key,mm(gaps[key]),mm(bounds[key],True),sep='\t')
    print(status,json.dumps(cert,sort_keys=True))
    return int(status!='WITNESS')


if __name__=='__main__':
    sys.exit(main())
