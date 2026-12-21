# Copper fixes for Bench 1 (HOLD candidate, frozen)

Candidate board SHA-256 `523c889b217e64c5969d6c678a1298a3dfc98f462c4508a49d6701ea63e4a503`. Nothing is released or ordered. There is no built board, no part fit and no supplier placement preview.

| Change | Detail |
|---|---|
| P1-1 | C75, C104, C82, C108 moved to the U41/U42 output pins |
| L1 | Pin rows 25 → 19.5 mm |
| Lead holes | Q2/Q3/Q5/Q6, J1, J6, J12, U70, PS1 enlarged; pads unchanged |
| Silk | Pin 1 mark on U70; outline and pin 1 mark on PS2 |
| R10/R12/R18/R20 | CRCW12063R90FKEAHP in source, schematic, netlist, board and BOM |
| Part numbers | The 15 benchparts substitutions written into source, schematic and board |

RV1 copper is **not** changed: hand-form its leads (see `assembly/Assembly-notes.md` in the Fix ZIP).

## P1-1: finding and fix

RECOM R24C2T25/R datasheet (Rev. 1-2024):

- p.5: "For COUT1 add a 2.2µF or more and a 100nF capacitor for high-frequency decoupling of VOUT+ to VOUT-. Place the capacitors close to the VOUT+ and VOUT- pins."
- p.13, pins 28/29: "Connect a 10µF or more and 0.1µF ceramic capacitor between VOUT+ and VOUT-."

C75, C104 (module U41) and C82, C108 (U42) were **moved**, not added. They are the module's own output capacitors: `f6_bias.ato` says "one 10 uF + 100 nF at the module pins (the second 10 uF is dropped for the module's 16 ms soft-start time-out)". A second 10 µF would put the dropped capacitance back.

Distances in mm, pins 28/29 to the capacitor (`routes.py`; "copper" is along pads, tracks, pours and planes):

| Part | Value | Straight, before → after | Copper VOUT+ | Copper VOUT− |
|---|---|---|---|---|
| C75 (U41) | 100 nF | 46.5 → 2.8 | 71.6 → 1.9 | 47.1 → 3.0 |
| C104 (U41) | 10 µF | 25.6 → 7.1 | 24.6 → 5.0 | 25.4 → 4.8 |
| C82 (U42) | 100 nF | 51.8 → 2.8 | 85.2 → 1.9 | 52.5 → 4.9 |
| C108 (U42) | 10 µF | 26.5 → 8.4 | 40.9 → 6.7 | 26.6 → 6.2 |

DC bias of one 10 µF, 50 V capacitor (`dcbias.py`; worst stacks −10 % tolerance and −15 % temperature): 17 V 3.44 / 2.63 µF, 18 V 3.22 / 2.46, 19 V 3.03 / 2.32 (typical / worst). The curve is Taiyo Yuden's for MSASU32MAB7106KPNA01, their substitute for the BOM's UMK325AB7106KM-T (no curve of its own). Ageing is not included (an assumed 7 % gives about 2.16 µF at 19 V).

## L1

TDK B82726S22*3A020 drawing (5/26) p.3: rows 19.5 ±0.5 mm, 10 ±0.5 within a row, pins Ø2 ±0.1. 25 mm is the base width. Pads 3/4 moved from y = 56 to 50.5; holes 3.0 mm (needed: 2.1 + 2 × 0.354 = 2.81); `n_filt` F.Cu pour raised from y = 40 to 36; the two 1.0 mm tails extended.

| Path (`power.py`, comparison only) | Resistance before → after | Passage beside L1 |
|---|---|---|
| `l_filt`, L1.4 → J14 | 7.208 → 6.960 mΩ | 4.0 → 4.0 mm |
| `n_filt`, L1.3 → BR1.3 | 8.494 → 8.281 mΩ | 8.4 → 8.4 mm |

The known 2.64 mm neck near J7–J10 is untouched. Gap between the two windings: 3.2 mm, as before. Body clearance (`bodies.py`): C1 4.90 → 2.65 mm, C5 2.60 → 5.85, C2 1.75, RV1 5.50.

## Lead holes

Finished-hole tolerance +0.13 / −0.08 mm (`benchcam/Fabrication.md`). Ring floor 0.254 mm (2 oz). "Play" is the smallest finished hole minus the largest lead. Full table with hole-to-copper distances per layer: `holes.tsv` (`holecheck.py`; all four layers, nearest 0.46 mm).

| Ref | Hole | Pad | Ring nominal / at largest hole | Play | Reason |
|---|---|---|---|---|---|
| Q2 Q3 Q5 Q6 | 1.5 → **1.8** | 2.5 × 4.5 | 0.35 / 0.285 | 0.06 | lead 1.40 × 0.89, diagonal 1.66 (Infineon p.12) |
| J1 | 1.3 → **1.4** | 2.6 | 0.60 / 0.535 | 0.05 | 0.9 square pin, diagonal 1.27 |
| J6 | 1.4 → **1.5** | 2.6 | 0.55 / 0.485 | 0.06 | 1.1 × 0.8 pin, diagonal 1.36 |
| J12 | 0.95 → **1.0** | 1.7 × 1.95 | 0.35 / 0.285 | 0.015 | 0.64 square post, diagonal 0.905 |
| U70 | 1.0 → **1.15** | 1.8 | 0.325 / **0.260** | 0.26 | pin 0.813, pitch ±0.25 |
| PS1 | 1.5 → **1.9** | 3.0 | 0.55 / 0.485 | 0.78 | pin 1.04, drawing tolerance ±0.5 |
| PS2 | 1.6 (kept) | 2.2 | 0.30 / **0.235** | 0.48 | see below |
| L1 | 2.5 → **3.0** | 4.0 | 0.50 / 0.435 | 0.82 | lead 2.1, pitch ±0.5 |

