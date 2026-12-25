# Coil and capacitors for the 1200 W cooker

**Superseded as a target on 2026-12-23:** 1800 W is required (`../REQUIREMENTS.md`). This page describes the 24 A design as it stands; `power_1800.txt` shows the way up. Values for the single power board: `values_1800.txt`, explained in `../one-board`.

Decided 2026-12-23. **Every figure is calculated. No coil, pan or capacitor board has been measured.**

| Item | Choice |
|---|---|
| Coil | The R1 coil from branch `study/coil-r1`, wound here, **with its spare outer turn kept**: 21.93 turns, about 84.6 µH installed with no pan. The R1 former already has the notches |
| Capacitors | The power board's five 100 nF parts stay. A small separate **capacitor board of fifteen 100 nF parts** (same B32643H8104J000) goes in the lead between J2 and the coil: 0.375 µF in total |
| Current limit | Start at 17.5 A. Raise to 22 A, then 24 A, only through "Raising the commissioned tank ceiling" in `firmware/components/power/COMMISSIONING.md` |
| Lag limit | 45° as shipped. Lowering it to 35° is worth doing after the bench proves clean switching there; it relaxes a safety margin, so it needs that evidence first |

## What it should give, at the wall on 120 V

From `loop_check.txt`, which runs the firmware's own control loop on what the firmware would measure. Two sets of pans, because they disagree by up to a factor of two and neither was measured.

| Current limit, lag | Published pans: median, share at 1200 W or more | Simulated pans: the same |
|---|---|---|
| today's R1 and board bank, 17.5 A, 45° | 721 W, 0 % | 1082 W, 13 % |
| chosen, 17.5 A, 45° | 815 W, 1 % | 1079 W, 35 % |
| chosen, 22 A, 45° | 1228 W, 54 % | 1273 W, 62 % |
| **chosen, 24 A, 45°** | **1281 W, 77 %** | **1275 W, 62 %** |
| chosen, 24 A, 35° | 1281 W, 77 % | 1287 W, 89 % |

So 1200 W is reached with about 60 to 80 % of pans at 24 A. The least responsive tenth get about 0.75 to 1.1 kW.
**The most any pan takes is about 1320 W**, because the firmware only estimates the inlet current, reads its own power a little high, and must keep the cord under 13.5 A.
Measuring the inlet current would lift that to at most about 1.6 kW (13.5 A at 120 V). A true 1800 W is the whole of a 15 A outlet at 120 V, so it leaves no margin on that outlet; use a 20 A circuit on the bench.

*Corrected the same day.* The first version fed the loop ideal values and gave 1409 to 1432 W and a 1474 W ceiling. A pre-mortem found that, and that the firmware
reserved inlet current for a 32 W blower this cooker does not have (`blower_aux.c`, then 0.49 A with `TEMPER_BENCH_COOKER`; 0.86 A for the box's two fans, which is in `loop_check.txt`).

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
| Start with an aluminium or copper pan | 150 to 210 A on s59 if nothing stopped it, over 600 at the worst tolerances (`start_peak.txt`). Only the hardware trip acts in time, and it has never been tested at that current: **the transistors may be lost. Never use one** |

## The wall current's true rms

`wall_wave.py` works out the line current and passes it through the sensor's circuit into the firmware's own code. The rectifier has almost no storage behind it, so the current follows the voltage: with
clean mains 1 % of third harmonic for a linear pan, about 10 % if the iron saturates as expected, 20 % at the end of the range taken. **No pan's current was measured.** The input filter let the firmware read those up to 2.5 % low (5 to 6 % for sine to the fifth power, which this cooker does not draw). It now undoes the filter.

**Bound: at most 1.9 % low, inside the 2 % allowed,** for the 384 full-load currents in part 2 and 3 of that file, any capacitor within 10 %, 5 % of drift after the trim, and an adapter that takes 55 W or less. **The 5 % is assumed.** C72 is X7R and may move 15 %: then the reading is up to 3.2 % low (3.7 for the V^3 pan) and the cord carries up to 15.28 A. So nothing runs at 15 A until a cold and hot comparison shows 1.0 % or less (`OPEN.md` H20, `bringup.py`). Nor does the bound hold for sine to the fifth power with drift (2.7 %), or a wall meter whose error was not added.

**The transformer (Talema AC1020).** Its data sheet gives 1000:1, 41.8 ohm, 20 A nominal and 60 A at most, 0.100 V/A at 20 A and 0.097 at 2 A with 100 ohm, and a typical excitation curve. It is titled 50/60 Hz and says nothing about harmonics, phase or tolerance.
Inferred from that curve, not stated: at 15 A the winding and its 50 ohm load need 1.4 V, which takes about 0.4 mA of the 15 mA, so 0 to 2.5 % is lost at 60 Hz, mostly out of phase, and the trim takes it out. The magnetising impedance grows with frequency, so harmonics lose less, not more: they read up to 2.5 % high against 60 Hz,
the safe side. Stray inductance hardly matters in a current transformer with a load of 50 ohm. Between 12 and 15 A the ratio moves 0.3 % at most. To measure: `OPEN.md` H20.

## Checks

`tank_verify.py`: ngspice agrees with the quick model within 3 % at ten points, a start at the crest of 132 V stays under the current trips for iron and steel pans, and an empty coil is recognised.
`loop_check.py`: the firmware loop settles where the model says; an empty coil stops after 2 s; aluminium trips.

Not covered: the real switching edge at 35° lag, coil and capacitor temperatures, warped or very small pans, and a line other than 120 V for power.
