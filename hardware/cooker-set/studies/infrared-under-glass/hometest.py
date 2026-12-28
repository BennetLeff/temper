"""Can a part anybody can buy see the pan through cooktop glass? An MLX90614 with the bare silicon lens (types xCH, xCI: data sheet, spectral range note) behind a cold chip of the same glass, 4 mm. python3 hometest.py > out/hometest.txt   C, with the lens taken as grey"""
import numpy as np
from radio import Band, BANDS, coeffs, B
BANDS["all"] = (1.1, 15.); l = np.linspace(1.1, 15., 1200); w = np.gradient(l); S = 5.670e-8; W = lambda T: S * (T + 273.15) ** 4 / np.pi
chip = coeffs(l, [1.0])[0][0]; G = np.array([.95, .94, .93, .92]); H = np.array([.66, .60, .56, .54])                       # share of a black source that one 4 mm plate passes; glass temperatures as in signals.py
def reading(e, Tp, sh, Ta=30.): c = coeffs(l, [e])[:, 0]; Tg = 25 + (Tp - 25) * sh; s = c[0] * B(l, Tp) + sum(c[1 + k] * B(l, Tg[k]) for k in range(4)) + c[5] * B(l, 40.); return float(((chip * (s - B(l, Ta))) * w).sum())      # chip at the sensor's temperature adds nothing
k = W(31.) - W(30.); print("the chip lets through, of the glow of a black body at 200 C:", f"{100*float((chip*B(l,200.)*w).sum())/W(200.):.1f} %"); print("reading above the sensor's own temperature, K (resolution 0.02, own error 0.5 near room temperature, data sheet), and what 0.1 K of it means in pan temperature")
for nm, sh in (("heating", H), ("holding", G)):
    for e in (.2, .6, .95): print(f"  {nm} emissivity {e:.2f}, pan 60/100/150/200/250 C: " + " | ".join(f"{reading(e,T,sh)/k:5.2f} K, {.1*k/(c_:=max((reading(e,T+1.,H*0+(25+(T-25)*sh-25)/(T+1.-25))-reading(e,T,sh)),1e-9)):5.1f} K" for T in (60., 100., 150., 200., 250.)))
