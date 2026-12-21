# Bench 1 margins (audit items left unverified)

PCB SHA-256 e1096a63.... `sh check.sh` reruns everything from the tracked IO-Study ZIP (3 to 4 minutes; needs KiCad and
python3 with numpy, scipy, shapely). It passes when the statements here reproduce, **including the L1 defect**.
Nothing was measured; every thermal number is a model.

Input current: **10 A rms default** (J1 cULus Group D), with 12.6 A (1,440 W at 120 V, PF 0.95) as a second case.

## Copper change needed: L1 does not fit

| | Row pitch | Pins in a row |
|---|---|---|
| TDK B82726S22*3A020 (5/26), p.3 | **19.5 +/- 0.5 mm** | 10 +/- 0.5 mm |
| Board (`B82726S2_ReviewOnly`) | **25.0 mm** | 10 mm |

The 25 +/- 0.5 mm on the drawing is the base plate width, read as the pin pitch in `parts.ato`, the footprint and
`benchcam/Land-review.md`. Pins are 2 mm wire, holes 2.5 mm: a 5.5 mm error cannot be taken up.
Sheet: <https://www.tdk-electronics.tdk.com/inf/30/db/ind_2008/b82726s22x3.pdf>, SHA-256 e8002bfe....

- Fix (copper): move pads 3 and 4 from y = 56 to y = 50.5 and redo the `n_filt` / `l_filt` pours. **The F.Cu
  `n_filt` pour now covers the new pad 4 position and must be cut back**; other foreign nets are at least 4 mm away.
  Moving pads 1/2 instead leaves only about 2 mm to C5's body.
- Rework alternative: mount the choke mechanically and join its four wires to the holes with short 2.5 mm2 links.
- Because a reviewed land was wrong, **recheck every other through-hole land against its drawing**. Only the pitches
  in `mech.py` were checked here.

## Verdicts

| # | Item | Verdict |
|---|---|---|
| 1 | Gate drive | OK |
| 2 | Snubbers C12/C13/C19/C20 | Bench measurement |
| 3 | R5 and trip point | OK with stated limit (wide trip band) |
| 4 | Copper temperature | OK with a tank-current limit; 28 A needs heavy straps or a copper redesign |
| 5 | U3, U37-U39 | OK; U3 needs board <= 83 C |
| 6 | U26 capacitors | Bench measurement |
| 7 | U1/U2 input filters | No retrofit before power; probe first |
| 8 | Mechanical | L1 as above; nylon hardware and insulated heatsink required |

## 1. Gate drive (IPW65R018CFD7 Rev 2.0, SHA-256 c364050a...)

- Datasheet: VGS +/-20 V static, +/-30 V dynamic; Qg 234 nC typ at 10 V (no maximum given); Rg 2.7 ohm.
- -2 to +15 V plus the 1 nF at the gate: about 388 nC. At 60 kHz with x1.2: R10/R12/R18/R20 **<= 0.14 W**, R53-type
  36 mW, driver package about 0.30 W (+22 K). `gate.py`.
- CRCW12063R90FKEAHP allows 0.485 W at 100 C. Modelled board at these resistors is at most 110 C (12.6 A, 17 A tank,
  weak fan; 0.40 W allowed). The audit's 0.22-0.27 W and sourcing's 0.59-0.67 W bound put all loss in the external
  resistor; the MOSFET's 2.7 ohm takes a large share.
- U16 open: off bias -11.9 to -15.4 V, inside 20 V. The bias monitor disables the driver. C126/C127 (16 V) see up to
  about 15.4 V: inside, no margin. U16 short: on +17.4 V (limit 20), off bias lost (0 V); U14 17.4 V (rec. 18), U3 fine.
- ZVS needs at least about 8 A switching current in the 442 ns dead time (output charge 1.6 uC per FET).
- Bench pass: gate-source within -10 to +19 V including ringing; VDS below 20 V when VGS crosses 4 V.

## 2. Snubbers

These are bare 1 nF 1 kV C0G capacitors (CC1206JKNPOCBN102) across each FET; **there are no snubber resistors**.
Yageo publishes no dv/dt or ripple-current rating, so paper cannot close this. Estimates: dv/dt <= 17 V/ns with ZVS at
40 A; 36 mW in ZVS, 0.2 W if hard switched. Bench pass: case rise <= 20 K over adjacent board, peak <= 500 V.

## 3. R5 (WSK2512 1 mohm: 1 W to 70 C, zero at 170 C)

- 0.23 W at 15 A tank, 0.80 W at 28 A (element ambient then must stay below 90 C).
- Trip 92.6 A nominal; 85-100 A from 0.1 % resistors alone; **71-116 A** with comparator offset (+/-6 mV) and R5.
  Kelvin trace drop lowers it about 1.6 A. TCR adds under 2 % at 100 C.
- Bench pass, unpowered bridge, no current: V(OCP_NODE) - V(OCP_THRESH) = 42.5 to 50 mV. This does not cover offset.
- Sense lands are 0.30 mm shorter than Vishay's: inspect the joints.

## 4. Copper temperature

