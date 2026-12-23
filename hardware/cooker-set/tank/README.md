# Coil and capacitors for the 1200 W cooker

Decided 2026-12-23. **Every figure is calculated. No coil, pan or capacitor board has been measured.**

| Item | Choice |
|---|---|
| Coil | The R1 coil from branch `study/coil-r1`, wound here, **with its spare outer turn kept**: 21.93 turns, about 84.6 µH installed with no pan. The R1 former already has the notches |
| Capacitors | The power board's five 100 nF parts stay. A small separate **capacitor board of fifteen 100 nF parts** (same B32643H8104J000) goes in the lead between J2 and the coil: 0.375 µF in total |
| Current limit | Start at 17.5 A. Raise to 22 A, then 24 A, only through "Raising the commissioned tank ceiling" in `firmware/components/power/COMMISSIONING.md` |
| Lag limit | 45° as shipped. Lowering it to 35° is worth doing after the bench proves clean switching there; it relaxes a safety margin, so it needs that evidence first |

## What it should give, at the wall on 120 V

From `loop_check.txt`, which runs the firmware's own control loop. Two sets of pans, because they disagree by up to a factor of two and neither was measured.

| Current limit, lag | Published pans: median, share at 1200 W or more | Simulated pans: the same |
|---|---|---|
| today's R1 and board bank, 17.5 A, 45° | 719 W, 0 % | 1113 W, 27 % |
| chosen, 17.5 A, 45° | 813 W, 1 % | 1185 W, 46 % |
| chosen, 22 A, 45° | 1220 W, 53 % | 1425 W, 74 % |
| **chosen, 24 A, 45°** | **1409 W, 77 %** | **1432 W, 74 %** |
| chosen, 24 A, 35° | 1409 W, 77 % | 1449 W, 98 % |

So 1200 W is reached with most pans at 24 A, not with all. The least responsive tenth of pans still get about 0.9 to 1.05 kW.
**The ceiling is 1474 W** while the inlet current is only estimated (13.5 A with 10 % allowance). Measuring the inlet current would lift it to about 1756 W.
A true 1800 W is the whole of a 15 A outlet at 120 V, so it needs a 20 A inlet and circuit.

## Why this arrangement

- Fewer capacitors on the power board would suit the coil but put about 8.8 A in each part against a limit near 6.2 A.
- A second column of capacitors does not fit on the power board without re-planning it (`zapote/power-stage-120v/validation-results/11-candidates/c51-bank-source/col2-feasibility`).
- Two banks in series leave every part and every power-board node at today's stress for the same current. The separate board can be changed after the first coil is measured; the power board cannot.
- Fifteen parts rather than ten: ten gives slightly more power on weak pans, but more steel pans trip at the start (2.3 % against 0.5 % of the simulated set) and the coil sees more voltage.

## Limits the other parts must meet at 24 A

| Quantity | Value |
|---|---|
| Coil voltage | up to 393 V rms over a line cycle; about 850 V at the peak (2.17 times the rms, round 6) |
| Heat in the winding | up to 105 W (55 W at 17.5 A, 89 W at 22 A), against 91 to 107 W used for the enclosure's airflow |
| Current in each power-board capacitor | 0.84 of its limit at 85 °C, so it needs moving air: about 20 and 17 W/m²K on the two faces |
| Current in each capacitor on the second board | one third of that |
| Start with an aluminium pan | trips. Do not use aluminium |

## Checks

`tank_verify.py`: ngspice agrees with the quick model within 3 % at ten points, a start at the crest of 132 V stays under the current trips for iron and steel pans, and an empty coil is recognised.
`loop_check.py`: the firmware loop settles where the model says; an empty coil stops after 2 s; aluminium trips.

Not covered: the real switching edge at 35° lag, coil and capacitor temperatures, warped or very small pans, and a line other than 120 V for power.
