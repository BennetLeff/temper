"""Cross-section of one current path at 43 kHz: how much a solid copper bar soldered on a 70 um pour takes, and what is left of the heat. Filaments, all mutual inductances (2-D, long conductors).
B side as built: pour 70 um; planes of 61 um at 0.50 and 1.06 mm over it, net current 0; the return 60 mm to the side. 100 C copper. Bar on 0.1 mm of solder (SAC305, 1.3e-7 ohm m).
Run: ~/.local/share/temper/cadenv/bin/python -B section.py > section.txt    (seconds; needs numpy)"""
import numpy as np
MU=4e-7*np.pi; RHO=1.724e-8*(1+.00393*80); SOL=1.3e-7
def rect(x0,x1,z0,z1,nx,nz,rho,net,edge=True):
    u=np.linspace(0,1,nx+1); 
    if edge: u=.5-.5*np.cos(np.pi*u)*.98/.98
    xs=x0+(x1-x0)*u; zs=np.linspace(z0,z1,nz+1); o=[]
    for a,b in zip(xs,xs[1:]):
        for c,d in zip(zs,zs[1:]): o.append(((a+b)/2,(c+d)/2,b-a,d-c,rho,net))
    return o
def loss(pour=(0,12),bars=(),t=1.0,f=43.2e3,planes=True,solder=True,out=False):
    """bars: [(x0,x1)] mm. Ohm per m for 1 A through pour with bars; share of the bars"""
    F=rect(pour[0],pour[1],-.035,.035,60,1,RHO,0)
    n0=len(F)
    for a,b in bars:
        if solder: F+=rect(a,b,-.135,-.035,40,1,SOL,0)
        F+=rect(a,b,-.135-t,-.135,40,max(4,int(t/.08)),RHO,0)
    n1=len(F)
    if planes:
        for z,net in ((.50,1),(1.06,2)): F+=rect(pour[0]-25,pour[1]+25,z-.03,z+.03,120,1,RHO,net)
    F+=rect(pour[1]+60,pour[1]+75,.965,1.035,12,1,RHO,3)
    a=np.array(F,float); x,z,w,h,r,net=a.T; x,z,w,h=[v*1e-3 for v in (x,z,w,h)]
    d=np.hypot(x[:,None]-x[None],z[:,None]-z[None]); np.fill_diagonal(d,.2235*(w+h))
    Z=1j*2*np.pi*f*(-MU/2/np.pi*np.log(d))+np.diag(r/(w*h))
    k=int(net.max())+1; A=np.zeros((k,len(x))); A[net.astype(int),np.arange(len(x))]=1; cur=np.zeros(k); cur[0]=1; cur[3]=-1
    if not planes: A=A[[0,3]]; cur=cur[[0,3]]; k=2
    M=np.block([[Z,-A.T],[A,np.zeros((k,k))]]); I=np.linalg.solve(M,np.r_[np.zeros(len(x)),cur])[:len(x)]
    p=np.abs(I)**2*r/(w*h); own=p[:n1].sum(); pl=p[(net==1)|(net==2)].sum(); return own+pl, abs(I[n0:n1].sum()), p[:n0].sum(), pl
if __name__=="__main__":
    for pw in (6,10,16):
        dc=RHO/(pw*1e-3*70e-6); b=loss((0,pw)); print(f"pour {pw} mm, no bar: direct {dc*1e3:5.1f} mohm/m; 43 kHz {b[0]*1e3:5.1f} (x{b[0]/dc:.2f}), of that in the planes {b[3]*1e3:.1f}")
        for name,bars,t in (("6 x 1",[(pw/2-3,pw/2+3)],1.),("6 x 1.5",[(pw/2-3,pw/2+3)],1.5),("8 x 1.5",[(pw/2-4,pw/2+4)],1.5),("two 6 x 1",[(pw/2-6.5,pw/2-.5),(pw/2+.5,pw/2+6.5)],1.),("3 x 2",[(pw/2-1.5,pw/2+1.5)],2.)):
            if max(q for r in bars for q in r)>pw+.01: continue
            c=loss((0,pw),bars,t); ohm=RHO/(sum(q-p for p,q in bars)*1e-3*t*1e-3)
            print(f"    bar {name:10s} {c[0]*1e3:5.2f} mohm/m = {c[0]/b[0]:.2f} of the bare pour's heat; the bar takes {c[1]:.2f}; as an even sheet on the bar's own width: {1/(1/ohm)*1e3:.2f} direct")
