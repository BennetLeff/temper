"""A coil lead touches an earthed wire while the bridge runs: 0.7 uF, 85 uH, 0.7 uF, line crest. Then gates off."""
import subprocess,re
def run(node,R,f,L=1.5e-6,Rp=3.0):
    T=1/f; d=T/2-3e-7
    c=f"""* touch
Va a0 0 PULSE(0 170 0 50n 50n {d} {T})
Vb b0 0 PULSE(170 0 0 50n 50n {d} {T})
Ra a0 a 0.05
Rb b0 b 0.05
C1 a x 0.7u
Lc x y1 85u
Rc y1 y {Rp}
C2 y b 0.7u
Rt {node} t {R}
Lt t e {L}
Vm e 0 0
.control
tran {T/200} {60*T} {30*T} {T/400}
meas tran ir rms i(Vm)
meas tran ip max i(Vm)
meas tran ic rms i(Lc)
meas tran il max i(Va)
meas tran im min i(Va)
meas tran bl max i(Vb)
quit
.endc
.end"""
    open('t.cir','w').write(c); o=subprocess.run(['ngspice','-b','t.cir'],capture_output=True,text=True).stdout
    g=lambda k:float(re.search(rf'^{k}\s+=\s+(\S+)',o,re.M)[1]); return g('ir'),g('ip'),g('ic'),max(g('il'),-g('im')),g('bl')
for f in (40e3,60e3):
    for n in('x','y'):
        for R in (.2,1,10,100): r=run(n,R,f); print(f'{f/1e3:.0f} kHz, {"J2 lead" if n=="x" else "J5 lead"}, touch {R:5.1f} ohm: {r[0]:5.1f} A rms, {r[1]:5.1f} peak to earth; coil {r[2]:4.1f} A rms; leg peaks {r[3]:.0f} and {r[4]:.0f} A')
print('gates off: 60 Hz through both banks in series with the open bridge: under 1 mA (studies/water-detector/REPORT-v2.md)')
