# Bench 1 bring-up procedure

**Paper only: nothing here has been run on hardware.** If a reading disagrees, stop. Do not adjust the expected value. This file is generated; edit `procedure.tmpl.md` or `doc.rs`, then `sh check.sh --write`.

At the bench with it: [signatures.md](signatures.md) (the status signals at every step) and [taps.tsv](taps.tsv) (where each pad is).

## What blocks what

| Board | PCB SHA-256 `523c889b…` (`board.conf`). Pad positions: [taps.tsv](taps.tsv) |
|---|---|
| Release | **HOLD candidate**: not released or ordered, none built (`../copper/README.md`) |
| L1 | L1 holes fit the part (19.5 mm between rows) |
| Stages 4-5 | **Do not run yet.** The precharge (`../precharge/INTERFACE.md`) is paper and simulation only: build, review and authorise it first |
| U71 | Stages 4-5 need it fitted; no confirmed stock on 2026-12-21 (`../sourcing/README.md`) |
| Above 10 A RMS input | **Locked.** Stage 6 |

Stages 0-2 also need a command box and PWM source (below). Stage 3 needs stage 2 passed, plus coil, barrier, pan, guard and the DC supply.

## Safety rules for every powered stage

1. **Never touch pan, coil, water or thermocouple while J1 or the bus supply is live.** Keep hands outside the guard.
2. **Continuous attendance.** Nobody leaves a powered setup, including during long holds.
3. **A second person** is in the room, has been shown where the disconnect is and how D&L works, and does not touch the casualty before the disconnect is open.
4. **One reachable lockable two-pole disconnect** kills J1 and the bus supply together. **Neutral is never switched on this board:** opening K1/K2 or a one-pole switch leaves mains on parts of it.
5. Eye protection. A CO2 or dry-powder extinguisher rated for electrical fires within reach. Dry hands, dry floor. No drink or loose liquid on the bench; the only water is in the pan, inside the guard, filled with everything dead.
6. A GFCI gives no protection downstream of an isolation transformer. **Neither a GFCI nor a transformer protects against touching line and neutral, or bus plus and bus minus, together.** Press the GFCI test button before each powered session. Do not defeat a GFCI that trips: stop and find out why.
7. Fit, move or remove any clip, link, wire or thermocouple only after **D&L**. Meter clips on the hot side are attached dead and read without touching.
8. **Never short TP5 to TP25 or any other two points with a tool.** Use the listed resistors.
9. **Probes.** `selv_gnd` (TP56, J4.2) is tied to PE by R38: an earthed scope ground may go there and nowhere else. TP25, TP22, TP2, TP8, TP10, J10, TP28, TP30 and J12.5 take **differential probes or a battery meter only**.
10. PE to J6 and to the heatsink before anything else. No Variac on J1.

### Supply to J1, by stage

| Stage | J1 fed from, in this order | Bus | Why |
|---|---|---|---|
| 0-1 | unplugged | none | Nothing on mains |
| 2 | GFCI outlet → **lockable two-pole disconnect** → isolation transformer (≥100 VA) → J1 | dead, links open | Hands work near the setup. One contact with a J1-side conductor passes only Y-capacitor current |
| 3 | same; the bus supply is fed from the same disconnect | floating DC supply | Same; the hot side stays off earth |
| 4-5 | GFCI cord set → disconnect → J1. **No transformer** (`../precharge/INTERFACE.md`) | rectified from J1 | R1 has no thermal cutoff: an element-to-case fault is cleared only by the GFCI, which a transformer would blind. Nothing is touched while powered: guard closed. The GFCI may trip on switching leakage (`estimates.md`): stop, and take it back to the precharge design |

At stages 2-3 the secondary must not be bonded to earth (measure each output to PE: open) while PE itself passes through.

### Discharge and lockout (**D&L**)

1. PWM off, all commands low.
2. **Open the two-pole disconnect, lock it and keep the key.** Bus supply off; take its leads off J8/J10.
3. Wait **60 s**. Bus bleed 254.4 kΩ (τ 4.7 s; 286 V to 5 V in 19 s, 45 s if R3/R4 are open). Tank τ 0.94 s.
4. Prove the meter on a known source. Read **J8-J10, J5-TP30, J1.1-J1.2: each under 5 V**. Prove the meter again. Only then touch.

## Coil, pan and heatsink: barriers, bonds, insulation tests

