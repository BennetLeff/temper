# Command box and external fault latch for Bench 1

**21 December 2026. HOLD: designed and laid out, not ordered, built or powered.** Checked by calculation, simulation and
independent reviews. The mains side still needs a qualified review. The PWM source is in [../pwm](../pwm).

The box sits between the operator and Bench 1's J4, J11 and J12. It passes a command only while two hardware latches
are set. Any trip clears them, and only the RESET button sets them again. There is no software in it.

| File | What it is |
|---|---|
| [gen.py](gen.py) | The one source of the design. Edit this, not the schematic |
| [box.kicad_sch](box.kicad_sch), [bom.csv](bom.csv) | Generated: 262 parts, KiCad 10 |
| [box.kicad_pcb](box.kicad_pcb), [temper_box.pretty](temper_box.pretty) | The board: 180 × 120 mm, 4 layers, all parts on top |
| [layout](layout) | How the board is made, and `package.sh` for fabrication and assembly files |
| [lands.py](lands.py), [jlc-lands.json](jlc-lands.json) | Every footprint against JLCPCB's own record |
| [sim.rs](sim.rs), [limits.py](limits.py), [pins.py](pins.py) | Event simulation, worst-case limits, connector match, all from KiCad's exported netlist |
| [faults.tsv](faults.tsv) | Every single fault tried and the trips it hides |
| [check.sh](check.sh) | `sh check.sh` checks everything, about 35 s; `--write` regenerates the schematic files |

## What trips it

| Lamp | Trips when | TEST plug |
|---|---|---|
| E-STOP | button pressed. One contact cuts the relay coil directly, the other clears the latches | acts |
| MODE | wrong or missing mode plug, or a live bus with the TEST plug | acts |
| none | STOP button (everything else off 1.3 to 3.1 ms after PWM), or the box's own supply low | acts |
| BUS_FAULT | J4.10 high | shown, no trip |
| 3V3 | J4.3 below 3.07 to 3.11 V or above 3.46 to 3.51 V | shown, no trip |
| MIRROR | a commanded contactor reads open 0.20 to 0.47 s after FIRE, or opens | shown, no trip |
| BIAS | BIAS_GOOD low 61 to 141 ms after PERMIT, or later | shown, no trip |
| CT | CT_ACTIVE high 0.20 to 0.47 ms after PWM stops, or later | shown, no trip |
| FIELD | FIELD_24 below 20.8 to 22.6 V or above 25.8 to 26.7 V | shown, no trip |

The lamps freeze on the first cause. **Hold RESET to see what is wrong now.** If RESET is refused and no lamp stays lit, a
toggle is on, the relay or a contactor is not seen open, or CT is high. At power-up the lamps mean nothing until RESET is held. A trip forces all ten commands low and opens a force-guided relay in the
K1, K2 and K3 coil feeds. The box powers up tripped.

**RESET works only with** all seven toggles off, K1, K2 and K3 open, the relay seen open and CT quiet. RESET acts when
released. Nothing switches on by itself: each command then needs its own toggle turned on.

## Mode plug (P10)

| Plug | Wiring | Use | Difference |
|---|---|---|---|
| TEST | P10.1 to P10.4 | stages 1 and 2 | Board trips are shown only, so toggles can stay up. PWM passes without PERMIT. Trips if the bus is live |
| BENCH | P10.1 to P10.3 | stage 3, and the trip test | All trips act |
| Mains harness | P10.1 to K3 13, P10.2 to K3 14, P10.6 to K1 13 | stages 4 and 5 | All trips act. PERMIT is refused until K1, K2, K3 and the bus have been in for 0.61 to 1.41 s |

- PWM is refused until PERMIT has been on for 61 to 141 ms, except in TEST.
- Outside TEST, turning off PERMIT, WINDOW or either HOLD also stops PWM at once. Use STOP for a normal stop: it gives
  the current time to die first.
- A refused PERMIT or PWM stays off. Turn the toggle off and on again.

**The BENCH plug on real mains is not detected.** It would skip the precharge wait. Keep both plugs away from the stage 4 setup.

## Wiring

