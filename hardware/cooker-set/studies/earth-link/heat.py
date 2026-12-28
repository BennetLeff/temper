"""Hottest copper while a fault current flows through the boards' 0 V planes: electric field from planes.py, then heat spreading in the copper alone (nothing into the laminate or air: errs hot)."""
from planes import *
K=.39; CV=3.45e-3; AL=.00393
def heat(n,src,dst,cases):
    R,*_=n.solve(src,dst); v=n.v
    A=sp.triu(n.A,1).tocoo(); i,j,g=A.row,A.col,-A.data; q=g*(v[i]-v[j])**2
    P=np.bincount(i,q/2,n.n)+np.bincount(j,q/2,n.n)
    vol=np.concatenate([np.full(n.m[k].sum(),t*n.h**2) for k,t in enumerate(n.t)])
    B=n.A*(RHO*K); out=[]
    for amp,T in cases:
        N=24; dt=T/N; lu=sl.splu((sp.diags(vol*CV/dt)+B).tocsc()); th=np.zeros(n.n); tm=None
        for s in range(N):
            th=lu.solve(vol*CV/dt*th+P*amp**2*(1+AL*np.minimum(th,1060)))
            if tm is None and th.max()>1060: tm=(s+1)*dt
        k=int(th.argmax()); a=np.argwhere(n.idx==k)[0]
        out.append(f'{amp} A {T*1e3:.0f} ms: +{th.max():.0f} K' + (f' MELTS at {tm*1e3:.0f} ms' if tm else '')+f' ({n.L[a[0]]} {n.x[a[1]]:.0f},{n.y[a[2]]:.0f})')
    print(f'  {"+".join(src)} to {"+".join(dst)}, {R:.2f} mohm: '+'; '.join(out),flush=True)
H=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../../'
C=[(120,.65),(215,.2),(600,.0167)]          # 22 AWG touched: its own melting time or the breaker's, whichever is first
if __name__=='__main__':
    print('pe track and vias, power s59')
    e=Net(H+'power-s59/board/section.kicad_pcb','pe',{'F.Cu':.07,'B.Cu':.07},h=.1)
    heat(e,['R38.1'],['J6.1'],[(15,2),(30,.5),(120,.025),(120,.65),(600,.0167)])
    heat(e,['J6.1'],['J6.2'],C)
    print('controller 0 V'); c=Net(H+'controller-r8via/board/controller.kicad_pcb','selv_gnd',{'F.Cu':.035,'In1.Cu':.0152,'In2.Cu':.0152,'In3.Cu':.0152,'In4.Cu':.0152,'B.Cu':.035})
    J4=['J4.2','J4.4','J4.15']
    for a in ('J10.2','J14.2','J12.2'):
        heat(c,[a],J4,C); heat(c,[a],['J13.2'],C); heat(c,[a],['J13.2','J15.5'],C)
    heat(c,J4,['J13.2','J15.5'],C)
    p=Net(H+'power-s59/board/section.kicad_pcb','selv_gnd',{'F.Cu':.07,'In1.Cu':.061,'In2.Cu':.061,'B.Cu':.07}); print('power s59 0 V'); heat(p,J4,['R38.2'],C); heat(p,['R133.2'],J4,[(120,.07)])
