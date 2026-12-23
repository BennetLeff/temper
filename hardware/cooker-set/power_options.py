#!/usr/bin/env python3
"""How much power each coil inductance, capacitor bank and tank current gives, across the project's five pan classes.

Uses the round 6 tank model unchanged. Assumed pans and coil, nothing measured, no start-up transient, no capacitor or
coil temperature. L is the installed inductance with no pan, in uH; coil resistance is scaled with L (same winding space).
Wall watts = tank watts / 0.93 + 20. Needs numpy; takes about two minutes. Run: python3 power_options.py > power_options.txt
"""
import sys,json,numpy as np
from pathlib import Path
R6=Path(__file__).resolve().parents[2]/'zapote/power-stage-120v/validation-results/05-resonant-tank-envelope/round6-full-power'
sys.dont_write_bytecode=True; sys.path.insert(0,str(R6/'scripts'))
import common6 as M, fha6 as F
cal=json.loads((R6/'outputs/calibration6.json').read_text()); KP,KI=cal['kp_median'],cal['ki_median']; k=cal['kpk_fit']
V=120.; ETA=.93; AUXW=20.; N=1500
def solve(L,C,I,phm,ptgt,pans=(180,220)):
    out=[]
    for ci,(n,p) in enumerate(M.B4.PANS.items()):
        for pj,pd in enumerate(pans):
            fk,fr=M.coupling(M.GEOM,pd); rng=np.random.default_rng(7+10*ci+pj)
            d=F.draws(p,N,rng,L,fk,fr,C*1e-6,rac_scale=L/66.5)
            fg=np.linspace(35e3,60e3,251)[:,None]; P,i=F.pi_at(d,V,fg,KP,KI); Lq,R=F.lr(d,fg)
            ph=np.degrees(np.arctan2(2*np.pi*fg*Lq-1/(2*np.pi*fg*d['C']),R))
            ok=(P<=ptgt)&(i<=I)&(ph>=phm)
            j=np.where(ok.any(0),ok.argmax(0),250); c=np.arange(N); f=fg[j,0]
            rp=d['L0']*d['r40']*(f/40e3)**d['alpha']; Pp=np.where(ok.any(0),P[j,c],0); Rr=R[j,c]
            out.append(np.c_[Pp/ETA+AUXW,Pp*rp/Rr,i[j,c],f,i[j,c]*2*np.pi*f*Lq[j,c],Pp*(1-rp/Rr),np.full(N,ci),1/(2*np.pi*f*d['C'])*i[j,c]])
    return np.concatenate(out)
if __name__=='__main__':
    T13=(13.5-.17)/1.1*.93*120; T15=(15-.17)/1.025*.93*120
    print('inlet caps: tank W',round(T13),round(T15),' wall W',round(T13/.93+20),round(T15/.93+20))
    for phm,T,nm in ((45,T13,'today: phase 45, 13.5 A inlet est.'),(30,T13,'phase 30, 13.5 A'),(30,T15,'phase 30, 15 A measured inlet')):
        print('==',nm,'\n   I    L   C  | wall p10 med p90 | pan med | >=1200 | >=1500 | I med | coil V rms max | coil loss med')
        for I in (17.5,20,22,24):
            best=[]
            for L in (66.5,76,90,100,110,120,133,150):
                for C in (.5,.4,.33,.3,.25,.2,.167):
                    a=solve(L,C,I,phm,T); w=a[:,0]; best.append((np.mean(w>=1200),L,C,a))
            best.sort(key=lambda x:-x[0]); sel=[b for b in best if b[1:3]==(66.5,.5)]+best[:3]+[b for b in best if b[1:3] in((100,.33),(133,.25))]
            for y,L,C,a in sel:
                w=a[:,0]; q=np.percentile(w,[10,50,90])
                print(f'{I:5.1f} {L:4.0f} {C:.3f} | {q[0]:5.0f} {q[1]:5.0f} {q[2]:5.0f} | {np.median(a[:,1]):5.0f} | {y:.2f} | {np.mean(w>=1500):.2f} | {np.median(a[:,2]):4.1f} | {a[:,4].max():.0f} | {np.median(a[:,5]):.0f}')