| Plug | To |
|---|---|
| P1 | 24 V regulated supply for the box, 0.3 A, separate from FIELD_24. Wire the plug by the board's `+` and GND marks: KiCad and JLCPCB number its two pins in opposite order |
| P2, P3, P4 | Bench 1 J4, J11, J12, pin for pin. Keep them short |
| P5 | Bench 3.3 V supply; passes through to J4.3. **Set its overvoltage limit to 3.6 V**: the box sees a high supply but cannot block it |
| P6 | Meter and logic analyser. Pins 1-8 through 1 kΩ: VBUS_P, VBUS_N, BIAS_GOOD, BUS_FAULT, CT_ACTIVE, mirror A, mirror B, BUS_PRESENT. 9 CT_ZC, 10 CT_MON, 11 LINE_ZC, 12-14 ground |
| P7 | [PWM source](../pwm): HA, LA, HB, LB, ground, 3.3 V (leave open). The source must make its own dead time |
| P8 | FIELD_24: floating, **current limited to 0.6 A or less**. A reversed supply is then clamped by D2. Three contactor coils and lamp H1 take about 0.34 A |
| P9 | 1 K1 coil +, 2 K1 coil −, 3 K2 coil +, 4 K2 coil −, 5 mirror A, 6 and 7 mirror feed, 8 mirror B |
| P10 | Mode plug, above. 5 is FIELD_24 return |
| P11 | Toggles WINDOW, HOLD_A, FIRE_A, HOLD_B, FIRE_B, PERMIT, PWM; RESET (NO); STOP (NC); all fed from pin 1 |
| P12 | E-stop, two NC contacts sharing pin 3: to pin 1 (relay coil) and pin 5 (logic) |

P6, P7 and P11 are plain pin headers and fit either way round. Mark pin 1 on their plugs. P7 reversed puts 3.3 V on a Pico output.

**Before stage 1, measure P6.8 to ground: below 0.6 V.** With J1 unplugged, Bench 1's U72 has no supply, and only a diode
inside it is expected to hold this line low. Above 0.6 V the box sees a live bus and refuses RESET with the TEST plug. Then
add 47 kΩ from `obs_bus_present` to ground on Bench 1.

Not in the BOM: enclosure, switches, E-stop, mating plugs, supplies.

## Trip test

131 of the modeled single faults leave the E-stop working but silently disable another trip. Only a test finds them.

**Full test:** before the first session of stages 3, 4 and 5 and after any change. Use the stage 2 setup (bus links open,
contactor power wires off, J1 on the transformer) with the BENCH plug. ARM before each row. Each must put out both OK lamps and drop both
coils, light the lamp shown, and stay tripped when the cause is removed.

| Do | Lamp |
|---|---|
| Press E-stop. While pressed, P12.1 to ground reads 0 V | E-STOP |
| Press STOP | none |
| 3.3 V supply to 3.03 V; again to 3.55 V | 3V3 |
| FIELD_24 to 20.5 V; again to 27.0 V | FIELD |
| Any OCP resistor row of stage 2 | BUS_FAULT |
| Any bias resistor row of stage 2 | BIAS |
| K1 coil wire off before arming; then K2's | MIRROR, about 0.3 s after FIRE |
| Only zone A in, pull P3; then only zone B | MIRROR |
| WINDOW and PERMIT only, PWM off, pull P3 | CT |
| Pull the mode plug with PERMIT on | MODE |
| Press RESET with one toggle on | OK lamps stay out |

**Every session:** the E-stop, STOP, 3.3 V and FIELD_24 rows, WINDOW on only, contactors out.
The precharge wait is tested by the K4 fault rows of `../precharge/INTERFACE.md` in S4.4: PERMIT must be refused with H1 dark.

## Results

| Check | Result |
|---|---|
| KiCad ERC | 0 violations |
| Pins against Bench 1's netlist | 36 of 36 |
| Worst-case limits | 16 of 16 pass |
| Simulated start, stop and 18 trip causes, three tolerance corners | pass |
| 9,600 random operator and fault actions | no rule broken |
| Single faults | 977 tried: 436 prevent a start, 410 leave every trip working, 131 hide at least one. **None defeats the E-stop** |
| The bench test sheet, walked on a good board | every row as the sheet says, three tolerance corners |
| Three broken copies through the simulation, ten through the test sheet | all caught |