The coil and tank swing with the mains. The pan is separated from the coil only by the barrier, and is bonded so that a failed barrier cannot leave it live. The FET tabs are live and only the insulators separate them from the sink.

| Item | Requirement |
|---|---|
| Coil to pan | Unbroken glass-ceramic plate, **≥4 mm**, reaching **≥25 mm** beyond the winding on every side (chosen). Coil on an insulating base; leads sleeved and clamped; J2 and J5 covered |
| Guard | Closed insulating cover (or earthed mesh) over board, coil and pan whenever J1 or the bus supply is live. Leads leave through fixed holes. No hand openings |
| Pan to PE | One 2.5 mm² wire bolted to the handle or rim, **≥50 mm outside the winding**, not crossing the coil, **one connection only**. Pan to J6 < 0.1 Ω |
| Heatsink to PE | 2.5 mm² green/yellow with ring lug and lock washer. Sink to J6 < 0.1 Ω |
| Coil test, every session | Coil off J2 and J5, ends joined. **1000 V DC** insulation tester, coil to pan and coil to PE: **≥100 MΩ**. Working peak to PE can reach 636 V |
| Sink test, every session | Links and contactor wires off; J2, J5, J7, J8, J9, J10 joined. **500 V DC**, joined terminals to sink: **≥100 MΩ**. Worst tab voltage about 286 V. The tester discharges; then read 0 V |

Do the insulation tests with everything dead and discharged, before the first connection of the day and again after any change to coil, barrier or insulators. **Never put the insulation tester across the board** (only joined terminals to earth). Any reading below the limit: do not power.

## Command box and PWM source (designed in `../box` and `../pwm`, not built)

| Signal | Pins | Box part |
|---|---|---|
| 3.3 V supply + / − | J4.3 / J4.2, J4.4, J4.15 | Bench supply; box switches take 3.3 V from this node |
| PWM_HA, LA, HB, LB | J4.5, J4.6, J4.7, J4.8 | PWM source, with **one switch forcing all four low together** |
| PERMIT; WINDOW | J4.9; J11.1 | Toggles |
| HOLD_A, FIRE_A, HOLD_B, FIRE_B | J11.3, J11.4, J11.5, J11.6 | Toggles |
| FIELD_24 + / − | J12.4 / J12.5 | Floating supply; no bond to `selv_gnd` |
| K1 coil / mirror | J12.1-J12.2 / J12.1-J12.3 | Per `../../benchio/harness.tsv` |
| K2 coil / mirror | J12.6-J12.7 / J12.6-J12.8 | Each coil lamp: LED, resistor **and series diode** across the coil |

All inputs have pull-downs, so an open toggle is off. Status display: logic analyser (ground TP56) on TP49, TP50, TP17, TP18, TP19, TP54, J4.1, J11.8, J11.9, J11.10, J11.11; a coil lamp across each coil; TP7 (hot side) to TP25 by battery meter. **Read all the signals at every step** against `signatures.md`: the fault coverage in README.md assumes it.

### Commands

- **ARM** (bus dead or on the bench DC supply, **never on mains**): all commands low → WINDOW, HOLD_A, HOLD_B high → PERMIT low→high → FIRE_A, FIRE_B low→high. Signatures: READY, READY, PERMITTED, RUN.
- **STOP:** (1) all PWM low together; (2) **wait at least 150 µs**; (3) PERMIT low; (4) WINDOW low; (5) HOLD_A, HOLD_B, FIRE_A, FIRE_B low; (6) J11.9 and J11.10 low within 100 ms.
- **Never drop PERMIT or WINDOW while PWM runs** (it sets the CT latch). Last simulated current above the latch threshold: 99.3 µs; ideal diode conduction ends 107.3 µs. A shorted coil or bridge can ring for milliseconds: the latch then sets, as it should.
- **Fault stop:** drop PERMIT, PWM and HOLD at once. Never delay an emergency inhibit.

### Restart and latches

| Event | The board | To restart |
|---|---|---|
| OCP, OVP, HOT5, CT overcurrent, bias fault, FIELD_24 low | disarms and drops both contactors; holds nothing else | Find the cause; ARM |
| CT latch (TP54 low) | the same, and refuses to re-arm | Find the cause; commands low; 3.3 V supply off 2 s, on; TP54 high; ARM |
| 3.3 V dip below 2.93 V | disarms **and erases the CT latch** | Treat as a CT latch fault |
| Mains dip or loss | bias monitors and contactors drop | STOP, D&L |

