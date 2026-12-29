"""C14 and C15: where the coil and rim beads trip, and down to what temperature a good bead is accepted. Every tolerance at both ends.
Bead: Semitec 104GT-2, table from the maker's sheet, R25 +-3 %, B +-2 %. Supply 3.146 to 3.46 V, resistors +-0.2625 % (0.1 % and 25 ppm/K over 65 K),
comparator 5 mV, 1 uA of stray current at each node. Run: python3 beads.py > beads.txt"""
import math, itertools
T=[0,10,20,25,30,85,100,110,120,130,140,150,160,170,180,190,200,210,240,250,260,270,280,290]
R=[353700,208600,126800,100000,79360,9093.7,5556,4082,3043,2298,1758,1360,1064,841.4,671.4,540.8,439.3,359.7,206.5,174.0,147.5,125.8,107.9,93.05]
K=273.15
def seg(x,xs,up):
    i=0
    while i+2<len(xs) and (x>xs[i+1] if up else x<xs[i+1]): i+=1
    return i
def r_nom(t):
    i=seg(t,T,True); x0,x1=1/(T[i]+K),1/(T[i+1]+K); l0,l1=math.log(R[i]),math.log(R[i+1])
    return math.exp(l0+(l1-l0)*(1/(t+K)-x0)/(x1-x0))
def r_at(t,r25,b): return r_nom(t)*(1+r25)*math.exp(4267*b*(1/(t+K)-1/298.15))
def t_of(r,r25,b):
    lo,hi=-60.,350.
    for _ in range(60):
        m=(lo+hi)/2
        if r_at(m,r25,b)>r: lo=m
        else: hi=m
    return (lo+hi)/2
def trip(Rp,R1,R2,R3,V,vos,il,sw,rt,s,high=False,vs=(0,0)):
    # ref node; rt=(p,1,2,3) resistor errors
    a=[Rp*(1+rt[0]),R1*(1+rt[1]),R2*(1+rt[2]),R3*(1+rt[3])]
    out=V-sw if high else sw
    g=1/a[1]+1/a[2]+1/a[3]; ref=(V/a[1]+out/a[3]+il[0])/g
    v=ref+vos          # node voltage at trip
    i=(V-v)/a[0]+il[1] # into sensor
    return t_of(v/i,*s)
def band(Rp,R1,R2,R3,vos=5e-3,il=1e-6,sw=.02,tol=.002625,high=False,r25=.03,b=.02):
    out=[]
    for V in (3.146,3.46):
     for s in ((r25,b),(-r25,-b)):
      for vo in (-vos,vos):
       for l in itertools.product((-il,il),repeat=2):
        for w in (0,sw):
         for rt in itertools.product((-tol,tol),repeat=4):
          out.append(trip(Rp,R1,R2,R3,V,vo,l,w,rt,s,high))
    return min(out),max(out)

NOM = dict(V=3.304, vos=0, il=(0, 0), sw=0, rt=(0,) * 4, s=(0, 0))
nominal = lambda *a, high=False: trip(*a, **NOM, high=high)


def coldest(Rp, lim, r25=.03, b=.02, adc=10 / 4096):
    """Coldest good bead that still reads under the ratio lim of full scale; adc: U15's offset, gain and linearity together, 10 counts."""
    x = lim - adc
    return t_of(Rp * x / (1 - x), r25, b)


def fixed(Rp, V, r25, b, err=50., g=.855722, lim=3146 * .854421 - 50):
    """The same for today's fixed limit in millivolts at the processor's own converter (thermal_mgmt.c)."""
    x = (lim - err) / (V * 1000 * g)
    return t_of(Rp * x / (1 - x), r25, b)


def rim(Rp, Rt, Rb, series=10e3, vos=5e-3, il=1e-6, tol=.002625, fault=None):
    """RIM_HOT: divider Rt/Rb against the bead under Rp. fault: volts at U15's pin 7 behind R173 (10 k), a broken converter."""
    o = []
    for V, s, vo, l, a in itertools.product((3.146, 3.46), ((.03, .02), (-.03, -.02)), (-vos, vos), (-il, il), (-tol, tol)):
        ref = V * Rb * (1 - a) / (Rb * (1 - a) + Rt * (1 + a)); v = ref + vo - l * series; i = (V - v) / (Rp * (1 + a)) + (0 if fault is None else (fault - v) / 9.9e3)
        if v > 0 and i > 0: o.append(t_of(v / i, *s))
    return min(o), max(o)


if __name__ == "__main__":
    say = lambda q: "%.1f to %.1f" % q
    print("Coil, R33 16.5 k / R34 22.1 k, as on R1 and R2: trips at %.1f C, %s; lets go at %.1f C, %s" % (nominal(16500, 22100, 1000, 30000), say(band(16500, 22100, 1000, 30000)),
          nominal(16500, 22100, 1000, 30000, high=True), say(band(16500, 22100, 1000, 30000, high=True))))
    print("A larger R33 would let the processor's fixed limit accept a colder bead, but widens the trip:")
    for q in ((30000, 40200), (30000, 42200), (56000, 75000)): print("  %5d / %5d: %.1f C, %s" % (*q, nominal(*q, 1000, 30000), say(band(*q, 1000, 30000))))
    print("So the resistors stay. Coldest good coil bead accepted:")
    print("  today, fixed limit in mV: %.1f C nominal, %.1f C worst" % (fixed(16500, 3.304, 0, 0, 0, .855072), fixed(16500, 3.46, .03, .02)))
    print("  by ratio on U15, open above 0.967 of full scale: %.1f C worst; the heatsink bead (30 k): %.1f C worst" % (coldest(16500, .967), coldest(30000, .967)))
    print("  an open wire reads full scale less 1 uA x 16.5 k = %.4f at worst; less 10 counts %.4f: above 0.967" % (1 - 1e-6 * 16500 / 3.146, 1 - 1e-6 * 16500 / 3.146 - 10 / 4096))
    print("Rim, R96 1 k, RIM_HOT 86.6 k / 10 k: %s C" % say(rim(1000, 86600, 10000)))
    print("  with a larger R96 and the same nominal: 10 k %s C; 22 k %s C: the worst case rises, so R96 stays" % (say(rim(10000, 866000, 10000)), say(rim(22000, 1.9e6, 10000))))
    print("  U15's pin broken to 3.46 V behind R173: %s C; to 0 V: %s C" % (say(rim(1000, 86600, 10000, fault=3.46)), say(rim(1000, 86600, 10000, fault=0.))))
    for t in (-10, 0, 10, 25): r = r_at(t, .03, .02); print("  a good rim bead at %3d C reads at least %.0f counts under full scale" % (t, 4096 * 1000 / (r + 1000)))
    print("  an open rim wire reads within %.0f counts of full scale (0.1 uA x (1 k + 10 k), 1 uA of U15's own input x 11 k, 10 counts)" % (4096 * (1.1e-6 * 11e3) / 3.146 + 10))