The independent review found no wrong command, restart without RESET, or pin error. Its fixes are in: bus voltage
and status on P6, K3 must be open at RESET, FIELD_24 fuse and clamp, connector pins reordered so one stray strand
cannot bypass the relay or an E-stop contact, PWM stops with WINDOW or HOLD, a CT filter, a weaker BUS_PRESENT pull-up,
defined coil-pin levels and a K3 coil clamp.

Two more reviews, of the board and of the first power-up, found no wrong command either. Fixed from them: LEDs that would have
been placed backwards, copper too close to the mounting holes, thin coil and 3.3 V tracks, two more mounting holes, lamps that
now go live while RESET is held, and a stronger input diode.

A review of the rerouted board found one part to change: the relay transistor, swapped to a 50 V type in the round before,
sees up to 69 V when the relay lets go. Also fixed: via holes in solder pads,
single vias on the field supply, and connector titles that could be read against the wrong connector.

A fourth review found that its 100 V replacement, DMN10H220LQ-7, might not turn on fully. Its highest threshold, 2.5 V, is for 0.25 mA;
the coil needs 15 mA, and the gate gets as little as 3.1 V. Q1 is now an MMBT5551: 160 V, same pads and pin order, no copper change.
It needs a gain of 11 at worst and is guaranteed 50. `limits.py` checks its voltage, drive and pins.

A fifth review, of the whole changed board, found the same transistor problem and no other design error. JLCPCB was down to 3 of the TI
latch chip SN74LVC74APWR, and two boards need 6. U37 to U39 are now Nexperia 74LVC74APW: same pins and drive, 3,978 in stock.
Its check of both new parts found that Q1 could turn on from about 0.7 V, where no logic chip is specified. R10 and R11 are now 330 Ω and
390 Ω, so the latch output must reach about 1.2 V to pull the relay in. The gates before the latch are rated from 1.65 V, so bench test step 2a still looks.

Left as they are: one 100 nF on the 2.048 V reference, 28 mm from it; the relay transistor's pull-down 26 mm from its gate; 24 V sense
lines through the logic area; no test points or fiducials; 16 via holes 0.10 mm from
their own solder pads, so inspect those joints on arrival ([list](ORDER.md)); no `+` mark at P8, whose pins are named FIELD_IN and FIELD−. The box's bench test covers the trip points these could affect.

## Limits

- **The board's CT latch is still erased by a 3.3 V dip.** The box remembers that a dip happened and holds everything off. It does not repair the latch.
- CT pulses shorter than about 10 µs after PWM stops are not seen.
- The simulator does not model gate delays, noise, ground bounce or contact bounce. Contactor times, relay times and the board's responses in it are assumed.
- The TEST plug's live-bus guard needs BUS_PRESENT or the bus sensor to work. U71 left out defeats one of them.
- A trip drops everything at once, as the procedure asks, so the board's CT latch may set too.
- The E-stop's logic contact stuck closed is not in the fault list. The other contact still drops the relay; the per-session E-stop row finds it.
- JLCPCB's placement preview was checked on 22 December 2026. P1 was half a turn wrong and is corrected; `lands.py` now also checks locating pegs. The preview has no model for U40 to U44 and R27, so those rest on the pad comparison. Look at JLCPCB's own placement check after ordering.
- PS1 is YLPTEC's version of the R-78E3.3-0.5, rated 4.75 to 36 V in; RECOM's own is out of stock at JLCPCB. P1 has no surge clamp: connect it with its supply off.
- [stock.tsv](stock.tsv), 22 December 2026: every part in stock, about $44 of parts a board. Tightest: relay K1 (4 left) and P8 (2 left).

A pre-mortem of the order and the bench test found nothing to change on the board. The test sheet was wrong: some steps failed on a good board and one passed with a dead relay contact. It is rewritten. A fresh review of that rewrite found a link never closed again, no test of the mains path, no recorded trip voltages, and gaps in the ordering steps. All are fixed.
`sim.rs bench` walks the sheet by connector pin and must fail ten bad boards. The reviewer then found the final version sound.

**Next:** [order](ORDER.md), then the [bench test of the box alone](BENCH-TEST.md) before it meets Bench 1.