The external box latches these itself (own power, powers up tripped, manual reset; while latched PERMIT, HOLD, FIRE low and PWM off):

| Signal | Latch when |
|---|---|
| J4.10 BUS_FAULT | any rising edge |
| J11.9, J11.10 mirrors | a commanded-in contactor still reads open 150 ms after FIRE, or opens |
| J4.1 BIAS_GOOD | falls while armed with PERMIT and WINDOW high |
| J11.8 CT_ACTIVE | high more than 150 µs after PWM stopped |
| J4.3 (3.3 V) | below the box's own supervisor, threshold above **2.989 V** (for example a 3.08 V part, 3.02 V minimum) |
| FIELD_24, mains | lost or out of range |

`../box/README.md` describes that box: trip points, wiring and trip test. Before stage 1, box P6.8 must read below 0.6 V (reason there). Mode plug: TEST in stages 1-2, BENCH in stage 3, the K3 harness in stages 4-5. Run its trip test before each stage from 3 on. After any box trip: toggles off, RESET, then ARM.

**Until that box is built and tested:** scope on J4.3 in single-shot, falling **3.05 V**, every powered session. If it fired and you did not cycle the supply, treat the CT latch as set.

## Stage 0: unpowered

Nothing connected.

| Check | Expect |
|---|---|
| F1 cartridge | **KLDR015** (stages 4-5); 5 A or less Class CC time-delay for stages 2-3. The archived inventory lists KLDR025 |
| R10, R12, R18, R20 | CRCW12063R90FKEAHP (`Candidate-BOM.csv`) or the sourcing folder's alternate, **not** the 0.25 W part in the older inventory |
| L1, Q2, Q3, Q5, Q6, J1, J12, U70, PS1, PS2 | each went into its holes **without force** (record at assembly). If one needs force, stop: do not ream or bend |
| U70 orientation (it also fits reversed) | pin 1 on the silk mark at board (161.0, 148.0); module pin 1 matches |
| RV1 | leads hand-formed to 7.5 mm in line, disc seal not stressed; body clear of the J1 wire entry (`assembly/Assembly-notes.md`) |
| U71 fitted? | record it |
| J6.1 to the cord's earth pin; J6.1 to TP56 | < 0.1 Ω; < 1 Ω |
| J1.1 to J14.1 (F1 and L1 fitted); J1.2 to BR1 pin 3 | < 1 Ω each |
| J1.1, J1.2 to J6.1, to TP22, to J12.5 | > 10 MΩ (meter check, not a hipot test) |
| TP22 to TP56; J12.5 to TP56 | > 10 MΩ |
| J8 (red) to J10, links open | 254.4 kΩ ±5 % |
| J5 to TP30 | 1.88 MΩ ±5 % |
| J7 to J8; J9 to J10, links open | > 10 MΩ |
| TP25 to TP22; TP25 to J10 | < 1 Ω (R5 sense pads soldered) |
| Each FET tab and BR1 face to the sink | > 10 MΩ; then the sink test above |
| Nylon screws, washers (7 mm or smaller), standoffs | at H2-H7 (live copper is 0.5 mm outside a 7 mm washer at H6, under mask only) |
| Heatsink gap to the board edge | 4 mm or more, or insulating film between (live copper is 0.6 mm from the top edge) |
| FET and BR1 mounting | separate insulator and shoulder bush on every FET tab; BR1 shimmed (its face is 0.47 mm behind the tabs) or on its own sink |
| L1 support; J3 plug beside PS2 | choke held mechanically, solder filled on 4 pins; plug seats without touching PS2 |

These single faults change no powered reading (`undetected.tsv`). Probe the pin **lead**, not the pad:

| Fault | Measure | Good |
|---|---|---|
| U54.7 open | U54 pin 7 lead to TP13 | < 1 Ω |
| U75.7 open | U75 pin 7 lead to TP13 | < 1 Ω |
| U76.7 open | U76 pin 7 lead to TP13 | < 1 Ω |
| U83.1 open | U83 pin 1 lead to U82 pin 4 | < 1 Ω |
| U83.2 open | U83 pin 2 lead to U82 pin 4 | < 1 Ω |
| U87 bridge 1-2 | U87 pin 1 to pin 2 | > 100 Ω |
| U88.1 open | U88 pin 1 lead to TP49 | < 1 Ω |
| U88.3 open | U88 pin 3 lead to TP50 | < 1 Ω |
| U89.7 open | U89 pin 7 lead to TP13 | < 1 Ω |
| R8 open | TP13 (red) to U22 pin 1 | 330 Ω ±3 % |
| R16 open | TP13 (red) to U23 pin 1 | 330 Ω ±3 % |
| R188 open | TP13 (red) to U82 pin 4 | 10 kΩ ±3 % |

