# s59 low-voltage test method, transistors fitted

For the locked set in `hardware/cooker-set` only: s59 power board (`bench.py` checks every point below against it), R8-VIA controller, K3 panel. It replaces
COMMISSIONING.md steps 1 to 4b, which need gates disconnected and a wire through T1. Neither is possible on the
assembled board. COMMISSIONING.md steps 5 onward (mains) stay on hold until a qualified person has reviewed the
bench cooker and signed off the results here.

**No mains touches the power board in this document.** Voltages up to 295 V DC are still lethal. For C to F: a second
person present, a hand-operable cut on every supply, and nothing on the HOT side touched while supply P or B is on. Work on
switches and controls that are wired out beforehand. One exception: in D2 to D4, with supply B unplugged, 10 kΩ across the bus
and P's terminals covered, an insulated knob on the TP5 resistor may be turned; that circuit is at 24 V or less.

**Status:** written from the netlist and calculations. Nothing here has been run on hardware.

## Why no board change is needed

- **The bus can be dead with everything fitted.** PS2 is fed through its own connector pins, J19.1 and J1.2, with J1.1,
  F1, J3 and J18 empty; F4's fuse is in, and leads nowhere while J3 is open. J19.1 is the last point before the relay K2, so K2 must be closed (step C2). Nothing then drives l_filt, so the rectifier BR1 has no input. The relay K1 clicks once when the 24 V comes up: normal.
- **The gates can stay connected.** With the bus discharged and 10 kΩ across it, the transistors switch no power.
  The real gates are the load, so the old 10 nF dummy loads are not needed.
- **The trips can be tested by injecting small signals** at R39 and TP5. See D for what that leaves untested.
- **The hidden test pads can be wired out.** Solder leads to them before the board goes on its standoffs.

## Equipment

| Item | Need |
|---|---|
| Supply A | isolated 15 V with an adjustable current limit, for the first power-up in B1; then the cooker's own 15 V adapter (4 A), on J13 |
| Supply P | isolated 150 V DC, limit 0.3 A, for PS2 (its input range is 113 to 370 V DC). **82 Ω 5 W, wirewound, in its + lead, always:** it does R153's work if K2 ever closes onto a P that is up, 1.8 A at most. It takes 25 V at 0.3 A, so PS2 still gets 125. Rule P (section C) stays as it is |
| Supply B | isolated 0 to 295 V DC, limit settable to 50 mA and 0.5 A, for the bus |
| Supplies P and B | both outputs must be rated to float: P's + can reach about 450 V from earth while B is at 295 V |
| Supply C | isolated 10 A at a few volts, for the copper bars (A1) and R5 (D4) |
| Signal source | floating output, 40 kHz, 1.6 V peak into 3 Ω (0.55 A peak): a small amplifier, not a bare function generator |
| Scope for EDGE-TEST only | 200 MHz or more, two isolated probes of 200 MHz or more, rated for 600 V: to rent (S09 in `parts.csv`) |
| Scope | two or more differential or isolated probes rated for 600 V. No grounded clip on any HOT point |
| Meters | one with 0.01 mV resolution for R5 and the copper bars; one rated 600 V |
| Thermocouple meter | battery powered, type K, its inputs isolated from each other for 600 V: T07 in `parts.csv`. C5, C6 and C38 to C41 take six inputs in MAINS-S57 2.4, so 8 leave two for the copper of section G; 12 or more are better, or a second meter. Beads on thin wire, 0.25 mm, each wire in its own polyimide or PTFE sleeve, on live, switching copper |
| Current probe | calibrated, for the tank lead, 20 A at 40 kHz |
| J4 breakout | inline 16-way, each line can be opened |
| PS2 test lead | + is a 3-way VH housing with **one contact**, landing on board pad J19.1 (the one of its two pads that `k2_in` is on; A6 meters it). − is a ferrule in screw terminal J1.2 (N). J1.1 stays empty. In-line fuse, 1 A, rated for 250 V DC, and a DC-rated switch |
| TP5 resistor | 47 kΩ in series with a ten-turn 100 kΩ, insulated knob, from TP5 to TP27; plus a DC-isolated switch that puts in 47 kΩ alone |
| Stand-in for the current signal | 1 kΩ from J4.5 to the controller side of J4.13, and 1 nF from there to J4.2, on the breakout, with a clear tag "STEP E ONLY" |
| Breakout switches | J4.10 (opens), the left fan's speed output at J10 (opens) and the right fan's at J15 (opens), wired out so nobody reaches into the setup |
| Bus monitor | shrouded safety sockets on two leads from C6.1 and C6.3, each with 100 kΩ (600 V or higher rating) at the C6 end. A 10 MΩ meter then reads 2 % low. This pair **stays on** for mains |
| Bus lead | 10 kΩ 10 W resistor, two soldered tails at C6, and a shrouded connector for supply B |
| Real parts | coil, coil sensor, heatsink and its sensor, pan sensor, rim sensor, both fans, panel, and the J14 to J16 cable. **Not** resistor stand-ins: the firmware will not switch without a fresh cooling proof |

## Access points

SELV points are R39, R73, TP17 to TP22 and their returns TP34 and TP37 to TP40; all others are HOT. Solder the bottom-side leads first: thin twisted pairs, except 18 AWG or heavier at Q2.3 (5 A), Q3.3 and C6.3 (10 A), strain-relieved, each labelled at both ends. HOT and SELV
leads leave on opposite sides.

