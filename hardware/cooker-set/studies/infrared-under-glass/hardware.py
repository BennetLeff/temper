"""Field, heat and view of a detector in the coil's eye. python3 hardware.py > out/hardware.txt    C, rough: no shielding by the can's own currents in the disc, no magnetic saturation."""
import numpy as np
w = 2 * np.pi * 45e3; B = 4.4e-3; rho = .49e-6; mu0 = 4e-7 * np.pi                     # field: em/eye.txt of the coil study, 28 A rms, on the axis just under the glass (C)
print(f"field on the axis at 28 A: {B*1e3} mT peak at 45 kHz (C, coil study)")
base = np.pi / rho * .3e-3 * (w * B) ** 2 * 4.6e-3 ** 4 / 16; r, h, t = 4.1e-3, 3.5e-3, .2e-3; R = rho * 2 * np.pi * r / (t * h); X = w * mu0 * np.pi * r * r / (h + .9 * r); wall = (w * B * np.pi * r * r) ** 2 / 2 * R / (R * R + X * X)
print(f"heat in a TO-39 can (nickel-iron, 0.49 uohm m, taken as non-magnetic, so low): header {base:.2f} W + cap wall {wall:.2f} W = {base+wall:.2f} W at full power, {(200/1800)*(base+wall):.2f} W at 200 W")
for th in (100, 200): print(f"   warms it by about {th*(base+wall):.0f} K at {th} K/W (G)")
print(f"volts in an open loop of 1 mm2: {w*B*1e-6*1e3:.1f} mV peak; the thermopile gives about 30 V/W")
print("view of a 35 degree part (half response at 17.5 degrees), middle of the lens 1.3 mm radius:")
for d in (8, 15, 25): print(f"   {d:2d} mm under the glass: half-response spot on the pan {2*(1.3+d*np.tan(np.radians(17.5))+4*np.tan(np.arcsin(np.sin(np.radians(17.5))/1.5))):.0f} mm across; clear hole needed in the mica just under the glass about {2*(1.3+d*np.tan(np.radians(27))):.0f} mm")