**Stop:** any mismatch. **Exit:** all pass.

## Stage 1: 3.3 V and FIELD_24 only

J1 unplugged. Coils wired. No power wires on K1/K2, no coil on J2/J5.

| Supply | Setting | Current limit | Expect |
|---|---|---|---|
| 3.3 V on J4.3 | 3.30 ±0.02 V | 200 mA (chosen) | record it |
| FIELD_24 on J12.4 / J12.5 | 24.0 ±0.1 V | 0.5 A | ≤ 40 mA |

| Step | Do | Signature |
|---|---|---|
| S1.1 | both supplies on, all commands low | HOT-OFF |
| S1.2 | WINDOW, HOLD_A, HOLD_B high; PERMIT, FIRE_A, FIRE_B low→high | HOT-OFF: **nothing may change** |

**Stop:** a supply in current limit, any coil pulls in, DIS goes low. **After:** commands off, both supplies off.

## Stage 2: J1 powered through the transformer, bus links open

### Setup (all supplies off, D&L done)

1. Links J7-J8 and J9-J10 **removed**.
2. Contactor power wires **off**: at the J14 and J13 studs, and the K1-K2 link. Insulate both studs. With the precharge harness fitted this also keeps K4, and so K3, unpowered.
3. Coil **off** J2 and J5.
4. J3 and its thermal cut-out fitted (PS2 is fed through it).
5. Pigtails: fine wire on the two pads of every row in the trip table, each pair to its own toggle and resistors in an insulated box. **One toggle closed at a time.**
6. Fixed insulating shield over J1, F1, L1, J3, J7, J9, J13, J14, PS1, PS2. **They are at mains potential with J1 powered.**
7. Every meter point of this stage is wired to terminals on the same box, so nothing on the board is touched while powered.

Current limits: 3.3 V **200 mA**, FIELD_24 **0.5 A** (about 230 mA with both coils in; stop above 0.3 A). J1: F1 only. Order: PE, J1 on, 3.3 V, FIELD_24; reverse to power down.

### S2.0 supplies and references

| S2.0 read | Expect |
|---|---|
| TP12 − TP56 (PS1) | 14.70 to 15.30 V |
| TP4 − TP2 (PS2) | 23.50 to 24.50 V |
| TP3 − TP2 (U26) | 16.57 to 17.43 V |
| TP22 − TP2, TP28 − TP8, TP30 − TP10 (negative rails) | 1.95 to 2.07 V |
| TP9 − TP8, TP11 − TP10 | 16.66 to 17.16 V |
| TP6 − TP25 (hot 5 V) | 4.90 to 5.10 V |
| C136.1 − TP8 (U38 5 V), C140.1 − TP10 (U39 5 V) | 4.90 to 5.10 V |
| TP5 OCP_NODE − TP25 | 1.250 ±0.004 V |
| R32.1 REF25 − TP25 | 2.500 ±0.006 V |
| R35.1 OCP_THRESH − TP25 | 1.204 ±0.004 V |
| R37.1 OVP_THRESH − TP25 | 2.333 ±0.006 V |
| R30.1 VSENSE_IN − TP25 | 0.000 ±0.004 V |
| R49.1 HOT5_SENSE − TP25 | 0.435 ±0.009 V |
| TP20 CT_MON | 1.650 ±0.040 V |
| TP5 − R35.1 | 42.5 to 50 mV |

Signature: READY. **Stop** on any reading outside its band.

### S2.1 to S2.7: interlocks, gates, release