| Point | Net | Side | Use |
|---|---|---|---|
| C6.1 | bus_p | through | bus + |
| C6.3 | hv_ret | through | bus − |
| C39.1 | bus_p | through | ringing on the bus (F2a) |
| C39.2 | hv_ret | through | ringing on the bus (F2a) |
| J19.1 | k2_in | through | PS2 input +, by way of relay K2 |
| J1.2 | ac_n_in | through | PS2 input −, by way of L1 |
| C208.1 | coil_feed | through | empty place: way out for the current in C1 |
| J19.2 | tco_2 | through | must stay empty |
| Q2.1 | leg_a-gate_h | through | gate, A high |
| Q2.3 | sw_a | through | source, A high |
| Q3.1 | leg_a-gate_l | through | gate, A low |
| Q3.3 | leg_ret | through | source, A low; R5 supply + |
| Q5.1 | leg_b-gate_h | through | gate, B high |
| Q5.3 | sw_b | through | source, B high |
| Q6.1 | leg_b-gate_l | through | gate, B low |
| Q6.3 | leg_ret | through | source, B low |
| R10.1 | leg_a-out_h | top | driver output, A high |
| R12.1 | leg_a-out_l | top | driver output, A low |
| R18.1 | leg_b-out_h | top | driver output, B high |
| R20.1 | leg_b-out_l | top | driver output, B low |
| R39.1 | ct_s1 | top | current-trip injection |
| R39.2 | ct_s2 | top | injection return (sits at 1.65 V) |
| R33.2 | ocp_kelvin_n | top | R5 sense − |
| R73.2 | leg_a-driver_dis | top | leg A disable |
| TP3.1 | v15_ls | top | +15 V, low side |
| TP8.1 | n_ha | top | −2 V, A high |
| TP9.1 | p_ha | top | +15 V, A high |
| TP30.1 | sw_a | top | return for TP8, TP9 |
| TP17.1 | permit | top | PERMIT |
| TP37.1 | selv_gnd | top | return for TP17 |
| TP2.1 | n_ls | bottom | −2 V, low side |
| TP25.1 | leg_ret | top | return for TP3 |
| TP24.1 | leg_ret | bottom | return for TP2 |
| TP4.1 | v24_raw | bottom | 24 V |
| TP26.1 | n_ls | bottom | return for TP4 |
| TP5.1 | ocp_node | bottom | ocp_node: over-current injection |
| TP27.1 | ocp_kelvin_p | bottom | return for TP5 |
| TP6.1 | hot5 | bottom | 5 V protection rail |
| TP52.1 | ref25 | bottom | 2.5 V reference |
| TP28.1 | ocp_kelvin_p | bottom | return for TP6, TP52 |
| TP7.1 | bus_fault_hot | bottom | fault, HOT side |
| TP29.1 | ocp_kelvin_p | bottom | return for TP7 |
| TP10.1 | n_hb | bottom | −2 V, B high |
| TP11.1 | p_hb | bottom | +15 V, B high |
| TP31.1 | sw_b | bottom | return for TP10 |
| TP32.1 | sw_b | bottom | return for TP11 |
| TP18.1 | leg_b-driver_dis | bottom | leg B disable |
| TP38.1 | selv_gnd | bottom | return for TP18 |
| TP19.1 | bias_good | bottom | BIAS_GOOD |
| TP34.1 | selv_gnd | bottom | return for TP19 |
| TP20.1 | bus_fault | bottom | fault, controller side |
| TP39.1 | selv_gnd | bottom | return for TP20 |
| TP21.1 | ct_zc | bottom | tank zero crossing |
| TP22.1 | ct_mon | bottom | tank current signal |
| TP40.1 | selv_gnd | bottom | return for TP21, TP22 |

## Limits

Nominal values from the fitted parts; bands from COMMISSIONING.md's B3, B6 and B9 rows, whose parts s59 shares.
`hardware/cooker-set/bench.py` recomputes this table and checks every access point.

| Limit | Value | Meaning |
|---|---|---|
| ocp rest | 1.0714 | V at TP5 with no current |
| ocp threshold | 1.0185 | V at TP5 where the comparator trips |
| ocp mV per A | 0.5714 | fall at TP5 per amp through R5 |
| ocp trip A | 92.6 | nominal over-current trip |
| ocp low mV | 39.5 | smallest acceptable fall at TP5 (69.13 A) |
| ocp high mV | 65.5 | largest acceptable fall at TP5 (114.57 A) |
| ct trip V | 1.098 | nominal, across R39 |
| ct trip A | 73.2 | nominal tank current for that voltage |
| ct low V | 1.010 | lowest acceptable (67.36 A) |
| ct high V | 1.190 | highest acceptable (79.32 A) |
| ovp V | 280 | nominal bus over-voltage trip; accept 271.9 to 288.3 |

## Settings and readings

`diag power` prints everything the steps below ask for: bus voltage and tank current (raw millivolts and scaled), PERMIT,
BUS_FAULT, latch, BIAS_GOOD, and the first firmware fault since power-up. `diag status` prints the temperatures. A firmware fault
clears only when the controller is power-cycled.

**Use `hardware/cooker-set/bringup.py`.** Type each reading in once. It works out the settings below, checks them, builds the image in a private
folder and flashes it. It refuses the bench image until the readings and the reviewer's name are in, and drops the reviewer's approval if a reading
changes. `bringup.py watch PORT` prints the `diag power` values once a second in plain words. Commands that switch power stay typed by hand.

The table is what it sets, for checking or doing it by hand in a local `sdkconfig`, never in the repository.

