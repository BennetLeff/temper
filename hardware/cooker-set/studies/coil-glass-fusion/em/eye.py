"""Field at the glass's underside in the coil's eye, and what it heats there. python3 eye.py > eye.txt (1 process)"""
import numpy as np, coil_geometry as G, coil_model as CM, materials as M
W = G.with_spare(G.R1); p = M.pan("cast_iron", radius_mm=110); m = CM.build(W, enclosure=False, pan=p, refine=1.4); m.solve(45e3, current=2**.5)
r = np.array([0., 3, 6, 10, 15]) * 1e-3 + 1e-4; w = 2 * np.pi * 45e3; print("peak field per rms amp, uT, at r 0 3 6 10 15 mm")
for z in (105.5, 104.5, 102.): 
    Br, Bz = m.B_at(r, np.full(5, z * 1e-3)); print(f"  z {z-106:+.1f} mm from the glass's underside: vertical {np.round(abs(Bz)*1e6)}  sideways {np.round(abs(Br)*1e6)}")
Br, Bz = m.B_at(r, np.full(5, .1055)); B = abs(Bz)[2] * 28; print(f"at 28 A: {B*1e3:.1f} mT peak")
s = 5.8e7
print("heat in parts lying flat there, 28 A (thin-plate sums, no self-shielding, so high): 30 mm copper sheet 35 um: %.1f W; 30 mm of 304 steel 0.1 mm: %.2f W" % (np.pi*s*35e-6*(w*B)**2*.015**4/16, np.pi*1.4e6*1e-4*(w*B)**2*.015**4/16))
for wd in (.15e-3, .3e-3): print("  heater track %.2f mm wide, 35 um copper, 3 m long: %.2f mW" % (wd*1e3, s*35e-6*wd**3*(w*B)**2/24*3*1e3))
print("  volts picked up by each 1 cm2 of open loop: %.2f V peak" % (w*B*1e-4), "| Pt100 film 2 x 2 mm, 1 um platinum: %.4f mW" % (np.pi*9.4e6*1e-6*(w*B)**2*.001**4/16*1e3))
