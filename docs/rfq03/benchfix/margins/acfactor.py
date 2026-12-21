# 2-D filament (infinitely long conductors) estimate of AC resistance factor for thin PCB strips.
# Each strip is (x0_mm, width_mm, z_mm, thickness_mm, current_group). Group currents are prescribed
# and sum to zero. R_ac/R_dc is returned per group. Fundamental only; harmonics are handled by caller.
import numpy as np
RHO = 1.72e-8 * (1 + 0.00393 * 60)          # ohm m at 80 C
MU = 4e-7 * np.pi
def factor(strips, cur, f, dw=0.15):
    X, Z, A, G, T, W = [], [], [], [], [], []
    for x0, w, z, t, g in strips:
        n = max(1, int(round(w / dw))); d = w / n
        for i in range(n):
            X.append((x0 + (i + .5) * d) * 1e-3); Z.append(z * 1e-3); A.append(d * t * 1e-6); G.append(g); W.append(d * 1e-3); T.append(t * 1e-3)
    X, Z, A, G, W, T = map(np.array, (X, Z, A, G, W, T)); n = len(X)
    D = np.hypot(X[:, None] - X[None, :], Z[:, None] - Z[None, :])
    np.fill_diagonal(D, 0.2235 * (W + T))       # geometric mean distance of a rectangle
    L = -MU / (2 * np.pi) * np.log(D)
    R = RHO / A
    Zm = np.diag(R) + 2j * np.pi * f * L
    groups = sorted(cur)
    B = np.array([(G == g).astype(float) for g in groups]).T
    M = np.block([[Zm, -B], [B.T, np.zeros((len(groups),) * 2)]])
    rhs = np.r_[np.zeros(n), [cur[g] for g in groups]]
    I = np.linalg.solve(M, rhs)[:n]
    out = {}
    for g in groups:
        s = G == g
        out[g] = float((R[s] * abs(I[s]) ** 2).sum() / (abs(cur[g]) ** 2 / (1 / R[s]).sum()))
    return out
F, I1, I2, B = 0.0, 0.035 + 0.0, 0, 0
ZF, Z1, Z2, ZB = 0.0, 0.4355 + 0.065, 0.4355 + 0.061 + 0.5 + 0.065, 1.53   # layer mid-heights, mm
CASES = {
    # isolated strip, return 60 mm away (no help from a nearby plane)
    "strip12_alone": [(0, 12, ZF, .07, "a"), (60, 12, ZF, .07, "b")],
    "strip16_alone": [(0, 16, ZF, .07, "a"), (60, 16, ZF, .07, "b")],
    # sw_a on F.Cu facing sw_b on B.Cu, full overlap and half overlap
    "facing_F_B": [(0, 12, ZF, .07, "a"), (0, 12, ZB, .07, "b")],
    "half_F_B": [(0, 12, ZF, .07, "a"), (6, 12, ZB, .07, "b")],
    # bus_p In2 facing hv_ret In1 (planes, 40 mm and 25 mm wide)
    "planes40": [(0, 40, Z1, .061, "a"), (0, 40, Z2, .061, "b")],
    "planes_off": [(0, 40, Z1, .061, "a"), (20, 40, Z2, .061, "b")],
}
if __name__ == "__main__":
    print("case\tfreq_kHz\tRac_over_Rdc")
    for name, s in CASES.items():
        for f in (35e3, 60e3, 120e3):
            r = factor(s, {"a": 1, "b": -1}, f)
            print(f"{name}\t{f/1e3:.0f}\t{r['a']:.3f}")