Own DC sheet solve plus 1 mm thermal grid (`electrothermal.py`), ambient 40 C, copper limit 105 C. AC factors 1.30
(tank) and 1.80 (ripple) from a 2-D filament estimate (`acfactor.py`). Part heat and airflow h are assumptions.
Line-path loss agrees with the earlier estimate within 4 %.

| Air (h, W/m2K per face) | Allowed tank A, 10 A in | Allowed tank A, 12.6 A in |
|---|---|---|
| Still, boxed (6) | 7.1 | 0 |
| Still, open (10) | 13.0 | 12.5 |
| About 1 m/s (15) | 15.9 | 15.7 |
| 2-3 m/s (20) | 18.0 | 17.9 |
| 3-5 m/s, both faces (25) | 19.7 | 19.6 |

Sensitivity at 10 A in (h10 / h15 / h25): 90 C limit 8.2/13.8/17.3; AC 1.6 and 2.5: 12.0/14.3/17.5; part heat x2
0/0/16.2; all four bus and switch paths doubled 17.5/21.5/27.1.

- **Limit: tank <= 15 A rms with about 1 m/s air, <= 19 A with 3-5 m/s.** Do not run closed or in still air.
- **The input cap does not bound tank current.** For an assumed 4.9 ohm reference pan, 10 A in (1,140 W) is about 15 A
  tank; a 2.35 ohm pan would draw about 22 A. Measure tank current and enforce the limit.
- **1,440 W:** above J1's rating. Thermally it needs about 17 A tank for the reference pan, so at least 2-3 m/s.
- 28 A is not supportable. Doubling the four heavy paths still gives under 28 A; about 80 % loss removal (straps) does.
- Thermocouples (board x,y mm), pass <= 105 C: `sw_a` at (73,7) and (85,22); `hv_ret` (80,32); `rect_p` (98,27);
  R5 (38,12); C38 (52,28) pass <= 100 C; C126 (65,37); U3 pass <= 83 C; J2/J5, J13/J14, L1, F1 clips.

## 5. Regulators (MIC5233, 235 K/W, TJ 125 C)

| Part | Worst VIN / load | Rise | Board limit | Modelled board |
|---|---|---|---|---|
| U3 | 15.5 V / 13.75 mA | 35 K | 90 C | 77 C (10 A, 15 A tank, h15); 87 C (12.6 A, 17 A, h15) |
| U3, U16 short | 17.4 V / 13.75 mA | 42 K | 83 C | as above |
| U37-U39 | 17.4 V / 2.9 mA | 10 K | 115 C | 52 to 71 C (U37) |

## 6. U26 (TPS7A47)

The sheet requires >= 1 uF in and >= 10 uF out and "as near as practical"; **it gives no distance**. Routed copper:
input 17.5 mm (27 mohm), outputs 29-34 mm (24-35 mohm). Probably stable, not proven. Bench pass: no sustained
oscillation and < 50 mVpp at the U26 pins (my criterion) with a gate-drive load step. Rework if not: 10 uF from pins
3 to 4 and from pins 15/16 to the nearest `n_ls` copper.

## 7. U1/U2 (no INx or DIS filters)

INA/INB run 95-118 mm from U62-U65; DIS is 7-8 mm from U22/U23. UCC21550: VIH <= 2.3 V, VIL >= 0.8 V, rejects pulses
under 5 ns, and both inputs high forces both outputs low. Probe U1.1, U1.2, U1.5 (and U2) to pin 4 with a ground
spring: pass = low state spikes < 0.8 V and high state > 2.3 V, or excursions under 4 ns. If it fails: 47-100 pF C0G
pin 1 to 4 and pin 2 to 4; 1 nF pin 5 to 4.

## 8. Mechanical

- Heights: C5/C6 45 mm (42 x 30 body), L1 about 41 (footprint note), RV1 <= 28, PS1/PS2 24, J1 18.
- Tight gaps (courtyard or body): F1-C1 about 1 mm, C5-C6 about 1 mm, J1-RV1 about 2.7 mm, FET-FET about 2 mm.
- Mounting holes: **H2-H7 nylon screws, washers and standoffs**. At H6 live `sw_b` copper on B.Cu is 0.5 mm outside a
  7 mm washer, under mask only; inner live copper is 1.2 to 1.9 mm from the hole wall at H4/H6. H1 is clear.
- Heatsink: live copper reaches 0.6 mm from the top edge, under mask only. Keep the sink off the board (my
  recommendation: 4 mm above it, or an insulating film). Q2/Q5 tabs are `bus_p`, Q3 `sw_a`, Q6 `sw_b`: separate
  insulation and shoulder bushes, never bare on a common sink. BR1's face sits 0.47 mm behind the FET tab plane: shim
  it or use its own sink (torque <= 5 in-lb).
- Not checked: J1 wire-entry direction, F1 clip height, J13/J14 lands, RV1 lead forming.

## Fault note for bring-up

F1 clearing I2t (2,248 A2s) exceeds BR1 (510 A2s). If that full value passed, the 2.64 mm line neck would reach about
750 C (adiabatic bound). Melting I2t (200) gives about 73 C. Use a current-limited isolated DC feed for first power.
