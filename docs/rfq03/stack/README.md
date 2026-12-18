# U188–U190 · Sensor tab axial fit

Original root `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Identity only. Keep disconnected.

[Inputs](inputs.sha256) distinguish RFQ 03 A1-Q1 tab `5893738d9b5d4676f3735a627afae4935cf3321f162cc9fbd2f098b3e401e6e7` in `worktrees/ctrl-c51/zapote/ui-board` from the WP2 r5.4 cap-only donor under `output/temper-knob-contract/wp2/r5.4-cap-only`. Assume alignment solely to isolate axial fit at each of three mounts. [U162–163](../fasteners/README.md) still block H3 registration and M2 versus M2.5 compatibility. No order, coupon or design change.

## U188 · G3 fails at minimum grip

Donor `build/BOM.csv` rows 17–18 specify turned PEEK and Fabory 48020020004 M2 × 4 brass. The nominal PASS in `sim/project-check-diff.csv` row A-G3-rear-tab-screw requires **≥0.30 mm tip gap to the full-diameter bottom** and **≥1.50 mm web**. It records engagement without a minimum. At nominal 3.38 mm grip, penetration is 0.62 and gap 0.40. Apply the tab's 1.60 ±0.16 mm PCB range independently of each spacer case, holding the screw and 1.02 mm cylindrical depth exact. All dimensions below are mm.

| Spacer | Grip | Minimum tip gap | Depth needed for gap alone |
|---|---|---:|---:|
| E5 1.78 ±0.10 | 3.12–3.64 | 0.14 | 1.18 |
| Donor simulation 1.78 ±0.05 | 3.17–3.59 | 0.19 | 1.13 |
| Exact 1.78 | 3.22–3.54 | 0.24 | 1.08 |

E5 misses G3 by 0.16. The positive 0.14 gap excludes geometric tip contact at these dimensions. Another 0.14 of combined longer screw, thinner grip or shallower bore reaches the cylinder end. Incomplete tapped threads can interfere sooner.

The shop DXF and model reserve 0.48 for the drill point. At 3.00 sheet thickness, I01 leaves exactly 1.02 cylindrical depth. A fixed drill leaves 1.40 or 1.35 web at the donor simulation's 2.90 and estimated 2.85 sheet lows. These are separate sensitivities in `sim/tolerance_a4.json`. The ±0.05 pocket web tolerance in `src/drawings.py` does not relax the tap minimum. The BOM's 3.175 alternative changes pocket depth and die position. Even its theoretical 1.195 tap ceiling leaves only 0.015 beyond 1.18 and assumes a changed drill.

## U189 · How much thread could fit?

Let grip span [a,b], nominal underhead length L ±t, full depth D, and desired axial overlap E after the donor's assumed 0.20 tip chamfer. Ideal threads extend from the entrance. Both extremes require

`b + 0.20 + E + t ≤ L ≤ a + D − 0.30 − t`.

With freely chosen L, minimum D is `b − a + 0.20 + E + 0.30 + 2t`. At E5 and D = 1.02, even E = 0 leaves only L = 3.84 exact, with zero post-chamfer overlap at maximum grip. **One 0.40 pitch is a sensitivity**, close to the BOM's nominal 0.42 overlap. It requires L ≥4.24 and ≤3.84 simultaneously, or D ≥1.42 with a different length and sheet ≥3.40. A deeper hole alone cannot improve the 4.00 screw's 0.16 thick-end overlap. Any entrance loss adds directly to the lower length bound. Tap runout and usable thread depth need independent inspection.

## U190 · Matching and head envelope

For the one-pitch case at L = 4.00, grip must be 3.28–3.40. Hypothetical ±0.05 screw variation narrows this to 3.33–3.35. The [readback](results.txt) treats length tolerance as unknown. At exact length, individually matching E5 spacers covers board thickness 1.44–1.72 only. A 1.76 board needs ≤1.64 spacer, outside E5. Donor ±0.05 PEEK covers only 1.45–1.67 and exact 1.78 covers 1.50–1.62. A fixed shim shifts the range without reducing spread. Check all three seats together for coplanarity and Hall position.

The archived Fabory dimensions bound the head at Ø3.8 × 1.3. Reserve up to 4.94 behind the fascia rear (w = −7.94 at nominal sheet) before tool access. A centered head has 0.55 radial projection beyond Ø2.7, falling to 0.20 on one side at 0.35 shaft play using maximum head diameter. This cannot guarantee bearing or installed clearance. Obtain the mating drawing, screw limits, tap profile, head and driver access and an agreed engagement criterion before reconsidering fit. Strength and retention remain unassessed.

Replay from the integration checkout with `sh docs/rfq03/stack/check.sh /Users/bennet/Desktop/temper`. [Rust tests](stack.rs) check nominal values, all grip and length corners on a 1 µm length grid, depth boundaries and individual spacer matching.