| Step | Do | Signature |
|---|---|---|
| S2.1a | PWM_HA, WINDOW high | READY |
| S2.1 | PERMIT low→high | READY |
| S2.2a | PWM_HA, WINDOW, PERMIT low | READY |
| S2.2 | PERMIT low→high | READY |
| S2.3 | ARM | READY, READY, PERMITTED, RUN |
| S2.4ha | PWM_HA high | RUN; TP14 high; Q2 gate on, the other three off |
| S2.4la | PWM_HA low; PWM_LA high | RUN; TP15 high; Q3 gate on, the other three off |
| S2.4hb | PWM_LA low; PWM_HB high | RUN; TP16 high; Q5 gate on, the other three off |
| S2.4lb | PWM_HB low; PWM_LB high | RUN; TP48 high; Q6 gate on, the other three off |
| S2.5 | PWM_LB, WINDOW low | GATES-OFF |
| S2.5b | WINDOW high | GATES-OFF |
| S2.6a | HOLD_A low | B-ONLY |
| S2.6b | HOLD_A high | B-ONLY |
| S2.6c | HOLD_B low | READY |
| S2.7.a | PERMIT, FIRE_A, FIRE_B low; HOLD_B high | READY |
| S2.7.b | FIRE_A, FIRE_B low→high | GATES-OFF |
| S2.7.c | PERMIT low→high | RUN |

Gate voltage (meter, FET pin 1 to): Q2→TP28, Q3→TP22, Q5→TP30, Q6→TP22. **On: +14.5 to +15.5 V. Off: −2.07 to −1.95 V.** S2.7 is the start order used on mains.

### S2.OCP to S2.HB_SOV: sensor-to-DIS trips

For each row: (1) ARM, close the **no-trip** resistor: stays RUN; open it. (2) ARM, close the **trip** resistor: the row's signature; open it. (3) With toggles still held: READY, and it stays.

| Test | From | To | No-trip | Trip | Trip signature |
|---|---|---|---|---|---|
| S2.OCP | TP5.1 | TP25.1 | 220 kΩ | 100 kΩ | BUS-TRIP |
| S2.OVP | TP6.1 | R30.1 | 22 kΩ | 15 kΩ | BUS-TRIP |
| S2.HOT5 | R49.1 | TP25.1 | 470 kΩ | 47 kΩ | BUS-TRIP |
| S2.LS_UV | R82.1 | TP2.1 | 100 kΩ | 10 kΩ | BIAS-TRIP |
| S2.LS_OV | R79.1 | R84.1 | 220 kΩ | 22 kΩ | BIAS-TRIP |
| S2.LS_SUV | R86.1 | TP2.1 | 1 MΩ | 100 kΩ | BIAS-TRIP |
| S2.LS_SOV | R79.1 | R88.1 | 680 kΩ | 68 kΩ | BIAS-TRIP |
| S2.HA_UV | R100.1 | TP8.1 | 100 kΩ | 10 kΩ | BIAS-TRIP |
| S2.HA_OV | R97.1 | R102.1 | 220 kΩ | 22 kΩ | BIAS-TRIP |
| S2.HA_SUV | R104.1 | TP8.1 | 1 MΩ | 100 kΩ | BIAS-TRIP |
| S2.HA_SOV | R97.1 | R106.1 | 680 kΩ | 68 kΩ | BIAS-TRIP |
| S2.HB_UV | R115.1 | TP10.1 | 100 kΩ | 10 kΩ | BIAS-TRIP |
| S2.HB_OV | R112.1 | R117.1 | 220 kΩ | 22 kΩ | BIAS-TRIP |
| S2.HB_SUV | R119.1 | TP10.1 | 1 MΩ | 100 kΩ | BIAS-TRIP |
| S2.HB_SOV | R112.1 | R121.1 | 680 kΩ | 68 kΩ | BIAS-TRIP |

1 % resistors. **Stop** if a trip resistor does not trip or a no-trip resistor does. **Never try a smaller value.**

### S2.CTP, S2.CTN, S2.FLD, S2.DIP

J4.14 supply: floating, **current limit 5 mA**, through a toggle.

| Step | Do | Signature |
|---|---|---|
| S2.CTPn | ARM; J4.14 supply **+ to J4.14**, − to TP56, 3.0 V, toggle closed | RUN; TP20 2.99 V |
| S2.CTP | ARM; J4.14 supply **+ to J4.14**, − to TP56, 4.0 V, toggle closed. Then: open the J4.14 toggle | CT-OC; then READY |
| S2.CTNn | ARM; J4.14 supply **+ to J4.14**, − to TP56, 0.3 V, toggle closed | RUN; TP20 0.31 V |
| S2.CTN | ARM; J4.14 supply reversed: **− to J4.14**, + to TP56, 0.8 V, toggle closed. Then: open the J4.14 toggle | CT-OC; then READY |
| S2.FLDn | ARM; FIELD_24 to 22.8 V | RUN |
| S2.FLD | ARM; FIELD_24 to 19.0 V. Then: FIELD_24 to 24.0 V | READY; then READY |
| S2.DIP | ARM; 3.3 V supply to 2.70 V. Then: 3.3 V supply to 3.30 V | READY; then READY |

