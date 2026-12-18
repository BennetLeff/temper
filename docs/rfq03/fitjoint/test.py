"""Synthetic insertion and independent post-seating envelope controls."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from joint import FIELDS, WINDOW, F, fit, pose, analyze, mm, check


def example(dy, yaw=F(0)):
    bores = ['\t'.join(fit.INSERT)]
    rear = ['\t'.join(FIELDS)]
    for pin,p in fit.pins_of(fit.sources()):
        x,y = p.real,p.imag
        bx,by = x,y
        if pin.startswith('J3.'):
            angle = float(yaw)
            bx = 210+(x-210)*(1-angle*angle)/(1+angle*angle)
            by += dy+(x-210)*2*angle/(1+angle*angle)
            rear.append(f'{pin}\t-.32\t.32\t-.32\t.32\t.100')
        bores.append(f'{pin}\t{bx:.12f}\t{by:.12f}\t.95\t{x}\t{y}\t.64\t.64\t.005')
    data = ('\n'.join(bores)+'\n').encode()
    report = pose.run(data,WINDOW,256)
    return data,report,('\n'.join(rear)+'\n').encode()


def probe(name,case,expected,qxy=None):
    status,cert,gaps,upper = analyze(*case,qxy)
    check(len(gaps)==len(upper)==32 and status==expected,str((name,status)))
    a,b = min(gaps,key=gaps.get),min(upper,key=upper.get)
    print(name,cert['q'],cert['dx_pm'],cert['dy_pm'],cert['reserve_pm'],
          '/'.join(a),mm(gaps[a]),'/'.join(b),mm(upper[b],True),status,sep='\t')


def reject(*args):
    try:
        analyze(*args)
    except (ArithmeticError, ValueError):
        return
    raise ValueError('bad control admitted')


base = example(0)
move = example(.020)
fail = example(.050)
identity = ('0','0','0')
print('fixture\tq\tdx_pm\tdy_pm\treserve_pm\tlimiting_pair\tlower_mm\tbound_pair\tupper_mm\tstatus')
probe('nominal',base,'WITNESS')
probe('move20',move,'HOLD')
probe('move20_identity',move,'WITNESS',identity)
probe('move50',fail,'EXCLUDED')
probe('yaw_small',example(.0,F(1,1024)),'WITNESS',('.0009765625','0','0'))
probe('yaw_large',example(.0,F(1,512)),'HOLD',('.001953125','0','0'))
small=example(.0,F(1,1024))
fillet=small[2].replace(b'J3.4\t-.32\t.32\t-.32\t.32',b'J3.4\t-.32\t.32\t-.32\t.33')
probe('yaw_small_fillet',(*small[:2],fillet),'HOLD',('.0009765625','0','0'))
reject(*fail,identity)
reject(*base,('.1','0','0'))
reject(*base,('0','0','.00000000001'))
for key in ['dy_pm','reserve_pm']:
    changed = copy.deepcopy(base[1])
    changed['headers']['J3'][key]+=100000000
    reject(base[0],changed,base[2])
reject(fail[0],base[1],base[2])
for bad in [base[2].replace(b'-.32',b'.1'),base[2].replace(b'.100',b'nan'),
            base[2].replace(b'left_dx',b'left'),base[2].replace(b'J3.2',b'J3.3')]:
    reject(base[0],base[1],bad)
# The two isolated witnesses exist, but no common pose passes when dy=.050.
check(fail[1]['headers']['J3']['status']=='WITNESS','insertion control')
for pin,p in fit.pins_of(fit.sources()):
    if pin.startswith('J3.'):
        check(min(fit.gaps((p.real-.32,p.real+.32,p.imag-.32,p.imag+.32,.1)).values())>1,
              'isolated installed comparison')
blank=subprocess.check_output([sys.executable,'-IB','joint.py','--template'])
reject(base[0],base[1],blank)
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    files=[root/name for name in ('boring.tsv','pose.json','rear.tsv')]
    for case,extra,code in [(base,[],0),(fail,[],1),(move,[],1),(move,['--candidate',*identity],0),
                            (fail,['--candidate',*identity],2)]:
        files[0].write_bytes(case[0])
        files[1].write_text(json.dumps(case[1]))
        files[2].write_bytes(case[2])
        test=subprocess.run([sys.executable,'-IB','joint.py',*files,*extra],capture_output=True)
        check(test.returncode==code,str(test.stderr))
