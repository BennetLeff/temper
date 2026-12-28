"""Each link of the earth path against what the breaker, F1 and a GFCI let through; and the loop a second path makes."""
import math
K=88000; KP=13225                                  # A2s/mm4: copper 25 C to melting; PVC wire 70 to 160 C
AW=lambda n:math.pi/4*(.127*92**((36-n)/39))**2
# (A, longest time s) read off the makers' curves by eye, right edge of the band: Square D QO 730-2, 730-3; Littelfuse CCMR020 average melting +20 % current
QO15=[(45,11),(75,3.2),(120,1.4),(150,1.0),(200,.5),(225,.3),(300,.018),(600,.0167)]
QO20=[(60,10),(100,3.3),(120,2.4),(160,1.1),(200,.5),(220,.3),(300,.0167),(600,.0167)]
F1=[(60,15),(84,3),(96,1.5),(120,.3),(150,.05),(180,.01),(600,.0026)]
GF=[(120,.025),(300,.0167),(600,.0167)]
for n,c in (('QO15 breaker',QO15),('QO20 breaker',QO20),('F1 CCMR020',F1),('GFCI first, or breaker',GF)): print(f'{n:24s}',' '.join(f'{a} A: {a*a*t:.0f}' for a,t in c),f'| worst {max(a*a*t for a,t in c):.0f} A2s')
print('source 120 V, line 0.2 to 1 ohm: 600 to 120 A for a solid touch; poor touch 10 ohm 12 A, 100 ohm 1.2 A')
print('link, copper mm2, melts at A2s, wire insulation gone at A2s')
L=[('28 AWG PTFE sensor wire',AW(28)),('24 AWG signal wire (HEATSINK, WALL, COIL)',AW(24)),('22 AWG fan return',AW(22)),('panel cable, four 0 V wires, 24 AWG assumed',4*AW(24)),('J4 cable, three 0 V wires, 24 AWG',3*AW(24)),
   ('R38: film 0.8 x 0.01 mm, GUESS',.008),('pe track 0.4 x 0.07 mm, 75 mm of it',.028),('pe via, 0.3 hole, 20 um wall',math.pi*.3*.02),('pe track 1.0 x 0.07',.07),('J6.1 to J6.2, 2.0 x 0.07',.14),('J6 wire 14 AWG',AW(14)),('J6 wire if 18 AWG',AW(18)),('new wire 14 AWG',AW(14)),('J13 lead 18 AWG',AW(18)),('cord earth 14 AWG',AW(14))]
for n,a in L: print(f'  {n:46s} {a:7.4f} {a*a*K:9.0f} {a*a*KP:8.0f}')
print('Loop: J13, J4 cable, power board, R38, J6 wire, stud, new wire tied to the J6 wire')
P=[(53,280),(171,234),(44,181),(109,179)]
A=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(P,P[1:]+P[:1])))/2; A=max(A,7000)
for B,n in ((.16e-3,'no pan, all of the field square to the loop'),(.05e-3,'with a pan')):
    for f in (40e3,60e3):
        w=2*math.pi*f; E=w*B*A*1e-6; R=.065+.03+.004+.010+.005; X=w*(.45e-6); I=E/math.hypot(R,X); Vj=I*math.hypot(.010,w*.10e-6)
        print(f'  {n}, {f/1e3:.0f} kHz: {A:.0f} mm2, EMF {E*1e3:.0f} mV, {I:.2f} A peak; J4 0 V wires {Vj*1e3:.0f} mV; in the controller plane at 1 mohm {I:.1f} mV')
f=40e3; print(f'  wall input filter R94 10k, C72 100 nF: 40 kHz down {math.hypot(1,2*math.pi*f*1e-3):.0f} times')
