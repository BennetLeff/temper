# Bench 1 bring-up procedure

**Paper only: nothing here has been run on hardware.** If a reading disagrees, stop. Do not adjust the expected value. This file is generated; edit `procedure.tmpl.md` or `doc.rs`, then `sh check.sh --write`.

At the bench with it: [signatures.md](signatures.md) (the status signals at every step) and [taps.tsv](taps.tsv) (where each pad is).

## What blocks what

{{board}}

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

{{isolation}}

### Discharge and lockout (**D&L**)

{{dl}}

## Coil, pan and heatsink: barriers, bonds, insulation tests

The coil and tank swing with the mains. The pan is separated from the coil only by the barrier, and is bonded so that a failed barrier cannot leave it live. The FET tabs are live and only the insulators separate them from the sink.

{{barrier}}

Do the insulation tests with everything dead and discharged, before the first connection of the day and again after any change to coil, barrier or insulators. **Never put the insulation tester across the board** (only joined terminals to earth). Any reading below the limit: do not power.

## Command box and PWM source (designed in `../box` and `../pwm`, not built)

{{box_pins}}

All inputs have pull-downs, so an open toggle is off. Status display: logic analyser (ground TP56) on TP49, TP50, TP17, TP18, TP19, TP54, J4.1, J11.8, J11.9, J11.10, J11.11; a coil lamp across each coil; TP7 (hot side) to TP25 by battery meter. **Read all the signals at every step** against `signatures.md`: the fault coverage in README.md assumes it.

### Commands

{{commands}}

### Restart and latches

{{latches}}

## Stage 0: unpowered

Nothing connected.

{{stage0}}

**Stop:** any mismatch. **Exit:** all pass.

## Stage 1: 3.3 V and FIELD_24 only

J1 unplugged. Coils wired. No power wires on K1/K2, no coil on J2/J5.

{{stage1}}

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

{{stage2_supplies}}

### S2.0 supplies and references

{{stage2_readings}}

### S2.1 to S2.7: interlocks, gates, release

{{stage2_arm}}

### S2.OCP to S2.HB_SOV: sensor-to-DIS trips

{{stage2_trips}}

### S2.CTP, S2.CTN, S2.FLD, S2.DIP

{{stage2_other}}

These drive the CT comparators through R47; they do not test T1, R39 or R42 (stage 3 does).

### S2.KEL: the shunt's sense connections

{{stage2_kel}}

### S2.LATP, S2.LATN: the CT latch

Pigtails at R193.2, TP13 (3.3 V) and TP33. Run P in full, then N.

{{stage2_lat}}

### S2.DT, S2.RIP, S2.REL (timing and heat; not in the model)

{{stage2_timed}}

### Leaving stage 2

STOP, D&L. **Remove every pigtail**, inspect each pad under magnification, redo S2.0 and one ARM. No pigtail may remain on the board when a bus voltage is applied.

## Stage 3: isolated DC on the bus

### Setup (D&L)

Links J7-J8, J9-J10 stay **open**. Contactor power wires stay off. Coil between J2 and J5 under the barrier plate, pan bonded to PE, guard closed, insulation tests done. Fan on the board. Thermocouples fitted (table below). J1, 3.3 V and FIELD_24 as in stage 2. Isolated current probe on a coil lead. A reversed bus supply conducts through the MOSFET body diodes: check polarity dead.

{{stage3}}

**After:** STOP, D&L.

## Stage 4: first mains start

**DEPENDENCY. Do not run** until the precharge of `../precharge/INTERFACE.md` is built as drawn, reviewed, and power is separately authorised. Entry: stages 0-3 passed; no pigtails; U71 fitted; guard closed; insulation tests done; all meters and probes placed dead. **Never use ARM here: it raises PERMIT before the contactors close.**

{{stage4}}

## Stage 5: loaded steps

**Blocked with stage 4.** Two limits apply, input current and tank current; **the first one reached ends the step**. The input limit is a true-RMS meter reading, not a power figure.

Setup (D&L): as left by stage 4, plus the coil on J2 and J5, a pan **with water, never dry**, on the barrier and bonded, guard closed, thermocouples, a fan, the current probe on a coil lead.

{{stage5}}

### Thermocouples

Fit dead, on moulded bodies or insulated surfaces, with polyimide tape. Many spots sit at mains or bus potential: **battery thermometer connected to nothing else and not handled while powered**, or a thermal camera.

{{temps}}

## Stage 6: locked

{{stage6}}
