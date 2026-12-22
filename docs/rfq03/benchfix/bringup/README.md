# Bring-up: P1-3, P1-4, stop sequence, 3.3 V latch erase

**Offline study, 2026-12-21. Nothing has been run on hardware.** Board: PCB SHA-256 `523c889b…` in `../copper/Temper-Bench1-Copper-Study-HOLD.zip`, a **HOLD candidate** (not released, ordered or built). Values: `Full-inventory.csv` in `../../benchparts/Temper-Bench1-Parts-HOLD.zip`, with part numbers overridden by the copper `Candidate-BOM.csv` (the netlist's own part names are wrong labels for several references).

| File | What it is |
|---|---|
| [PROCEDURE.md](PROCEDURE.md) | The staged procedure. **Generated: do not edit by hand** |
| [procedure.tmpl.md](procedure.tmpl.md), [doc.rs](doc.rs) | Its prose, and the generator for every table and value |
| [model.rs](model.rs) | Netlist-driven DC model: predicts each reading, injects each fault |
| [board.conf](board.conf) | Board SHA, archive members, copper hot spots. L1 fit, tap positions and coordinates follow from the PCB's pads |
| [check.sh](check.sh) | `sh check.sh` checks; `sh check.sh --write` regenerates |
| [signatures.md](signatures.md), [taps.tsv](taps.tsv) | Bench companions |
| [estimates.md](estimates.md) | Earth current, GFCI, bonding and coil voltage estimates |
| [faults.tsv](faults.tsv), [undetected.tsv](undetected.tsv), [necessity.tsv](necessity.tsv) | All 846 faults; the 12 no powered step sees; what each test group alone catches |
| [expected.tsv](expected.tsv), [injection-margins.tsv](injection-margins.tsv), [injections.md](injections.md), [summary.tsv](summary.tsv) | Readings, resistor margins, rows, counts |

## Results

| Item | Result |
|---|---|
| P1-3 shared failure at U51.4→U58.4 | **Confirmed in part.** OCP, OVP, HOT5 and CT *overcurrent* share it. The CT *latch* does not pass U51 (U88→U89→U84→U58/U73/U74). U51 4-5 also removes contactor drop on every bias fault |
| P1-3 "only U51/U58" | **Far wider.** 255 of 846 modelled single faults hide at least one trip |
| P1-3 TP5-TP25 short | **Corrected.** It asserts the trip, but proves little. Replaced by resistors plus a 5 A sense check |
| P1-4 isolated bus feed | **Confirmed by netlist**, with live terminals noted below. PS derating wording corrected |
| PERMIT stop sequence | PWM off, **≥150 µs**, then PERMIT **and WINDOW**, then HOLD. S3.STOP tests it |
| 3.3 V latch erase | **Not fixed; containment only**, by an external box that does not exist yet. Interim: scope single-shot on J4.3 |
| Pan and coil | 4 mm glass-ceramic barrier, closed guard, pan bonded to PE at one point, 1000 V coil test, no-touch rule. None of it built or sized by a standard |
| Heatsink | PE bond < 0.1 Ω, 500 V DC test of the joined hot terminals (T1 is 5000 Vrms by data sheet; other barriers not re-read) |
| Supply to J1 | Stages 2-3: GFCI, two-pole lockable disconnect, isolation transformer. Stages 4-5: GFCI and disconnect, **no transformer** |
| Mains start | At least 110 V RMS measured (K3 is sure only from 106 V). H1 dark 0.5 s after the second contactor: HOLD low, discharge, never PWM |
| Would the GFCI trip? | **Possibly, at stages 4-5**: several mA at the switching frequency near the L1/C3+C4 resonance (about 60 kHz). Not measured |

## Trip paths (netlist, `ref.pin`)

| Trip | Sensor to the common point |
|---|---|
| OCP (≈92.6 A nominal; 71-116 A with offsets, `../margins`) | R5.3 → R33 → `ocp_node` U6.3, against U6.4 → U6.1 → U8.1 → U8.4 → U9.4 → U9.13 → U13.1 → U13.4 `bus_fault` → U51.6 |
| OVP (≈280 V) | R26-R29 / R30 `vsense_in` U7.4, against U7.3 → U7.1 → U8.3 → as above |
| HOT5 low (≈4.54 V) | R48/R49 → U14.3 → U14.1 → U15.2 → U15.4 → U8.6 → as above |
| CT overcurrent (±70 A) | T1.3/4, R39 → R42 → U10.3, U11.4 → U10.1/U11.1 → U13.3/.6 → U13.4 → U51.6 |
| Bias faults (12 sensors) | divider → U29/30/31 → D14-16/Q7-9 → U32/33/34.4 → .13 → U25.1/.3/.6 → U25.4 → R126 → U40.2 → U40.4 `bias_bad` → **U22.2 and U23.2 directly to DIS**, and U51.1/.3 |
| FIELD_24 low | R185/R186 → U81 → U82 → U83.4 → U84.1 → U84.4 `start_ok` → U58.3, U73.3, U74.3 |
| 3.3 V low | U57.2 → U84.6 → as above |
| CT latch | R193 → U85/U86 → U87.4 → U88.6 (with both DIS high) → U88.4 → U89.6 → U89.5 → U84.3 → as above |

| From the common point | Path |
|---|---|
| To DIS | U51.4 `local_ok` → U58.1 → U58.4 `clear_n` → U54.6 → U54.5 `armed` → U55.1 → U55.4 → Q1.1/Q4.1 → Q1.3/Q4.3 (R8/R16 pull-up) → U22.1/U23.1 → .4 → U1.5/U2.5. Also U58.4 → U61.6 → U56.6 → U56.4 → PWM gates U62-U65 |
| To the contactors | U51.4 → U73.1/U74.1 → .4 → U75.6/U76.6 → .5 → U77/U78 → Q10.1/Q11.1 → J12.2/.7 → K1/K2 coil |

## Single faults that hide trips

The full list is `faults.tsv`. It covers adjacent-pin bridges within each package, stuck outputs, open logic inputs, open and shorted resistors on the trip chains, and shorted sense capacitors. The worst:

| Fault | Hides | Caught at |
|---|---|---|
| U51 4-5 bridge or U51.4 stuck high | DIS and contactor drop for OCP, OVP, HOT5, CT overcurrent; contactor drop for bias | S2.OCP |
| U58 4-5, U54.5 stuck high | DIS for OCP, OVP, HOT5, CT, FIELD_24, 3.3 V dip | S1.2 |
| U55 4-5, U56 1-2, U1/U2 4-5 (GND-DIS) | DIS for everything | S1.1 |
| U9.13 or U13.4 stuck low | OCP, OVP, HOT5 (and CT for U13) | S1.1 |
| U73 4-5 bridge | Contactor drop for every trip | S1.2 |
| R32 short, R33 open, R34 open, R5.3 open | OCP only | S2.0 meter readings |
| R5 pads 2-3 bridged | OCP only | **S2.KEL only** |
| Any of R26-R29 open | OVP only | **S3.BUS only** |
| R39 short, T1 pins 3-4 bridged, C42 short | CT | **Stage 3 only** (S3.CTG) |
| R193 open | CT latch | S2.LATPn |
| U1/U2 5-6 (DIS-DT) | Not a trip: removes dead time when enabled | S2.DT only (not modelled) |

Twelve faults change no powered reading: opened /PRE, inverter and latch inputs, the R8/R16/R188 pull-ups and a comparator-output bridge. Stage 0 checks each one; `check.sh` fails if the list changes or a check is missing.

## TP5-TP25

- `ocp_node` is (REF25 + R5 sense)/2 through R32/R33 (10 k each): 1.25 V, threshold 1.204 V.
- Shorting it to `ocp_kelvin_p` pulls it to 0: the comparator **asserts**. It does not mask. Current is REF25/10 k = 250 µA.
- Electrically mild, but both points are hot-side: only with the bus dead and isolated, never by hand.
- It passes with R33 open or the R5 sense pads bridged, says nothing about the threshold, and is meaningless unless armed first (DIS is already high).
- Replacement: read TP5, REF25 and threshold; 220 kΩ must not trip, 100 kΩ must (S2.OCP); 5 A reverse through R5 must move TP5 by +2.5 mV (S2.KEL).

## P1-4: links open, DC on J8(+) / J10(−)

| Question | Answer (netlist) |
|---|---|
| Is BR1 disconnected from the bus? | Yes. `rect_p` is only BR1.1 and J7; `rect_n` only BR1.4 and J9 |
| Polarity | J8 `bus_p`, J10 `hv_ret`. Reversed: the MOSFET body diodes conduct |
| On the bus | C5/C6, C38-C41 (18.4 µF), R3+R4 440 k, D3+D17, snubbers, dividers R26-R30 and R159-R164, MOSFET drains. No Y capacitors (C3/C4 are line to PE) |
| Back-feed to mains | None from the bus with both links open |
| Still live with J1 powered | J1, F1, L1, J3, J14, PS1, PS2, U36, and **J7, J9, J13** through BR1 from neutral |
| References | U4/U71 and the hot domain sit on `hv_ret`/`leg_ret` and float. `selv_gnd` is PE (R38, 0 Ω) |
| PS1/PS2 low line | 80-264 VAC, but output falls linearly from 100 % at 100 VAC to 80 % at 80 VAC (datasheet curves). Either way, no Variac ramp on J1 |

## What the tests cannot separate

| Pair | Why, and what covers the rest |
|---|---|
| Driver DIS pin from U62-U65 PWM gating | Both block PWM. A trip test reads TP49/TP50 and gate outputs, not the driver's internal response to DIS |
| Bias path through U22/U23 from the path through U51 | Both disable. The model separates them only by the contactors |
| J4.14 injection from T1, R39, R42 | Covered by S3.CTG (gain) |
| TP5 injection from R5 | S2.KEL, at 5 A only |
| OVP injection from R26-R29 | S3.BUS divider reading |
| `ct_post` injection from T1→R193 | S3.LAT |
| Real 92.6 A, 280 V, ±70 A | **Never exercised.** Thresholds are checked by resistor values and readings only |

## Limits of the model

DC steady state. No timing, noise, ringing, partial or resistive shorts, temperature, or shorts between neighbouring parts and tracks. An open R5 pad 2 is not modelled (stage 0 resistance check). Dead time and pulse widths are not modelled (S2.DT measures). Corners sweep the rails and a 1 % injection resistor; reference and comparator offsets are not swept. The smallest resistor margin is 1.19× (`injection-margins.tsv`).

## What check.sh covers, and what it does not

`PROCEDURE.md` is generated; `check.sh` regenerates it and compares every byte, so a hand edit to any line of it fails. What the generator cannot vouch for:

- **The typed prose below** (from `procedure.tmpl.md`). Numbers, polarities, command states and signature names cannot be typed there, and a short list of safety rules must be present. Whether each sentence is true or sufficient is not checked.
- **Chosen constants** in `doc.rs` (current limits, waits, test voltages, barrier sizes, temperatures, load steps, supply bands): each has a floor or ceiling in `check_values`, not a derivation. A change inside the limit, regenerated, passes.
- **Words typed inside generated tables** in `doc.rs` (the actions for S2.DT, S2.RIP, S2.REL, S3.f0 to S3.PAN, S4.0, S4.4, probe points, pass criteria quoted from other folders): unchecked beyond the above.
- **Other folders' figures**: checked to still be stated, or parsed, not to be right.

Edit tests run on a scratch copy on 2026-12-21 (unedited copy exits 0; each of these exits 1):

| Edited | Edits that failed the check |
|---|---|
| `PROCEDURE.md` | gate-off voltage; S3.BUS reading; J8/J10 polarity; S2.7.b signature; 150 µs wait; OCP trip resistor; STOP order; PERMIT in mains start; tank limit; coil test voltage; 110 V line floor; H1-dark rule |
| Precharge `INTERFACE.md` only | R1 resistance window; bus-at-K3 table |
| Source, then `--write` | safety rule removed; number typed into template; stop wait 15 µs; line floor 108 V; lamp deadline 2 s; PERMIT dropped before PWM in the model |
| `board.conf` | wrong PCB SHA; old board restored |

This does not show that every dangerous change to the source would be caught.

Lines of prose no check covers:

<!-- uncovered:begin (written by check.sh --write) -->
```text
**Paper only: nothing here has been run on hardware.** If a reading disagrees, stop. Do not adjust the expected value. This file is generated; edit `procedure.tmpl.md` or `doc.rs`, then `sh check.sh --write`.
At the bench with it: [signatures.md](signatures.md) (the status signals at every step) and [taps.tsv](taps.tsv) (where each pad is).
Stages 0-2 also need a command box and PWM source (below). Stage 3 needs stage 2 passed, plus coil, barrier, pan, guard and the DC supply.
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
The coil and tank swing with the mains. The pan is separated from the coil only by the barrier, and is bonded so that a failed barrier cannot leave it live. The FET tabs are live and only the insulators separate them from the sink.
Do the insulation tests with everything dead and discharged, before the first connection of the day and again after any change to coil, barrier or insulators. **Never put the insulation tester across the board** (only joined terminals to earth). Any reading below the limit: do not power.
All inputs have pull-downs, so an open toggle is off. Status display: logic analyser (ground TP56) on TP49, TP50, TP17, TP18, TP19, TP54, J4.1, J11.8, J11.9, J11.10, J11.11; a coil lamp across each coil; TP7 (hot side) to TP25 by battery meter. **Read all the signals at every step** against `signatures.md`: the fault coverage in README.md assumes it.
Nothing connected.
**Stop:** any mismatch. **Exit:** all pass.
J1 unplugged. Coils wired. No power wires on K1/K2, no coil on J2/J5.
**Stop:** a supply in current limit, any coil pulls in, DIS goes low. **After:** commands off, both supplies off.
1. Links J7-J8 and J9-J10 **removed**.
2. Contactor power wires **off**: at the J14 and J13 studs, and the K1-K2 link. Insulate both studs. With the precharge harness fitted this also keeps K4, and so K3, unpowered.
3. Coil **off** J2 and J5.
4. J3 and its thermal cut-out fitted (PS2 is fed through it).
5. Pigtails: fine wire on the two pads of every row in the trip table, each pair to its own toggle and resistors in an insulated box. **One toggle closed at a time.**
6. Fixed insulating shield over J1, F1, L1, J3, J7, J9, J13, J14, PS1, PS2. **They are at mains potential with J1 powered.**
7. Every meter point of this stage is wired to terminals on the same box, so nothing on the board is touched while powered.
These drive the CT comparators through R47; they do not test T1, R39 or R42 (stage 3 does).
Pigtails at R193.2, TP13 (3.3 V) and TP33. Run P in full, then N.
STOP, D&L. **Remove every pigtail**, inspect each pad under magnification, redo S2.0 and one ARM. No pigtail may remain on the board when a bus voltage is applied.
Links J7-J8, J9-J10 stay **open**. Contactor power wires stay off. Coil between J2 and J5 under the barrier plate, pan bonded to PE, guard closed, insulation tests done. Fan on the board. Thermocouples fitted (table below). J1, 3.3 V and FIELD_24 as in stage 2. Isolated current probe on a coil lead. A reversed bus supply conducts through the MOSFET body diodes: check polarity dead.
**After:** STOP, D&L.
**DEPENDENCY. Do not run** until the precharge of `../precharge/INTERFACE.md` is built as drawn, reviewed, and power is separately authorised. Entry: stages 0-3 passed; no pigtails; U71 fitted; guard closed; insulation tests done; all meters and probes placed dead. **Never use ARM here: it raises PERMIT before the contactors close.**
**Blocked with stage 4.** Two limits apply, input current and tank current; **the first one reached ends the step**. The input limit is a true-RMS meter reading, not a power figure.
Setup (D&L): as left by stage 4, plus the coil on J2 and J5, a pan **with water, never dry**, on the barrier and bonded, guard closed, thermocouples, a fan, the current probe on a coil lead.
Fit dead, on moulded bodies or insulated surfaces, with polyimide tape. Many spots sit at mains or bus potential: **battery thermometer connected to nothing else and not handled while powered**, or a thermal camera.
```
<!-- uncovered:end -->

## Open gaps

- The board is a HOLD candidate. L1 now fits its holes; PS2 pin play is below the maker's drawing tolerance and several open items are listed in `../copper/README.md`.
- The command box and PWM source (`../box`, `../pwm`) are designed but not built.
- Stages 4-5 wait on the precharge being built and reviewed. Its `INTERFACE.md` is read by `doc.rs`, so a change there fails `check.sh` until `--write`. This model has no K3/K4.
- With mains on the bus the contactors must close **before** PERMIT. The board allows this order (S2.7); it does not enforce it, and nothing on the board checks that K3 closed.
- GFCI behaviour at switching frequencies is unknown. If it trips at stages 4-5, the choice between it and a transformer goes back to the precharge design.
- The barrier, guard, bond and test voltages are engineering choices from this study, not a certified compliance design. They need qualified review before anyone powers a tank.
- U71 has no confirmed stock.
- UL 1059's 30 K limit is taken from [Phoenix Contact's summary](https://www.phoenixcontact.com/en-be/quality-tests/quality-tests-for-terminal-blocks/basic-principles-quality-testing-for-terminal-blocks) as returned by a search; the standard was not read.
- Several temperature limits are chosen (marked in the table). The U41/U42 ripple limit is chosen. LC1D18BL release with D18/D19 fitted is unmeasured.

## For the other folders

| Folder | Item |
|---|---|
| precharge | `doc.rs` parses your "Values to copy", bus table and GFCI chain. See `estimates.md`: a GFCI directly on J1 may trip under PWM. The external box should enforce the 0.5 s wait and H1 |
| copper | Procedure is on `523c889b`. `check.sh` requires the board to join exactly what its netlist joins (K1/K2 are off board) and reads pad positions from the PCB |
| margins | Used as is: tank ≤ 15 A RMS at 1 m/s, thermocouple spots, switching-node checks. Spots must be re-read for a new board |
| sourcing | Archived inventory still lists KLDR025 and 0.25 W gate resistors; stage 0 checks both |
