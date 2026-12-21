#!/usr/bin/env python3
"""Gate-drive element dissipation, IPW65R018CFD7 (Infineon Rev 2.0) + UCC21550.
Qg(V) is piecewise from the datasheet typical values; only typ Qg is published, so x1.2 margin is applied.
Full Miller charge is kept at turn-on although ZVS removes it (pessimistic)."""
import numpy as np

# datasheet Table 6 + Diagram 10: Qgs 67 nC to the 5.8 V plateau, Qgd 71 nC, Qg 234 nC at 10 V, Ciss 11.66 nF
def qg(v):
    slope = (234 - 67 - 71) / (10 - 5.8)                      # nC/V above plateau
    return np.interp(v, [-2.0, 0.0, 5.8, 5.81, 15.0, 19.0],
                     [-2 * 11.66, 0.0, 67.0, 138.0, 138 + slope * 9.19, 138 + slope * 13.19])
CGS = 1.0                      # nF, C55-type 1 nF at each gate
RG_INT, RG, RROFF, ROL = 2.7, 3.9, 1.0, 0.55
ROH_DC, ROH_BOOST = 5.0, 1.47 * 5 / (1.47 + 5)
VF, RD = 0.30, 0.08            # PMEG6030EP discharge diode (assumed piecewise model)
VLO, VHI = -2.0, 15.0

v = np.linspace(VLO, VHI, 4000)
q = (qg(v) - qg(VLO) + CGS * (v - VLO)) * 1e-9
QTOT = q[-1]

def turn_on(roh):
    """energy per element: all series resistances share the gate current"""
    e = np.sum((VHI - 0.5 * (v[1:] + v[:-1])) * np.diff(q))       # total J in resistances
    r = roh + RG + RG_INT
    return {"driver": e * roh / r, "R10": e * RG / r, "Rg_int": e * RG_INT / r}

def turn_off():
    """gate -> (R10 || diode+R53) -> driver ROL; internal Rg in series"""
    out = {"driver": 0.0, "R10": 0.0, "Rg_int": 0.0, "R53": 0.0, "D6": 0.0}
    for k in range(len(v) - 1, 0, -1):
        dq = q[k] - q[k - 1]
        drive = 0.5 * (v[k] + v[k - 1]) - VLO                     # gate charge node to VSS
        lo, hi = 0.0, drive / (RG_INT + ROL)
        for _ in range(50):                                        # bisect total current
            i = (lo + hi) / 2
            vb = drive - i * (RG_INT + ROL)                        # across the parallel branch
            i2 = vb / RG + max(0.0, vb - VF) / (RROFF + RD)
            lo, hi = (i, hi) if i2 > i else (lo, i)
        ir = vb / RG; idd = max(0.0, vb - VF) / (RROFF + RD); i = ir + idd
        dt = dq / i
        out["driver"] += i * i * ROL * dt
        out["Rg_int"] += i * i * RG_INT * dt
        out["R10"] += ir * ir * RG * dt
        out["R53"] += idd * idd * RROFF * dt
        out["D6"] += idd * (VF + idd * RD) * dt
    return out

off = turn_off()
print(f"gate charge {VLO:g}->{VHI:g} V including 1 nF: {QTOT*1e9:.0f} nC (typ)")
for margin in (1.0, 1.2):
    for f in (35e3, 60e3):
        for name, roh in (("boost", ROH_BOOST), ("ROH=5", ROH_DC), ("ROH=0 bound for R10", 0.0)):
            on = turn_on(roh)
            tot = {k: (on.get(k, 0) + off.get(k, 0)) * f * margin for k in set(on) | set(off)}
            print(f"x{margin} {f/1e3:.0f} kHz {name:20s}" + " ".join(f"{k}={tot[k]*1e3:.0f}mW" for k in ("R10", "R53", "D6", "Rg_int", "driver")))

worst = (turn_on(0.0)["R10"] + off["R10"]) * 60e3 * 1.2
drv_all = QTOT * (VHI - VLO) * 60e3 * 1.2 * 2 + 0.05             # both outputs, every joule in the driver + 50 mW Iq
drv_est = sum((turn_on(ROH_DC)["driver"] + off["driver"]) * 60e3 * 1.2 for _ in range(2)) + 0.05
print(f"R10 worst {worst*1e3:.0f} mW ({worst/0.485:.0%} of the 485 mW rating at 100 C)")
print(f"U1 (two outputs, 60 kHz, x1.2): {drv_est:.2f} W -> +{drv_est*74.1:.0f} K; absurd bound all energy in driver {drv_all:.2f} W -> +{drv_all*74.1:.0f} K (theta-JA 74.1 K/W)")
# selected part CRCW12063R90FKEAHP: 0.75 W to 70 C, linear to zero at 155 C (sourcing/README.md)
for tb in (100, 110):
    print(f"R10 rating at {tb} C: {0.75 * (155 - tb) / 85 * 1e3:.0f} mW")
assert worst < 0.75 * (155 - 110) / 85 / 2, "R10 above half of the 110 C rating"
assert drv_est * 74.1 < 40

qoss = 1.62e-6   # C: Co(tr) 4144 pF x 400 V = 1.66 uC at 400 V, ~1.62 uC at 170 V
need = 2 * qoss + 2e-9 * 170 * 1.0
print(f"ZVS: leg swing needs ~{need*1e6:.1f} uC in 442 ns dead time -> >= {need/442e-9:.1f} A switching current")
assert 7 < need / 442e-9 < 10