These drive the CT comparators through R47; they do not test T1, R39 or R42 (stage 3 does).

### S2.KEL: the shunt's sense connections

All commands low. Floating bench supply **+ J10, − J2**, 3 V and **5.0 A** limits, output on for at most 20 s. Current path: J10 → R5 → Q3 body diode → T1 → J2.

TP5 − TP25 must **rise 2.5 ±1.0 mV** from its output-off value. Falls: sense pads swapped. No change: open or bridged. Either way **stop**. Then supply off, 3.3 V off 2 s and on: READY.

### S2.LATP, S2.LATN: the CT latch

Pigtails at R193.2, TP13 (3.3 V) and TP33. Run P in full, then N.

Each run starts with 3.3 V off 2 s, on, commands low: READY.

| Step | Do | Signature |
|---|---|---|
| S2.LATPn.a | ARM; close **47 kΩ** between TP13.1 and R193.2; PERMIT low | GATES-OFF |
| S2.LATP.a | ARM; close **10 kΩ** between TP13.1 and R193.2 | RUN+CT |
| S2.LATP.b | PERMIT low | LATCHED+CT |
| S2.LATP.c | open the resistor | LATCHED |
| S2.LATPx | ARM | LATCHED at every sub-step |

**S2.LATN:** the same with the resistors between R193.2 and TP33.1.

**S2.ERASE:** with the latch set, 3.3 V supply to 2.70 V and back to 3.30 V: TP54 high again, READY. This is the known defect, seen on purpose.

### S2.DT, S2.RIP, S2.REL (timing and heat; not in the model)

