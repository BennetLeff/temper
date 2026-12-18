"""Entirely synthetic U640-format fixtures generated from the archived centers."""
import copy
import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent))
import pose
from pose import F,check,fit

centers = fit.sources()
zero = [(1,F(0),F(0))]
small = [(1,F('-.00436'),F('.00436'))]


def fixture(case):
    lines = ['\t'.join(fit.INSERT)]
    for name,p in fit.pins_of(centers):
        ref,idx = name.split('.')
        pins = centers[ref]
        pivot = (pins[0]+pins[-1])/2
        bore,post = p,p
        d,w,h,err = .95,.64,.64,0
        if case == 'hole2' and idx=='2':
            bore += complex(.035,.035)
        if case == 'rotated':
            # cos=(1-q^2)/(1+q^2), sin=2q/(1+q^2), q=1/128
            bore = pivot+(p-pivot)*complex(16383,256)/16385 + complex(.120,-.090)
            w,h,err = .638,.642,.002
        if case == 'bent' and int(idx) in (1,len(pins)):
            post += complex(0, .15 if ref=='J9' else -.15)
            h,d = .94,1
        if case == 'turn':
            bore = 2*pivot-p
        if case == 'tangent':
            w,h,d = .6,.8,1
        if case == 'small':
            d = .9
        row = [bore.real,bore.imag,d,post.real,post.imag,w,h,err]
        lines.append(name+'\t'+'\t'.join(f'{t:.12f}' for t in row))
    return ('\n'.join(lines)+'\n').encode()


def trial(case,status,domain=pose.ALL,budget=256):
    data = fixture(case)
    out = pose.run(data,domain,budget)
    reports = out['headers'].values()
    check(all(r['status']==status for r in reports), str((case,status,out)))
    pose.run(data,domain,budget,json.loads(json.dumps(out)))
    window = 'all' if domain==pose.ALL else 'zero' if domain==zero else 'small'
    value = min(r['reserve_pm'] for r in reports) if status=='WITNESS' else max(r['upper_pm'] for r in reports)
    leaves = sum(len(r.get('cells',[])) for r in reports)
    print(case,window,budget,status,6,value,leaves,sep='\t')
    return out


def reject(fn,*args):
    try:
        fn(*args)
    except (ValueError, KeyError, ArithmeticError):
        return
    raise RuntimeError('bad control passed')


if len(sys.argv) != 1:
    check(len(sys.argv)==3 and sys.argv[1]=='--example' and
          sys.argv[2] in ('rotated','hole2','bent','tangent'), 'unknown example')
    sys.stdout.buffer.write(fixture(sys.argv[2]))
    raise SystemExit(0)


# A common point of a disk family need not be a center. The four disks
# below meet only at the origin. The last three overlap pairwise but
# have no common point, as their acute circumradius is 56.25 > 51.
check(pose.common([(3,4,5),(-3,-4,5),(3,-4,5),(-3,4,5)]) is not None,'tangent')
check(pose.common([(0,0,51),(90,0,51),(45,90,51)]) is None,'triple')
check(pose.common([(0,0,5),(0,0,2),(6,0,5)]) is not None,'concentric')
check(pose.common([(0,0,1),(2,0,1)]) is not None,'point contact')
check(pose.common([(0,0,1),(2,0,1)],1) is None,'shrink')
print('fixture\twindow\tbudget\tresult\trows\tbound_pm\tleaves')
trial('centered','WITNESS')
trial('rotated','EXCLUDED',zero)
narrow=pose.run(fixture('rotated'),small,256)['headers']
for ref,r in narrow.items():
    check(r['status']==('EXCLUDED' if ref in ('J7','J15') else 'WITNESS'),ref)
    print('rotated-'+ref,'small',256,r['status'],1,r.get('reserve_pm',0),len(r.get('cells',[])),sep='\t')
trial('rotated','UNRESOLVED',budget=2)
rot=trial('rotated','WITNESS')
for entry in rot['headers'].values():
    check(entry['q']!='0' and entry['reserve_pm']>1000,'rotated witness')
trial('turn','WITNESS')
bad=trial('hole2','EXCLUDED')
trial('small','EXCLUDED')
trial('bent','EXCLUDED')
trial('tangent','UNRESOLVED',zero)
for name in ('input','reserve','coordinate','header','q'):
    proof=copy.deepcopy(rot)
    row=proof['headers']['J7']
    if name=='input': proof['input_sha256']='?'
    if name=='reserve': row['reserve_pm']+=1
    if name=='coordinate': row['dy_pm']+=1000000000
    if name=='header': del proof['headers']['J3']
    if name=='q': row['q']='2'
    reject(pose.run,fixture('rotated'),pose.ALL,256,proof)
for name in ('gap','claim','conclusion'):
    proof=copy.deepcopy(bad)
    row=proof['headers']['J3']
    if name=='gap': row['cells'].pop()
    if name=='claim': row['cells'][0][-1]=999
    if name=='conclusion': row['status']='UNRESOLVED'
    reject(pose.run,fixture('hole2'),pose.ALL,256,proof)
with tempfile.TemporaryDirectory() as temp:
    data=Path(temp)/'fixture.tsv'
    cert=Path(temp)/'cert.json'
    cmd=[sys.executable,'-IB','pose.py',str(data)]
    for case,status in [('rotated',0),('hole2',1),('tangent',1)]:
        data.write_bytes(fixture(case))
        extra=['--window','0','0'] if case=='tangent' else []
        result=subprocess.run(cmd+extra,capture_output=True)
        check(result.returncode==status,'cli')
        cert.write_bytes(result.stdout)
        result=subprocess.run(cmd+extra+['--verify',str(cert)],capture_output=True)
        check(result.returncode==status and b'verified' in result.stdout,'certificate')
    result=subprocess.run(cmd+['--verify',str(cert)],capture_output=True)
    check(result.returncode==2,'reject narrowed certificate')
    original=fixture('centered').decode().splitlines()
    for text in ('nan','inf','-0.01','0.000000000000000000001',''):
        data.write_text('\n'.join(original[:-1]+[original[-1].rsplit('\t',1)[0]+'\t'+text]))
        check(subprocess.run(cmd,capture_output=True).returncode==2,'bad numeric')
    for lines in (original[:-1],original+[original[1]],original[1:]):
        data.write_text('\n'.join(lines))
        check(subprocess.run(cmd,capture_output=True).returncode==2,'bad input')
