"""Copper of one net from a .kicad_pcb: tracks, vias, zones, pads (absolute positions)."""
import re,sys,math
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
def parse(t):
    tok=re.compile(r'"((?:[^"\\]|\\.)*)"|([()])|([^\s()"]+)');st=[[]]
    for m in tok.finditer(t):
        if m.group(2)=='(':st.append([])
        elif m.group(2)==')':
            x=st.pop();st[-1].append(x)
        else: st[-1].append(m.group(1) if m.group(1) is not None else m.group(3))
    return st[0][0]
g=lambda x,k:next((y for y in x if isinstance(y,list) and y and y[0]==k),None)
ga=lambda x,k:[y for y in x if isinstance(y,list) and y and y[0]==k]
def load(f): return parse(open(f).read())
def net(b,name):
    out=dict(seg=[],via=[],zone=[],pad=[]);ids={n[1]:n[2] for n in ga(b,'net') if len(n)>2}
    ok=lambda x:(lambda n:n and (n[-1]==name or ids.get(n[1])==name))(g(x,'net'))
    F=lambda l:[float(v) for v in l[1:3]]
    for s in ga(b,'segment')+ga(b,'arc'):
        if ok(s): out['seg'].append((F(g(s,'start')),F(g(s,'end')),float(g(s,'width')[1]),g(s,'layer')[1]))
    for s in ga(b,'via'):
        if ok(s): out['via'].append((F(g(s,'at')),float(g(s,'size')[1]),float(g(s,'drill')[1])))
    for z in ga(b,'zone'):
        n=g(z,'net_name') or g(z,'net')
        if n and (n[-1]==name or ids.get(n[1])==name):
            for p in ga(z,'filled_polygon'):
                pts=[F(q) for q in ga(g(p,'pts'),'xy')]
                a=abs(sum(p1[0]*p2[1]-p2[0]*p1[1] for p1,p2 in zip(pts,pts[1:]+pts[:1])))/2
                out['zone'].append((g(p,'layer')[1],a,pts))
    for f in ga(b,'footprint'):
        at=[float(v) for v in g(f,'at')[1:]]; th=math.radians(at[2] if len(at)>2 else 0)
        ref=[p[2] for p in ga(f,'property') if p[1]=='Reference'][0]
        for p in ga(f,'pad'):
            if ok(p):
                q=[float(v) for v in g(p,'at')[1:3]]
                out['pad'].append((ref+'.'+p[1],(round(at[0]+q[0]*math.cos(th)+q[1]*math.sin(th),2),round(at[1]-q[0]*math.sin(th)+q[1]*math.cos(th),2)),g(p,'size')[1:],p[2],p[3],g(p,'layers')[1:],g(p,'thermal_bridge_width'),g(p,'zone_connect')))
    return out
if __name__=='__main__':
    b=load(sys.argv[1])
    print([l for l in ga(b,'layers')][0][:8] if ga(b,'layers') else '')
    su=g(b,'setup'); st=g(su,'stackup')
    if st: print([(l[1],(g(l,'thickness') or ['',''])[1]) for l in ga(st,'layer') if 'Cu' in l[1] or 'diel' in l[1]])
    for n in sys.argv[2:]:
        o=net(b,n); print('==',n)
        for s in o['seg'][:60]: print(' seg',s)
        print(' vias',len(o['via']),o['via'][:12])
        for l,a,p in o['zone']: print(' zone',l,round(a),'mm2 bbox',[round(f(q[i] for q in p),1) for i in (0,1) for f in (min,max)])
        if len(o['pad'])<25: print(' pads',*o['pad'],sep='\n   ')
