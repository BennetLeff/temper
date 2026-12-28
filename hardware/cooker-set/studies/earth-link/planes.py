"""Resistance and weakest neck of a net's copper between pads, from the board's filled zones, tracks, vias and pads. Square grid, all layers, vias as links.
Neck: highest current density for 1 A in total, away from the pad centres; melting I2t = 88000 A2s/mm4 / density^2 (copper from 25 C to melting, no heat lost)."""
import sys,math,numpy as np
sys.path.insert(0,'.')
from copper import *
import scipy.sparse as sp, scipy.sparse.linalg as sl
from shapely.geometry import Polygon,LineString,Point
import shapely
RHO=1.72e-5   # ohm mm
class Net:
    def __init__(s,f,name,layers,h=.2,box=None,extra=()):
        o=net(load(f),name); s.o=o; s.h=h
        geo={l:[] for l in layers}
        for l,a,p in o['zone']: geo[l].append(Polygon(p).buffer(0))
        for a,b,w,l in o['seg']: geo[l].append(LineString([a,b]).buffer(w/2) if a!=b else Point(a).buffer(w/2))
        for q,d,_ in o['via']:
            for l in layers: geo[l].append(Point(q).buffer(d/2)) if any(g_.distance(Point(q))<.01 for g_ in geo[l]) else None
        for r,q,z,t,sh,ls,*_ in o['pad']:
            for l in layers:
                if l in ls or '*.Cu' in ls: geo[l].append(Point(q).buffer(max(float(z[0]),float(z[1]))/2 if t=='thru_hole' else min(float(z[0]),float(z[1]))/2))
        g_={l:shapely.unary_union(v) for l,v in geo.items() if v}
        b=np.array([x.bounds for x in g_.values()]); x0,y0=b[:,:2].min(0); x1,y1=b[:,2:].max(0)
        s.x=np.arange(x0,x1+h,h); s.y=np.arange(y0,y1+h,h); X,Y=np.meshgrid(s.x,s.y,indexing='ij')
        s.L=list(g_); s.t=[layers[l] for l in s.L]
        m=np.array([shapely.contains_xy(g_[l],X,Y) for l in s.L]); s.m=m
        idx=-np.ones(m.shape,int); idx[m]=np.arange(m.sum()); s.idx=idx; s.n=m.sum()
        I=[];J=[];G=[]
        for k,t in enumerate(s.t):
            for a,b_ in ((idx[k,:-1,:],idx[k,1:,:]),(idx[k,:,:-1],idx[k,:,1:])):
                q=(a>=0)&(b_>=0); I+=[a[q]];J+=[b_[q]];G+=[np.full(q.sum(),t/RHO)]
        s.links=[]
        def link(q,rad,area,what):
            i,j=s.at(q); ks=[k for k in range(len(s.L)) if idx[k,i,j]>=0]
            for a,b_ in zip(ks,ks[1:]):
                I.append(np.array([idx[a,i,j]]));J.append(np.array([idx[b_,i,j]]));G.append(np.array([area/RHO/0.4])); s.links.append((what,q,area,idx[a,i,j],idx[b_,i,j],area/RHO/.4))
        for q,d,dr in o['via']: link(q,d/2,math.pi*dr*.02,'via')
        for r,q,z,t,*_ in o['pad']:
            if t=='thru_hole': link(q,1,3.,r)
        s.lay=layers
        I=np.concatenate(I);J=np.concatenate(J);G=np.concatenate(G)
        A=sp.coo_matrix((np.r_[-G,-G],(np.r_[I,J],np.r_[J,I])),(s.n,s.n)).tocsr(); s.A=A+sp.diags(-np.asarray(A.sum(1)).ravel())
        s.ncomp,s.comp=sp.csgraph.connected_components(s.A,False)
    def at(s,q): return int(round((q[0]-s.x[0])/s.h)),int(round((q[1]-s.y[0])/s.h))
    def nodes(s,q,r=.55):
        i,j=s.at(q); w=int(r/s.h)+1; out=[]
        for k in range(len(s.L)):
            for a in range(i-w,i+w+1):
                for b in range(j-w,j+w+1):
                    if 0<=a<len(s.x) and 0<=b<len(s.y) and s.idx[k,a,b]>=0 and math.hypot(s.x[a]-q[0],s.y[b]-q[1])<=r: out.append(s.idx[k,a,b])
        return np.array(out)
    def solve(s,src,dst):
        """1 A in at pads src (tied), out at pads dst (tied)"""
        P=dict((p[0],p[1]) for p in s.o['pad']); S=np.concatenate([s.nodes(P[x]) for x in src]); D=np.concatenate([s.nodes(P[x]) for x in dst])
        c=s.comp[S[0]]; assert (s.comp[D]==c).any(),'not joined'
        S=S[s.comp[S]==c]; D=D[s.comp[D]==c]; fixed=np.zeros(s.n,bool); fixed[S]=fixed[D]=True
        free=(~fixed)&(s.comp==c); v=np.zeros(s.n); v[S]=1
        F=np.flatnonzero(free); b=-s.A[F][:,S]@np.ones(len(S)); v[F]=sl.splu(s.A[F][:,F].tocsc()).solve(b)
        Itot=(s.A[S]@v).sum(); v/=Itot; R=1/Itot
        # density per cell
        best=(0,None)
        far=lambda i,j:True
        for k,t in enumerate(s.t):
            V=np.where(s.idx[k]>=0,v[s.idx[k]],np.nan)
            jx=np.abs(np.diff(V,axis=0))/s.h/RHO; jy=np.abs(np.diff(V,axis=1))/s.h/RHO
            q=np.nan_to_num(np.hypot(np.maximum(np.pad(jx,((0,1),(0,0))),0),np.pad(jy,((0,0),(0,1)))))
            i,j=np.unravel_index(q.argmax(),q.shape)
            if q[i,j]>best[0]: best=(q[i,j],(s.L[k],round(float(s.x[i]),1),round(float(s.y[j]),1)))
        via=max(((abs(v[a]-v[b_])*g_/ar,w,q) for w,q,ar,a,b_,g_ in s.links if ar<1),default=(0,'',()))
        s.v=v
        return R*1e3,best,88000/best[0]**2,via,88000/via[0]**2 if via[0] else float('inf')