| Step | Do | Pass | Stop |
|---|---|---|---|
| S2.DT | PWM_HA and PWM_LA exact complements, **no dead time**, 60 kHz; ARM with PWM off, then enable. Differential probes on Q2 and Q3 gate-source. Repeat for HB/LB on Q5, Q6. STOP | 400 to 490 ns between one gate falling through 6 V and the other rising through it | under 350 ns, or both above 6 V |
| S2.RIP | all four PWM at 60 kHz (HA with LB, LA with HB, ≥500 ns source dead time), 30 min | TP9−TP8, TP11−TP10 ≤ 170 mV p-p (chosen); U26 pins < 50 mV p-p, no oscillation; U38/U39 rails alike | above 300 mV p-p |
| S2.RIP 5 V | same run: U38 and U39 outputs, C136.1 − TP8 and C140.1 − TP10 (C108 moved away from U39's input) | 4.90 to 5.10 V, < 50 mV p-p (chosen), no oscillation | outside, or oscillation |
| S2.RIP temps | at the end | U3 ≤ 83 °C and ≤ 40 K over local air; U26, U41, U42 ≤ 100 °C; air at PS1/PS2 ≤ 50 °C | any limit |
| S2.REL | K1 power pole (mains off it) with its own 24 V and 2.4 kΩ; differential probes on J12.2-J12.5 and across the resistor; ARM; HOLD_A low; five times. Repeat for K2 | opens ≤ 40 ms after the coil pin rises (report over 30 ms) | longer |

### Leaving stage 2

STOP, D&L. **Remove every pigtail**, inspect each pad under magnification, redo S2.0 and one ARM. No pigtail may remain on the board when a bus voltage is applied.

## Stage 3: isolated DC on the bus

### Setup (D&L)

Links J7-J8, J9-J10 stay **open**. Contactor power wires stay off. Coil between J2 and J5 under the barrier plate, pan bonded to PE, guard closed, insulation tests done. Fan on the board. Thermocouples fitted (table below). J1, 3.3 V and FIELD_24 as in stage 2. Isolated current probe on a coil lead. A reversed bus supply conducts through the MOSFET body diodes: check polarity dead.

| Step | Supply / limit | Do | Expect |
|---|---|---|---|
| S3.BUS | 48.0 V / 100 mA | commands low; floating bus supply **+ J8, − J10**, 48.0 V | R30.1 − TP25 **0.400 ±0.006 V**; J4.11 − J4.12 **0.400 ±0.010 V**; J11.11 high; TP18 low |
| S3.f0 | 12 V / 0.5 A, then 48 V / 4 A | ARM; bursts of 20 cycles at 60 kHz, PWM off together, PERMIT held; f0 from TP20 | 30 to 39 kHz with the studied pans, about 26 kHz with none |
| S3.CTG+ / S3.CTG- | 48 V / 4 A, pan | run at 60 kHz, then lower until the current probe shows 10 A peak; **never below 1.15 × f0** | TP20 swings 1.50 to 1.80 V (±5 %); at 60 kHz expect 4 to 9 A peak |
| S3.RING | same | stop the PWM only (PERMIT held); trigger on the last edge; ten times each: pan; no pan (60 kHz only); pan raised 5 mm on insulating blocks | TP20 within ±44 mV of 1.65 V after **≤ 100 µs**; **stop over 120 µs** |
| S3.STOP | same | ten STOPs from 10 A | READY at the end; TP54 stays high |
| S3.LATP / S3.LATN | same | from 10 A, **PERMIT low** while PWM runs (wrong on purpose), then PWM off; cycle 3.3 V; five times | LATCHED+CT then LATCHED every time |
| S3.PAN | same | bursts at 60 kHz: no pan, each pan, aluminium, raised 5 and 20 mm; three each | pan and no-pan differ by more than the repeat scatter (threshold is firmware's) |

**S3.SW, before any higher voltage** (48 V, 10 A; probes and ground springs fitted dead):

| Measure | Pass |
|---|---|
| each FET gate-source, ringing included | −10 to +19 V |
| each FET drain-source as its gate crosses 4 V at turn-on | below 20 V (needs about 8 A at the switching instant) |
| U1, U2 pins 1, 2, 5 to pin 4 | low < 0.8 V, high > 2.3 V, or excursion < 4 ns |
| C12, C13, C19, C20 | case rise ≤ 20 K; peak ≤ 500 V |

With no pan never go below 60 kHz. **Stop** if TP20 leaves 1.65 ±0.32 V (21 A peak), a supply limits, or a temperature limit is reached.

**S3.HV** (optional, hazardous; U71 fitted, guard closed): S3.BUS, then S3.RING bursts, pan on, from a floating **170 V, 2 A** supply. R30.1 and J4.11 − J4.12 1.417 ±0.02 V.

**After:** STOP, D&L.

## Stage 4: first mains start

**DEPENDENCY. Do not run** until the precharge of `../precharge/INTERFACE.md` is built as drawn, reviewed, and power is separately authorised. Entry: stages 0-3 passed; no pigtails; U71 fitted; guard closed; insulation tests done; all meters and probes placed dead. **Never use ARM here: it raises PERMIT before the contactors close.**

| Step | Do | Expect | Stop if |
|---|---|---|---|
| S4.0 | D&L; every row of INTERFACE.md "Unpowered checks"; then links J7-J8, J9-J10 and the power wiring | as tabled there (R1 680 Ω; K3 released, 1/L1 to 2/T1: **646 to 714 Ω**) | any row fails |
| S4.1 | GFCI test button; J1 on, controls on, commands low; **measure the line at J1** | GFCI trips and resets; J4.11 − J4.12 < 0.05 V; H1 off; READY | line below 110 V, or bus voltage with contactors open |
| S4.2 | WINDOW, HOLD_A, HOLD_B high → FIRE_A, FIRE_B low→high. **PERMIT and PWM stay low** | GATES-OFF; J11.11 high; K3 closes and H1 lights 68 to 101 ms after the second contactor (limits 55 to 150 ms); after 0.5 s the table below; line current peak ≤ 60 A | **H1 dark 0.5 s after the second contactor: HOLD low, D&L, never PWM.** Same for BUS_FAULT or bus outside the table |
| S4.3 | HOLD low, then FIRE low | J11.9, J11.10 low within 100 ms; J4.11 − J4.12 under 0.042 V within 30 s | a mirror stays high |
| S4.4 | INTERFACE.md "Powered checks" (K2-to-K3 time and bus peak, 20 starts each; both K4 fault rows) | bus peak ≤ 1.41 × line + 35 V; the rest as tabled there | any row fails |

Start only with **at least 110 V RMS measured** at J1: K3 is sure to close only from 106 V. K3 voltages and peaks are the precharge folder's simulation ("early" is the 55 ms limit):

| Line at J1 | Bus when K3 makes, lowest (early / normal) | Start peak, highest (early / normal) | Bus 0.5 s after | **J4.11 − J4.12 after** |
|---|---|---|---|---|
| 110 V | not simulated | not simulated | 155 V | **1.25 to 1.31 V** |
| 120 V | 124 / 133 V | 198 / 192 V | 168 V | **1.36 to 1.42 V** |
| 132 V | 137 / 146 V | 218 / 212 V | 185 V | **1.50 to 1.56 V** |

FIELD_24 for stages 4-5: a floating supply rated at least 24 W, 1 A, current limit **0.6 A**. K3 and H1 are now on it: about 0.35 A with everything pulled in, at most 0.44 A. Stop above 0.5 A. The 0.3 A stop of stage 2 does not apply here.

Leave with STOP, D&L. **If F1 ever blows, treat BR1 as destroyed** (fuse I²t 2,248 A²s against BR1's 510 A²s): replace it and find the short first.

## Stage 5: loaded steps

**Blocked with stage 4.** Two limits apply, input current and tank current; **the first one reached ends the step**. The input limit is a true-RMS meter reading, not a power figure.

Setup (D&L): as left by stage 4, plus the coil on J2 and J5, a pan **with water, never dry**, on the barrier and bonded, guard closed, thermocouples, a fan, the current probe on a coil lead.

- **Tank current ≤ 15 A RMS** (≤ 19 A only with 3 to 5 m/s of air). The input limit does not bound it. Current probe, scope RMS over ≥100 ms; also stop if TP20 leaves 1.65 ±0.45 V (30 A crest).
- **Air ≥ 1 m/s** measured at the board before power. Never closed up without forced air, never in still air. Fan stops: STOP.
- **Start order every time:** line at least 110 V, S4.2, then **wait ≥ 0.5 s with H1 lit** and the bus in band, then PERMIT low→high, then PWM. H1 dark at 0.5 s: HOLD low, D&L, never PWM. The board does not check H1.
- Start at 60 kHz, lower to the current, stay above 1.15 × f0. Repeat S3.RING once per step. Record ripple and U3 rise again (retires them with R5/HV_RET heating).

| Step | Input RMS (true-RMS meter on the line) | Hold |
|---|---|---|
| S5.1 | 2.5 A | ≥15 min, until no spot moves 1 K in 5 min |
| S5.2 | 5 A | ≥15 min, until no spot moves 1 K in 5 min |
| S5.3 | 7.5 A | ≥15 min, until no spot moves 1 K in 5 min |
| S5.4 | 9.5 A | ≥15 min, until no spot moves 1 K in 5 min |

**Stop:** input over **10.0 A**; tank over its limit; a temperature limit; contactor drop or BUS_FAULT; fan stop; smoke, smell or arcing. Then D&L and find the cause. F1 does not hold the input limit.

### Thermocouples

Fit dead, on moulded bodies or insulated surfaces, with polyimide tape. Many spots sit at mains or bus potential: **battery thermometer connected to nothing else and not handled while powered**, or a thermal camera.

| Spot (board x, y mm) | Limit °C |
|---|---|
| `sw_a` (73, 7), (85, 22); `hv_ret` (80, 32), branch x 75-78 y 34.2-35.0; `rect_p` (98, 27); C126 (65, 37) | 105 |
| R5 (38, 13) | 90 |
| C38 (54, 28) | 100 |
| L1 winding | 90 (chosen) |
| J2, J5, J13, J14, F1 clips | 100 (chosen) |
| C5, C6, C21-C23, C151, C152 case | 85 |
| BR1 case; Q2, Q3, Q5, Q6 body | 100 |
| R10, R12, R18, R20 | 110 |
| T1; U26, U41, U42 case | 100 (chosen) |
| U3 | 83 |
| air at PS1, PS2 | 50 |
| air at K1, K2 | 60 |
| coil, barrier plate, pan lug | 100 (chosen) |
| J1 clamp | rise ≤ 30 K over local air |

## Stage 6: locked

Above **10 A RMS** input needs both the owner's written decision and a J1 temperature-rise measurement at the intended current, held to equilibrium (under 1 K in 5 min): **rise ≤ 30 K over local air**, thermocouple fitted dead, read without touching. 1,440 W needs about 12.6 A at 120 V.