| Setting | Steps B to D | Steps E and F |
|---|---|---|
| `TEMPER_POWER_HW_BINDING` | y (the default is off) | y |
| Mode | INHIBITED | BENCH |
| `TEMPER_POWER_F_MAX_HZ` | default | 50000, for this low-voltage build only; F1's resonance map may change it. The cook image always starts at 60000 |
| `TEMPER_POWER_RMS_GAIN_PPM` | 0 | from B4 |
| `TEMPER_POWER_CT_MON_ZERO_MV` | 0 | from C6 |
| `TEMPER_POWER_VBUS_OFFSET_UV`, `TEMPER_POWER_VBUS_GAIN_PPM` | 0 | from D1 |
| `TEMPER_POWER_VBUS_ERROR_BOUND_UV`, `TEMPER_POWER_VBUS_TRIPS_VERIFIED` | 0, off | from D1, **after the qualified reviewer agrees to the numbers** |

Without the last row the firmware refuses every reset and start. These entries cover E and F only: set both back to 0 and off
when F is done.

## A. Unpowered

1. The print says S59 R3 (on top, right of the middle of the rear edge, x 150, y −5); an R2 board is never used. Photograph both sides. **The 31 copper bars W1 to W31, 14 on top and 17 underneath: each one under a loupe,** flat, solder on all four sides, none that moves under a finger. First W11, W17, W18 and W25: W11's joint matters most, the other three are plain nickel, which takes solder less well. Then relay K1's two contact pins, K1.3 and K1.4, on both sides: solder must show on the top as well. Fit F4's 315 mA fuse first of all, while its place is free (`power-s59/ORDER.md`). Confirm J1, J3, J18, J19 and F1 are empty. Meter from F1's clip nearest the heatsink to RV1's lead nearest J1 (l_sw to l_f): 33 to 45 Ω. Near 0 means the relay K1 is stuck closed.
   **1a. Is each bar soldered at both ends? Before any lead goes on.** Supply C, 10 A, between the two points named, clips on the parts' own pins; the 0.01 mV meter's tips on the bar's top, 1 mm from its two ends. Read, swap supply C's leads, read again, take the mean of the two sizes. Off after each path: 10 A warms nothing here in a minute.

   | 10 A through | Bars, mV along each (calculated, 20 °C: `hardware/cooker-set/power-s59/bars.txt`) |
   |---|---|
   | Q5.3 to C218.1 (`sw_b`) | **W11 1.18 first,** W12 0.56, W14 0.55, W15 0.53, W13 0.46, W8 0.37, W9 0.34 |
   | Q3.2 to T1.1 (`sw_a`) | W16 0.58, W21 0.56, W23 0.55, W20 0.32, W19 0.27, W10 0.23, W24 0.20, W22 0.15, W17 0.15, W18 0.13 |
   | L1.3 to BR1.3 (`n_filt`) | W3 1.19, W2 1.18, W1 0.35 |
   | L1.4 to BR1.2 (`l_filt`) | W6 1.45, W5 1.43, W7 1.43, W4 0.35 |

   A bar with one end not soldered reads about half or less. **Under 0.7 of the figure, or more than 15 % off its likes** (W2 and W3; W5, W6 and W7; W14 and W15; W21 and W23)**: solder that bar again, with the board preheated, and read again.** All of them 20 % high or low together is the calculation, not the board. W25 to W31 are short or carry little: loupe only.
   W11 with an open end costs 7 to 9 °C by the sums, any other bar 4 at the most (a reviewer's runs of our model); nothing in use would show it.
2. Meter checks: no short from C6.1 to C6.3; about 10 kΩ from each gate to its source; no gate shorted to its drain.
   **Bars of different nets that lie near each other, ohms both ways round, underneath, while they can still be reached:** W16 to W11, W16 to W12, W18 to W12, W4 to W13. All over 1 kΩ once the reading stands still; a few ohms is a solder bridge.
   No path at all from any HOT point to J4, to SELV ground or to PE. SELV ground to PE is meant to connect, through the wide copper NT1 beside J6: under 0.1 Ω from J6.1 to TP40.
3. Cut seven windows in the base under the board, in mm from the board's rear left corner. They are the only way to remove the bottom-side leads
   later without undoing the transistor clamps; what no window reaches comes off at G. Mark the board's standoffs first; none falls in a window.

   | x | y | Reaches |
   |---|---|---|
   | 98 to 122 | 52 to 92 | HOT: over-current, 5 V, 24 V, bus fault |
   | −1 to 18 | 109 to 121 | HOT: B high side |
   | 243 to 290 | 68 to 80 | HOT: bus tails |
   | 29 to 40 | 60 to 73 | SELV: TP18, TP38 |
   | 57 to 68 | 133 to 145 | SELV: TP19, TP34 |
   | 30 to 43 | 168 to 180 | SELV: TP20, TP39 |
   | 19 to 36 | 128 to 139 | SELV: TP21, TP22, TP40 |

4. **Trial fit of the printed `top_guide` first, dry:** guide on the board, clamp bar in place without springs, both screws in. It must lie flat on its six feet, touch no transistor, and let a 0.25 mm feeler through under the bar all along. Sand it where it does not. Then take it out again:
   **B to F run without the guide.** The four probe leads at R10.1, R12.1, R18.1 and R20.1 (y 9.4) stand where it lies, and nothing here runs long enough to need its air: sessions of 2 s at most, on a supply of 0.5 A. It goes in at G, and no mains comes before that.
   Then, in this order: the bottom-side leads above (heat-resistant wire), polyimide tape over every bar that a lead crosses, and the bottom readings of check 2 again; the four probe leads on top, out past the transistors' ends, and tape over W1, which lies bare under the clamp bar until the guide is in; the board on its base; the heatsink with its
   2 mm plate and insulation (bench-sink README §6.2, gauging the transistors against the plate), with thermal putty behind the factory-fitted BR1
   and on both faces of the insulating strip there (`hardware/cooker-set/bench-cooker/br1.txt`; no screw); the sensors; the insulation test. **After clamping, ohms from W1 to W20, W1 to W10 and W2 to W22:** over 1 kΩ, as in check 2.
   Leave the three thermostat plugs off J3, J18 and J19. Repeat check 2. BR1 feeds nothing to the bus in this document.
5. Solder the 10 kΩ resistor across the C6 tails. **It stays on for B and C.**
6. PS2 test lead, connected and unpowered: its + reaches J19.1 and K2's pin 2, not PS2 pin 1 while K2 is open, and has no connection to J19.2,
   nor to F4's contact nearer L1 (well above 10 kΩ; bleed resistors are in the way). If it reaches J19.2, the contact is in the wrong cavity: PS2 would stay dead.

## B. Controller alone

J4 goes to the breakout only. Supply A feeds J13; J13.1 is +15 V. J4.1 must never see 15 V. With J4.14 open the firmware
latches a `CT_MON` fault, and `diag power` calls the wall current `unplugged or shorted`: both expected here.

1. First power at 0.3 A with the fans unplugged. Check 3.3 V, and that all four PWM lines and
   RUN_EN stay low through reset, boot, a held reset, and with the controller unpowered.
2. Power off. Plug in the panel, all sensors and the fans, change to the cooker's 15 V adapter, and
   check with a meter that its lead gives +15 V on the J13.1 contact before plugging it in. (Since controller R2 a reversed lead or a wrong adapter is refused and harms nothing.) **Meter the panel's J7 cable, plugs off: 1 to 1 and 12 to 12.** Some are sold reversed, and that puts 5 V on 3.3 V parts. Power on. `diag status` must show
   the coil, heatsink and pan sensors within 6 °C of a thermometer beside them. The rim sensor reads `cold/open` below about 92 °C:
   normal. Check it by warming its tip past 100 °C with hot air, or on hot metal. **A coil or heatsink reading 20 °C or more high means the firmware
   does not match the controller: stop.** A coil reading `cold/open` in a room above 0 °C is a fault in the bead, its plug or the controller: its limit is −3 °C at worst
   (`hardware/cooker-set/controller-r8via/beads.txt`). Then warm the coil sensor alone, the heatsink sensor alone and the air sensor alone: the matching reading must move. J1 has 2 ways and J2 has 5, so
   the plugs cannot change places, but contacts can, and all three read alike when cold.
   **2a. Release the power stage, once for each controller.** The controller remembers whether the power stage was ever found stuck on. A new one has no record, says `STAGE NOT RELEASED` and keeps relay K2 open, so no 24 V ever comes.
   After section A's checks have passed, type `diag stage repaired` on the USB console. It answers `stored as sound`. Switch off and on: `diag stage` must no longer say `STAGE NOT RELEASED`, nor the panel. **`CT_MON` is expected here:** it is gone at the first start with J4 plugged in.
   It does not get past `POWER STAGE FAILED`: there it is refused. Measure Q2, Q3, Q5 and Q6, replace the bad ones, then type `diag stage repaired REPLACED`. `STAGE NOT RELEASED` on a board that has already heated means the controller's memory was lost, and a failure with it: measure the four then too. `bringup.py flash` reminds of it.
3. Unplug one sensor at a time and read `diag status`; PERMIT must stay low. Coil: `coil_fault 1`. Heatsink: `hs_fault 1`. Pan:
   `rtd_fault 1` or no sample. The rim, J12: the console logs `box: RIM SENSOR: PLUG J12` within a few seconds; a cook image shows that on the panel and refuses START. Air sensor, J2 contacts 4 and 5: `air` gives no reading, and START is refused.
   **3a. The wires between the program and its parts, before any heat.** The computer tests do not reach the panel's driver, nor a wrong plug. With the `inhibited` image, type `diag status` each time. The panel itself
   says `SETUP: NO HEATING` throughout. One thing at a time, back in place before the next. One wrong line: stop and find out why.
   | Do | What `diag status` must show, and nothing else may change |
   |---|---|
   | warm the coil bead, then the heatsink bead, then the air bead, each alone between two fingers for a minute | line `U15:`: that reading 3 °C or more up. If heatsink and air change places, J2's contacts are crossed: the heatsink's hardware trip would then watch the air |
   | unplug J1, then J2 | coil no reading; then heatsink **and** air no reading |
   | hold a strip of paper at the opening where the air goes in, then where it comes out | drawn in at the first, blown out at the second, for each fan by itself. **A fan fitted backwards has the right speed: the program does not find it** |
   | unplug the left fan J10, then the right fan J15 | `fan J10` falls to 0 rpm; then `face fan J15`: tach at its top, 8191 or near |
   | press START, STOP, BACK and then the knob, one at a time | line `UI:`: that one shows 1, or `pushed`, and no other. Lift the knob off: `knob` says so |
   | plug in a 12 V adapter (same plug, plus inside), then none, on USB alone | `15 V input` about 12, then about 0 |
   | food probe: in a hand; in ice water; pulled out; its plug's two contacts joined | line `food probe (panel)`: rises within a minute; 0 °C within 1; no reading; a fault |
   | listen | the loud sounder J17 and the panel's small buzzer are silent with this image, unless power flows that should not, relay K2 is stuck closed or the stage is stored as failed: then J17 sounds, and the mains plug comes out. J17 is heard first in MAINS-S57 2.3 |
4. COMMISSIONING step 1:
   - Item 1: rails from `diag power`. The SUP_RUN_OK drop needs a debugger to halt the processor and a scope on expander pin P14.
   - Item 3: only that BUS_FAULT is high and PERMIT low with J4.10 open. Tying J4.10 low is allowed only here, with no power board on
     the breakout. The reset itself moves to E2.
   - Item 4: 95 mV must read INVALID, 1215 mV must latch `bus over-range`, and the tank RMS point gives its gain setting. Its settling
     time is not readable here.

## C. Power board alive, bus dead, drivers disabled

Join the boards through the breakout, and plug the J14 to J16 cable in: `diag power` must now say wall current `ok`, below 0.3 A. Supply B stays disconnected, with 10 kΩ across the bus. **PERMIT stays low.**

**Relay K2 in C to F.** The 24 V reaches the board only through K2, which the controller closes. The `inhibited` and `bench` images do so without mains: 3.3 s after they start, once all sensors read well; if no 24 V follows within
30 s, K2 opens and they try again 10 s later. `diag stage` says where they are. The gates stay off either way.

**Rule P, here and in TRIP-TEST: supply P goes up from zero, by hand, with K2 closed. Never close K2, or the switch in P's lead, onto a P that is up.** At 150 V its output capacitors would go into PS2 without R153, the resistor that limits
the surge, because the test lead comes in after it. **Every start and restart of the controller opens K2 and closes it again by itself, 3.3 s later at the earliest.** So, each time:

1. P at zero. **Only then** start or restart the controller, or close the switch in P's lead.
2. Wait for K2's click. Then raise P to 150 V **within 20 s.** (The firmware allows 30 s from the click, `RELAY24_BENCH_RISE_US`; PS2 needs about 1.5 s of them to start, and the proof 0.25 s.)
3. If K2 has let go meanwhile: P back to zero, and wait for the next click.
4. `diag stage` must say `K2 closed`. It then stays closed until the controller restarts, also while P is off. A session is refused until then, and for 0.2 s after BUS_FAULT went low.

To open K2 for a test, hold the controller in reset, then take P to zero before letting go. If the controller ever restarts by itself with P up, open the switch in P's lead at once.

1. **Current direction, before supply P is on.** Controller on, so the comparator has its 3.3 V. Supply C at 5 A into Q2.3 (+) and out of C208.1 (−), **not J2, which is behind the capacitors on s59**. C208's place is empty: solder a lead into its hole nearer T1 from the top, and remove it afterwards.
   Scope TP22 (current signal) and TP21 to TP40, single shot. At the moment the current starts, TP22 must step **up** by about 75 mV and TP21 be high
   during that step. Judge by TP22: at zero current TP21 may rest at either level. If TP22 steps down, T1 is
   reversed: stop. The fix is to remove R72 on the controller and set `ct_zc_inverted` to 1; the reviewer decides. Otherwise set it to 0. Left wrong, the first
   powered cycle trips the latch and nothing says why. Remove supply C.
2. Connect the PS2 test lead to J19 and J1.2. Raise supply P to 150 V by rule P: J19 comes after R153, so nothing limits the surge into PS2 but that. Then open K2 once, by holding the
   controller in reset: the 24 V must go. **P back to zero before you let go of it.** If PS2 will not start against the 0.3 A limit,
   stop and find out why; do not raise the limit past 0.5 A.
3. The bus must read under 1 V. Anything more means something is feeding it: switch off.
4. Check 24 V, the +15 V and −2 V supplies of all three gate domains, the 5 V rail and the 2.5 V reference.
5. All four gates must sit at about −2 V from their sources, with both disable lines high.
6. `diag power` must show fresh status, BUS_FAULT 0, rail_ok 1, and CT_MON near 1650 mV with no fault after a restart (rule P: P at zero first).
   Each printed CT_MON value is the most extreme sample of its frame, so take the middle of ten readings as its zero setting.

## D. Trips and bus calibration

INHIBITED build, so PERMIT stays low throughout. Restart the controller after every firmware fault, **with P at zero first (rule P).**

1. **Bus voltage and over-voltage.** Remove the 10 kΩ resistor. Supply B on the C6 tails, 50 mA limit. **Never above 295 V.**
   - At 0, 50, 100, 170 and 200 V record the meter, and the raw VBUS millivolts from `diag power`.
     `INVALID` and `nan V` at 0 V only mean the offset is not entered yet; the raw millivolts are still good.
   - Offset = reading at 0 V − 247.77 mV. The setting is that in µV.
   - Gain = 4.1667 × meter volts ÷ (reading − reading at 0 V), at the 170 V point. The setting is that × 1,000,000.
   - Corrected bus volts = (reading − 247.77 − offset) ÷ 4.1667 × gain, with everything in mV.
   - Error bound = (largest corrected-minus-meter difference at any point, in volts, plus the meter's own error) × 4167 µV ÷ gain.
     Round up. Above 20,835 µV, or 20,835 ÷ gain when the gain is over 1: stop, the bus reading is not good enough.
   - Raise slowly from 200 V, repeating `diag power`. `bus over-range` must latch between 217 and 245 V. Keep raising:
     BUS_FAULT at 271.9 to 288.3 V. If it has not tripped at 295 V, stop.
   - Switch off, wait 60 s, confirm under 5 V with a meter. The firmware fault must still be there until the controller restarts (rule P).
     Refit the 10 kΩ resistor and unplug supply B.
2. **Tank-current trip.** Coil unplugged. Drive R39.1 against R39.2 from the floating source at 40 kHz through a capacitor of 10 µF
   or more, so no DC reaches T1. Raise in steps, in bursts under 2 s because R39 is a small part, and
   read the voltage across R39 as the difference of two ordinary probes on R39.1 and R39.2, grounded to J4's signal ground (this side is SELV). BUS_FAULT at TP20 then shows **short pulses, not a steady level**: use a
   scope trigger. Repeat with an asymmetric waveform of each polarity. The firmware latches `tank peak` first, near 41 A
   (0.61 V): expected. Remove the source when done.
3. **Over-current comparator.** Record TP5 to TP27 at rest. Connect the TP5 resistor at its maximum and lower it until BUS_FAULT
   rises, at about 82 kΩ. Record TP5 again. The fall, rest minus trip, must be between the two limits above. Disconnect it.
4. **R5 itself.** Supply P off: pass 10.0 A from Q3.3 to C6.3 and read 10.0 mV ± 0.3 mV from TP27 to R33.2.
   **Outside that but from 9.4 to 10.6:** check the 10.0 A and the meter's zero, swap the leads and take the mean. If it stays, write it down, work out this board's trip as 92.6 A × 10.0 ÷ the reading (98.5 A at 9.4, 87.4 at 10.6; 69 to 115 is allowed), and go on. **Under 9.4 or over 10.6: stop.** Near 0 is a solder bridge between R5's two sense contacts: the shunt trip would be blind.
   Supply P up again from zero (rule P), same current: TP5 must sit 5.7 mV × that reading ÷ 10.0, ± 0.3 mV, below its rest value. Remove supply C.

**What D does not prove:** the response to a real 70 to 115 A current, including layout pickup, and T1's ratio. T1 is
checked in F. The full-current test is [TRIP-TEST.md](TRIP-TEST.md), after F2; no mains image is built without it.

## E. Gates switching, bus still dead

10 kΩ across the bus, supply B unplugged, coil unplugged, BENCH build with the settings above, controller freshly started by rule P.

**Fit the stand-in for the current signal, and open J4.13 on the breakout.** The controller checks the tank current's direction in every
cycle. With a dead bus there is no current, so without the stand-in it trips in the first cycle (from the netlist: U42 to U44, into the latch).
The stand-in is the leg A high PWM delayed about 1 µs, which looks like a healthy lagging current. **It blinds that protection, so it is for this step only.**
Session 0 is without it: the start must trip, and `diag power` should name the detector. Then fit it.

**Every session needs the same sequence.** Any refused command cancels the qualification, so start again from the first line.

1. `bench qualify CONFIRM`.
2. Repeat `diag power` until it shows `cooling proven 1`.
3. Only if it shows `latch_ok 0`: `bench reset CONFIRM`. (A reset is refused when the latch is already good.)
4. `bench start 200 CONFIRM` or `bench start 2000 CONFIRM`.

Any trip also puts the controller in a fault state: power-cycle it before the next session, **P at zero first (rule P).**

1. **Pads only.** `bench qualify` drives the pads for a few milliseconds with PERMIT low, so set the scope to single-shot. 20.00 µs
   period, both legs complementary, at least 200 ns between any two edges of a pair. All four gates stay at −2 V.
   **1a. The read-back at 60 kHz, 30,000 times.** The firmware compares the four outputs with its order 100 times a second, and one look that fails locks the cooker. So a sound controller must
   never fail one. Same set-up as item 1; PERMIT stays low, nothing gets hot. Only here the image is built for the cooker's start frequency: `bringup.py set f_max_hz 60000`, then `build bench` and `flash bench`.
   Each change of `f_max_hz` clears `reviewer_bench`: the reviewer agrees to this image and to the 50 kHz one after it.
   1. `diag power`: write down the line "bridge read-back". No look without its edges.
   2. `bench count CONFIRM`. It takes 5 minutes and speaks once a minute. Meanwhile turn the knob, press BACK, and send `diag status` and `diag ui` now and then: display, knob and console share the chip.
   3. It must end with "30000 looks, none failed". Write down the "slowest pass": by count about 3 µs; **over 4 µs is not as calculated: report it, no mains.** (Edges are lost from about 8.)
   4. "a look FAILED after N": write down N, restart the controller and repeat twice. **One failure in all is enough: no mains, tell the reviewer the three numbers.** Do not repeat until it passes.
   5. Do all of it once more with the controller warm, one hour after switching on.
   6. **Then the long count: `bench count night CONFIRM`,** 2,880,000 looks in 8 hours. It must end with "2880000 looks, none failed". Five minutes alone prove less than one failure in 10,000 looks, which would still allow a lock-up every 100 seconds of cooking. **Try it first with supply P off and unplugged,** only the 15 V adapter in: if it is accepted so, it may run by itself. If it needs P, somebody stays in the room, as for every step with P. Never with supply B or mains.

   Then `bringup.py set f_max_hz 50000`, build and flash again: the rest of this part is written for 50 kHz.
2. **First reset and session.** The reset must bring `latch_ok 1` with PERMIT still low until the start. In a 200 ms session probe the
   pairs R10.1 / R12.1 and R18.1 / R20.1: driver dead time 340 to 600 ns on every edge, including the first and last. Then the
   gates themselves, at the transistor leads: no moment with both gates of a leg above 2 V.
   **2a. The release of the four outputs, before any heat.** The firmware holds all four low with PERMIT already high, then lets them go at a zero of its timer (`pwm_release.h`). No document of the chip's maker says that this leaves them low
   until then. Ordinary probes on the breakout (SELV), clips on J4.2: J4.5 (A high), J4.6 (A low), J4.7 (B high), J4.8 (B low); with two channels, J4.5 first with J4.8, then with J4.6, then J4.7 with J4.8. Trigger once on J4.5 rising, 5 ms before and 0.1 ms after it on the screen, 10 ns a sample or finer around the edge. Ten sessions, since each comes at another moment of the cycle.

   | Look at | Must show |
   |---|---|
   | from PERMIT (J4.9) rising to the first edge, 2 ms or more | all four lines flat and low; no pulse of any width |
   | the first edge | J4.5 and J4.8 rise together, within 0.1 µs. J4.6 and J4.7 stay low |
   | the first pulse | 9.8 µs wide, like all after it. J4.6 and J4.7 rise 0.2 µs after it ends, never sooner |
   | every later edge of a pair | 0.2 µs or more with both lines low |
   | the end of a session | the last pulse may be short; after it all four stay low, and no pair was ever high together |

   Then the same first and last pulse at the driver outputs, R10.1 / R12.1 and R18.1 / R20.1: 340 to 600 ns with both low, in both legs. **A pulse before the first whole one, or one leg starting without the other: stop, no mains.** Send the pictures to the reviewer.
3. **Stops.** One 2000 ms session each, using the wired-out switches: open J4.10; `bench stop`; reset the controller over
   USB, **and open the switch in P's lead within 3 s, before K2 closes again**; open the left fan's speed output (acts at once in a bench session); open the right fan's (the firmware waits 5 s, longer than a session: hold each open before the start instead, which must be refused); open supply P's switch, then turn P to zero before closing it. Each must drop PERMIT and all four gates. Record the delays. If a session
   ends on its own time limit first, the case did not pass: write down that it takes longer than the session.
4. **Trip delay.** During a session switch in the 47 kΩ from TP5 to TP27 (about 89 mV, past every limit). Scope TP5,
   BUS_FAULT, TP18 and a gate. This is the hardware path alone; the firmware does not see that signal. Then the same with one 100 ms
   burst of 1.5 V peak across R39.
   **Here too: the driver's disable delay,** EDGE-TEST step 3: TP18 rising to R18.1 and R20.1 falling, 190 ns or less. Longer: never more than 20 A in the coil on this board.
5. COMMISSIONING step 2 item 5's brown-out, and item 6's timing, levels, check 1 and check 3, using the gates as fitted. A 5 ms
   BIAS_GOOD dip may stop a BENCH session, because its own check has no glitch filter; that is not a failure.

## F. First power, 50 V

Power everything off. **Remove the stand-in and close J4.13. Remove the R39 source, the TP5 resistor and its switch, and the 10 kΩ resistor.** Coil and a nominal pan
in place, supply B at 50 V and 0.5 A. Start again by rule P. Same session sequence as E.

**The coil, its leads and terminals are HOT, and resonance can put several hundred volts on them** even though supply B is
limited to 0.5 A. Supply B off and the bus under 5 V before changing a pan or touching the coil.

Before the first session, `diag power` must agree with the meter at 50 V within the recorded bound. If not, a setting was entered
wrongly.

1. COMMISSIONING step 4 items 1 to 3, and item 4 except its last sentence: first edges, zero-voltage switching, resonance map,
   phase calibration. **At 50 V, before going higher, open the 24 V supply's feed under load, five times:** the switch in supply P's lead, which is the same loop as the plugs J3, J18 and J19, about a second into a 2000 ms session with 2 A or more in the coil. Supply B stays on, so the bus stays good.
   Scope TP19 (BIAS_GOOD, to TP34), TP17 (PERMIT, to TP37) and, isolated, Q6.1 to Q6.3. TP19 must fall first, PERMIT within 40 ms after it, and the gates must stop while they still swing to 10 V or more. The console says the session ended, and a new start is refused until the feed is back.
   Nothing else stops the bridge when a thermostat opens and the mains stay good. If TP19 stays high, or BUS_FAULT was what stopped it: no mains. If the session ends before anything falls, the 24 V supply holds longer than that: open the switch earlier. P to zero before the switch is closed again (rule P).
   Up to 170 V in steps, current limit unchanged. Read the phase with `diag power` about half a
   second into a 2000 ms session. It shows how old the measurement is, and needs at least 2 A of tank current: with an empty
   coil at 50 V that may take a lower frequency or a higher voltage.
2. T1's ratio: compare TP22 with the calibrated probe on the coil lead at 5 A peak or more. 15.0 mV per amp, within 3 %.
2a. **The ringing between the bus capacitors.** By the sums C5 and C6 ring with the four small films C38 to C41 at about 1.6 MHz each time the bridge switches. That warms the films
   and nobody has measured it (`hardware/cooker-set/tank/bus_caps.txt`). Two leads, twisted, 100 mm at most, soldered beforehand to C39's pins under the board; **isolated probe, HOT**, AC coupled, 20 MHz or more.
   At 170 V, the coil at the most current the supply holds, 5 A rms or more: one picture of 20 µs, starting just before a switching. Read four things:
   - **frequency:** 1.4 to 1.75 MHz. Anything else: the board or a capacitor is not as drawn. Meter C38 to C41 before going on;
   - **V,** half the first full swing from crest to trough, after the switching spike itself, in mV;
   - **decay,** the time until the swing is down to 37 %, in µs. About 3 by the sums;
   - the step that started it: **2.83 × coil amps rms × sin(lag),** both from `diag power`.

   Work out **V ÷ step × √decay.** The sums give 320, and a film passes 20 K at 28 A from about 356. **Over 350: take the picture again and check all four readings;** their errors alone put some sound boards over it. **Still over 350: no step over 17.5 A in the coil until the electrical reviewer has seen the picture.**
   By itself it does not order the damper ([DAMPER.md](../../../hardware/cooker-set/power-s59/DAMPER.md)). 350 or less: go on,
   and the thermocouples of MAINS-S57 decide. At a small current the bridge turns over more slowly, so this may read low: it can condemn, not acquit. Write the four figures down.

   Then [EDGE-TEST.md](EDGE-TEST.md), its step 1, then 3, then 2: single pulses to 40 A with 200 MHz probes, because C55, C56, C62 and C63 are empty. **Without those probes no step over 20 A in the coil,** and TRIP-TEST waits.

   Then [TRIP-TEST.md](TRIP-TEST.md), before step 3: it needs the bench image and these settings. **If the damper is wanted, fit it before that test.**
3. Discharge, wait 60 s, confirm under 5 V before touching anything. Set the two bus-record settings back to 0 and off.

## G. The one strip-down, between F and mains

Everything that needs the clamp bar off is done here, once: the leads at the transistors' pins, at C39 and at the gate resistors come off, thermocouples and the air guide go on. After F and TRIP-TEST, before MAINS-S57.

1. All supplies off and unplugged, 60 s waited, bus under 5 V by the meter. The PS2 test lead off J19 and J1; it comes back for step 8.
2. Clamp bar off. Each transistor's shim and pad stay together in a bag with its name. Heatsink's feet loose, board up off its standoffs, **never held by a transistor.**
3. **Every test lead off, HOT and SELV, on both sides, but for two pairs that stay for mains:** the bus monitor (C6.1, C6.3) and the 24 V pair (TP4, TP26), both in shrouded sockets, tied down. C208's lead, the C6 tails and the leads on the transistors' pins, at C39 and at R10.1, R12.1, R18.1 and R20.1 are the ones that no window reaches. Clean the places, loupe on each: no bridge, no whisker.
   A SELV pair left on is dangerous too: TP18 touching its return stops leg B from being disabled, and TP20 touching its return hides every bus fault from the controller.
4. **Thermocouples, in this order, as many as the meter takes beside those on the capacitors, four at the least before part 3 of MAINS-S57.** Clean the spot, one layer of polyimide tape on it, the bead on the tape, thermally conductive epoxy that does not conduct current over it (K19 in `parts.csv`, a day to cure), the wire tied 10 mm further on.

   | | Place, x and y on the board, mm | Should read at 17.5 A | at 28 A | Why this rank |
   |---|---|---|---|---|
   | 1 | fuse F1, copper beside its clip (256, 7) | 47 | 79 | hottest by the cautious model; the wall's 15 A alone heats it |
   | 2 | relay K1, copper beside contact pin 4 (249, −15) | 57 | 75 | a bad contact shows here first |
   | 3 | bar W17, middle (75, 10); under the guide | 56 | 79 | hottest by our model in a warm kitchen |
   | 4 | supply U42, copper at its pins (14, 56) | 83 | 80 | steady heat, no guide and no bar there |
   | 5 | supply U41, the same (60, 61) | 83 | 81 | the same |
   | 6 | resistor R152, bar W28's end (192, −31) | 79 | 72 | warmest when the fans run slowly |
   | 7 | shunt R5, copper beside it (38, 15); under the guide | 55 | 77 | middle of the switching current |
   | 8 | bar W11, underneath (62, 21) | 55 | 75 | up to 9 °C more if its joint is bad |
   | 9 | (53, 9); under the guide | 55 | 78 | near W17 |
   | 10 | bar W19, end by BR1 (93, 13); under the guide | 56 | 77 | near W17 |

   Calculated for a room at 25 °C (`hardware/cooker-set/heat-1800/places.txt`), good to 10 °C at best. Four wires at most under the guide: they stand in its air.
   **They sit on copper at up to 170 V DC and 400 V peak that switches at 40 kHz, and tape and epoxy are not a protection.** So the meter runs on its battery, stands on something that insulates, touches nothing earthed, and has no USB or computer lead. Fix it where it can be read from outside. **Hands off meter and wires while the plug is in,** and after that until the bus reads under 5 V. If its figures jump about, use the one it shows within 5 s after STOP. All wires leave on the HOT side, 8 mm or more from the clamp bar, the heatsink, the shield and every low-voltage lead; those under the guide leave through its open rear end, never between its lid and the bar, and never over its edge.
5. Ohms again underneath, as in A2: W16 to W11, W16 to W12, W18 to W12, W4 to W13, over 1 kΩ. Then the board down on its standoffs.
6. The guide in, for good: notches over W17, W20 and W25, flat on all six feet, its tongue over W1. Trial fit as in A4, with the wires in it. If more than 0.4 mm is free under the bar, polyimide tape on its lid, layer on layer, until a 0.25 mm feeler just goes through: then it cannot rise.
7. Clamp by `hardware/cooker-set/bench-cooker/README.md`, each shim and pad where it was. Ohms from W1 to W20, W1 to W10 and W2 to W22, over 1 kΩ. Then all of A2 and the insulation test again.
8. The PS2 test lead back on J19 and J1.2, for the last check below.

## Not covered here

These COMMISSIONING items stay open for the reviewer: the no-pan stop (it needs a mains line signal), the firmware
tank trip's hit rate, stopping on a stalled measurement task and on swapped PWM wires (host tests only so far), BIAS_GOOD check 2,
the measurement sample rates, and the tank RMS settling time.

## Stop here

Mains work continues in [MAINS-S57.md](MAINS-S57.md), and only after the qualified reviewer has signed its first table.

Before mains: section G, whole. Only the bus monitor pair and the 24 V pair are left on. Remove the PS2 lead last: with it still on and the board powered as in C (rule P), TP18, probed through its window,
must be high with PERMIT low; with supply P then off, `diag power` must show BUS_FAULT high. Then
fit J1's cord, the three thermostat plugs (J3, J18, J19), and the F1 fuse chosen for the bench (F4's is in since A1), and repeat A2 and the insulation test. The live lead goes **through T2** before J1.1; the neutral does not.

The controller keeps the same 15 V adapter as in B to F, now plugged in after the mains stop switch, so one switch controls everything and a power cycle
clears a latched trip.

The old method tied hv_ret to PE during these tests. **Do not.** Both supplies are isolated, all probes are differential,
and a forgotten tie becomes a line-to-earth short on the first mains connection. Check with a meter that neither supply has an
internal link from its output to earth, and treat everything HOT as live.