- **PS1:** the play covers one pin off by 0.5 mm in both x and y against another. It does not cover two pins off in opposite directions (that needs a 2.45 hole, which the pad cannot take).
- **PS2:** pins may be off by 0.48 mm against a general drawing tolerance of ±1 mm. Covering that needs about a 2.55 hole and bigger mains pads. Test-fit a sample or get a Mean Well answer. Its unchanged ring is 0.235 mm at the largest hole.
- **J12:** 1.0 is the top of JST's 0.9 +0.1/0; a hole finished at 1.13 exceeds it.
- **J1, J6, J12** are 0.1, 0.1 and 0.1 mm above the maker's drawing hole (1.3, 1.4, 0.9).

## Pads that moved (for bring-up)

No test point moved. Board mm, before → after:

| Pad | Before | After |
|---|---|---|
| L1.3 (`n_filt`) / L1.4 (`l_filt`) | 242, 56 / 232, 56 | 242, 50.5 / 232, 50.5 |
| C75.1 `p_ha` / .2 `n_ha` | 47.15, 116.635 / 48.70, 116.635 | 55.9, 73.825 / 55.9, 75.375 |
| C104.1 / .2 | 58.05, 96.735 / 61.00, 96.735 | 57.875, 78.25 / 54.925, 78.25 |
| C82.1 `p_hb` / .2 `n_hb` | 1.55, 117.185 / 3.10, 117.185 | 9.55, 68.825 / 9.55, 70.375 |
| C108.1 / .2 | 13.05, 92.635 / 16.00, 92.635 | 12.175, 74.5 / 9.225, 74.5 |

## Checks (`check.sh`)

| Check | Result |
|---|---|
| Full-rule DRC, shipped rules and project, all severities, all track errors, parity | 0 violations, 0 unconnected, 0 parity, three runs |
| ERC | 81 warnings, 0 errors, identical to shipped |
| Netlist to pads | schematic by name, Atopile by connectivity, part numbers by ref |
| Atopile recompile | netlist and part table byte-identical |
| Changes against the shipped board | only the listed footprints, holes and silk, and copper inside seven boxes; no zone fill change outside them except under the pads whose holes grew |
| Spacing screen, 4 layers | same minima as shipped (hot/isolated 8.0454 mm), 0 flagged |
| Gerber control | the export commands reproduce the released 11 files from the shipped board |
| Controlled-part rotations | identical |
| Negative controls | a moved C10 and a swapped pad pair are rejected |

`../lands/check.sh` checks this board and the original and exits 0. Three items stay open on this board: `RV1-offset` (forming note), `PS2-extra` (fifth position, Mean Well question) and `PS2-drill` (1.6 mm holes kept: sample fit or Mean Well answer).

## Files

| File | Content |
|---|---|
| `Temper-Bench1-Copper-Fix-HOLD.zip` | Gerbers/drills (`Bench1-Bare-HOLD.zip`), front paste, `Candidate-BOM.csv` / `Candidate-CPL.csv` (`u71=dwer buffer=dbvr gate=crcw1`), assembly notes |
| `Temper-Bench1-Copper-Study-HOLD.zip` | Changed native project |
| `edit.py`, `l1.py`, `fit.py`, `fields.py`, `source.patch` | The changes |
| `package.sh` | Rebuilds both ZIPs. `CHOOSE=`, `BASE_BOM=`, `BASE_CPL=` override; it fails if the BOM's gate resistor differs from the board's |
| `check.sh` | All checks. `--quick` skips DRC; `--rebuild REPO` recompiles Atopile. Needs `../sourcing/` and python3 with numpy, scipy, shapely |

## Open

- **U39 input.** C108 used to sit 3.0 mm (copper) from U39's input. The nearest is now C87, 100 nF at 10.1 mm. U38 keeps its 100 nF at 13.8 mm. MIC5233 §4.2 says an input capacitor "may be required". Look at both 5 V monitor rails on the first board.
- **U41 trace under the module.** An existing F.Cu `p_ha` track leaves pins 28/29 northward under U41; RECOM p.13 says to avoid traces under the module. Not touched.
- **DIS capacitor pads at U1/U2: not added.** `dis.py` finds 0603 sites at both by placement only. At U2 the connection would need a new via and an inner-layer track in the 3V3 plane (by inspection, not routed).
- **U26 C98/C99: a real departure, effect unknown.** TPS7A47 wants capacitors "as near as practical" (p.16, p.20). In copper, C98 is 17.3 mm from IN; the nearest output 10 µF is C24 at 27.4 mm. Check `v15_ls` under a load step.
- Startup time with the capacitors at the pins is not bench-measured.
- L1's 3.0 mm holes leave a 0.5 mm radial gap (up to 0.62): check solder fill.