if __name__=='__main__':
    H=__import__('os').path.dirname(__import__('os').path.abspath(__file__))+'/../../'
    def show(n,a,b):
        R,bst,i2,via,iv=n.solve(a,b); print(f'  {"+".join(a)} to {"+".join(b)}: {R:.2f} mohm; densest {bst[0]:.1f} A/mm2 per A at {bst[1]}: melts at {i2:.0f} A2s; worst via {via[2]}: {iv:.0f} A2s',flush=True)
    print('controller R8-VIA, 0 V')
    c=Net(H+'controller-r8via/board/controller.kicad_pcb','selv_gnd',{'F.Cu':.035,'In1.Cu':.0152,'In2.Cu':.0152,'In3.Cu':.0152,'In4.Cu':.0152,'B.Cu':.035})
    print('  layers with this net',c.L,'cells',c.n)
    J4=['J4.2','J4.4','J4.15']
    for a,b in (['J14.2'],['J13.2']),(['J12.2'],['J13.2']),(['J1.2'],['J13.2']),(['J2.2'],['J13.2']),(['J10.2'],['J13.2']),(['J7.3','J7.5','J7.8','J7.11'],['J13.2']),(J4,['J13.2']),(['J14.2'],J4),(['J12.2'],J4),(['J1.2'],J4),(['J14.2'],['J15.5']),(['J4.2'],['J13.2']): show(c,a,b)
    print('power s59, 0 V and pe')
    p=Net(H+'power-s59/board/section.kicad_pcb','selv_gnd',{'F.Cu':.07,'In1.Cu':.061,'In2.Cu':.061,'B.Cu':.07})
    print('  layers',p.L,'cells',p.n)
    show(p,J4,['R38.2']); show(p,['J4.2'],['J4.15'])
    e=Net(H+'power-s59/board/section.kicad_pcb','pe',{'F.Cu':.07,'B.Cu':.07},h=.1)
    show(e,['R38.1'],['J6.1']); show(e,['J6.1'],['J6.2'])
