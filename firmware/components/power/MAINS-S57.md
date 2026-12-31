# First mains and first cook, power board s59 with R8-VIA on the bench cooker

**HOLD. No step here may start until every row of the first table is signed by the qualified reviewer.** Written from the design and host tests;
nothing here has been run. It replaces COMMISSIONING.md steps 5 to 10 for one purpose: boiling 1 to 2 litres of water on the bench cooker at
the 17.5 A ceiling, then raising the ceiling to the 28 A that 1800 W needs (part 3). It releases nothing else. COMMISSIONING.md still stands for the product, other pans and 132 V.

## The reviewer signs first

| # | Item | Signed |
|---|---|---|
| 1 | BENCH-S57 A to G passed (G: test leads off, thermocouples on, air guide in, clamped and tested again), with the readings in `hardware/cooker-set/bringup.json`, **the pictures of the outputs' release (E2a) and of BIAS_GOOD stopping the bridge under load (F1)** | |
| 2 | The bus error bound for mains (`mains_bound_uv`), with temperature and drift added to D1's | |
| 3 | The hardware trip test at 180 A or more has passed (`OPEN.md` R2), by [TRIP-TEST.md](TRIP-TEST.md), which the reviewer agrees to first. `bringup.py` refuses every cook image without `trip_test_a` of 180 or more | |
| 3a | **Needed for every step over 20 A in the coil, all five** ([EDGE-TEST.md](EDGE-TEST.md), top): its step 1 passed to 40 A; its short step 2 passed; the driver's disable delay 190 ns or less, no exception; the current-direction detector shown to stop the bridge; **and the reviewer's written yes to the gap that is left** (`OPEN.md` R29): a hard edge at 170 V is not tested and may not finish. With the pictures. Its step 5 before 22 A | |
| 4 | The rows R0 to R11 in `hardware/cooker-set/OPEN.md` | |
| 5 | The soft start on the board, the two mains leads at T2 and J1 (own sleeves, tied down), covers, earth, fuse, stop switch, coil sensor insulation, as built. **The thermal cutoffs only remove the 24 V: the board stays connected to the mains, and nothing notices a relay K1 that has welded shut** | |
| 6 | Which COMMISSIONING.md items may stay open for this use: the inlet estimator error (7), endurance (8), the per-pan loop (9a) and the physical fault injections (9) | |
| 7 | Before part 3 only: the three raised limits (15 A from the wall, 28 A in the coil, 30 degrees of lag), with part 2's readings in hand. Recorded as `reviewer_raised`. Until then the image holds 13.5 A, 17.5 A and 45 degrees | |

COMMISSIONING.md's rule for a commissioned image is a signed record. Here the record is `bringup.json`, `reviewer_mains` is the signature, and `bringup.py`
refuses the cook image without them.

## Mains path

Outlet → GFCI → stop switch → isolation transformer → variable transformer → lamp limiter with bypass → power meter → box inlet → T2 → J1. The 15 V adapter plugs in
straight after the stop switch, ahead of the isolation transformer, so its voltage does not follow the variable transformer.

**Dark is not off.** With the adapter out, or with F4 or a thermostat open, the panel and the 24 V are dead while the bus, about 170 V, the coil, its leads and most of the board are live through F3 and R147. There is no lamp for it.

A second person is present. **Before touching anything: stop switch off, wait 60 s, then read the bus monitor pair with a meter. It must be under 5 V.**
Do not rely on `diag power` for this: the controller goes off with the same switch. **Without the monitor pair: pull the plug, wait 10 minutes, then meter the bus.** Never above 126 V.

## 1. No power stage: `inhibited` image

1. BENCH-S57 G is done: `top_guide` in under the clamp bar with its tongue over W1, thermocouples on, bars of different nets read over 1 kΩ. Every test lead except the bus monitor pair and the 24 V pair (TP4, TP26), HOT and SELV, the stand-in and the 10 kΩ resistor are gone; J4.13 is closed. Insulation test and earth check repeated. **L and N at J1, plug pulled, F1's fuse out:** from the inlet's L pin to F1's clip nearest J1 under 1 Ω, from its N pin to that clip open. Swapped, everything works and the fuse sits in the neutral. Covers on.
   **A strip of paper at each opening, fans running on the adapter alone:** drawn in where air enters, blown out where it leaves, for both fans. A fan fitted backwards has the right speed, and the program does not find it. F1's and F4's fuses in. The thermostats' three plugs on J3,
   J18 and J19. J14 to J16 cable in: it carries the wall sensor and relay K2's coil. Meter from F1's clip nearest the heatsink to RV1's lead nearest J1: 33 to 45 Ω, or K1 is welded: stop. The isolated meter on the **24 V pair: TP4 (24 V) and TP26 (its return), under the board,** soldered since BENCH-S57 A4, in shrouded sockets; plugged in now, with the mains off. **Not on TP60:** it lies 2 mm from R153, which is at 160 to 195 °C.
2. Lamp in circuit, variable transformer at zero, pan with water on. Switch on. The panel says `SETUP: NO HEATING`. **If it says `STAGE NOT RELEASED`,** this controller was never told that the power stage is sound, and K2 stays open: BENCH-S57 B2a.
3. Raise slowly to 120 V. This image never raises RUN_EN and never drives the gates, but it does close relay K2, which lets the mains reach the 24 V supply. It first shows for 3.3 s that K2 is open, then closes it; if no 24 V comes within 30 s it opens again
   and tries once more 10 s later. So K2 may click several times on the way up. **With K2 closed and 80 V or more, the relay K1 clicks once, up to 2 s later; at 120 V both must have clicked within 20 s.** K1 must not chatter: if it does, switch off. The lamp may flash, then goes dark. If it stays lit: switch off.
   `diag stage` must say `K2 closed`. **Then, before any START,** with the isolated meter: 22.8 to 25.2 V from TP4 to TP26, and under 0.1 V AC and DC across R147. More means K1 has not closed, and
   the first heating would open F3, which is soldered. No 24 V with 170 V on the bus means the 24 V supply's feed is open: F4's fuse, a plug off J3, J18 or J19, a thermostat, or K2. `RELAY K2 STUCK CLOSED` on the panel or in `diag stage`: the 24 V was there with K2 told to be open. Stop.
4. `diag power` within 5 V of the meter on the bus monitor pair (add 2 % for its resistors), near 170 V; BUS_FAULT 0. The meter shows only standby power.
5. With an isolated probe, measure the line zero against the LINE_ZC pulse centre: within 250 µs. Enter nothing if it is; otherwise stop, because
   `bringup.py` does not set that offset.
6. Variable transformer at 120 V, lamp bypassed: use the stop switch three times, a minute apart. With the isolated probe on the bus, the peak must stay below 217 V
   (about 170 V expected). At each switch-on the controller starts too: K2 must click after about 4 s and K1 up to 2 s after it, once each. K1 clicking without K2, or before it, means K2 is stuck closed: stop.
7. Switch off and time the bus down to 5 V on the meter. Over 60 s: stop, the wait above is too short.

## 2. First heat: `cook` image

The firmware needs 100 to 140 V. Below that it waits and says so; once armed, leaving that range trips it until a power cycle.
So bypass the lamp and set 120 V **before** the controller's first arming.

0. **Iron or magnetic steel pans only. Never aluminium or copper, at any step:** 150 to 210 A in the first cycles, more at the worst tolerances (`hardware/cooker-set/tank/start_peak.txt`), with only the hardware trip to save the transistors.
   **Before the first START,** at `READY`: hold STOP down for 6 seconds, then BACK, then push the knob down for 6 seconds. The panel must name that control after 5 (`STOP IS HELD OR WET`, `KNOB IS PRESSED DOWN`), and no heat may start. The loud sounder is silent.
1. **Empty glass.** Press START. It must stop by itself within about 6 seconds and report no pan. Meter: no sustained power.
2. **Pan with 1 litre.** Press START, let it run 10 seconds, press STOP. Tank current 17.5 A or less, wall current 15 A or less, no fault.
   `diag power` must call the wall current `ok`. Record the figure after **"before trim"** and the power meter's current together, at the highest current this step reaches: they are `wall_untrimmed_a` and `wall_meter_a`. Never use the first figure: it already holds the last trim, and a second trim worked out from it would undo the first.
   The meter must read **true rms**, harmonics to 1 kHz included, and carry the board's current only (the adapter plugs in ahead of it). **Enter its figure as it stands, and its own stated error by itself** (`wall_error_a`): at 12.50 A
   with a meter good to 0.5 %, 12.50 and 0.063. The program adds the error for the trim, and takes it off where at least 12 A must have flowed. The firmware's 2 % does not cover the meter. Take the pair again warm, at the end of step 5, and keep that one.
   A trip at once: read `diag power`. A current-direction trip means C1 of BENCH-S57 was wrong; stop.
3. **Each stop, once, while heating:** STOP; lift the pan; lift the knob; open the left fan's
   speed switch; open the right fan's (the bench switches, reused; no hands near plugs). Then the stop switch, last.
   Each must end heating, within about 6 seconds for the fans. Closing a tach switch again must **not**
   restart it. After a fan fault, switch off and on. **At the fan's fault the loud sounder J17 must sound** (it is silent in every normal state), and the panel must name the right fan.
4. **Five minutes,** and at the end, still heating, `diag status`: write down power, coil current, room, heatsink, air and coil. A bead lying loose reads a believable 25 to 45 °C for ever, and **the program does not notice a loose heatsink or air bead.** At full power the sums say heatsink 20 to 25 °C and air about 10 °C over the room; at 15 A the heatsink only about 7. **A heatsink bead that has not risen, or that differs by over 8 °C from a thermocouple beside it: stop.** Then stop and check by thermocouple: coil, heatsink, the back edge of BR1's case (stop above 123 °C), the copper beside relay K1's contact pins (stop above 100 °C), the hottest resonant capacitor, **C5 and C6, and each of the four small films C38 to C41**, the places of BENCH-S57 G4 (HOT, by the thermocouples fitted there, hands off; none over 100 °C), J1's screws. Coil under its limit, heatsink under
   80 °C, capacitor no more than 20 °C above the air and under 105 °C, no smell, no discoloration. **C5 and C6: the air round them at most 70 °C,** and neither over 20 °C above it: by the sums 11 to 14, in the worst case 21. **C38 to C41: none over 20 °C above the air beside it, at every step from 17.5 A.** By the sums they reach 7 at 17.5 A and 14 to 20 at 28 A, but how strongly they ring at 1.6 MHz is not sure: 41 in the worst case tried. **The first of them over 20: no higher step** until the damper is fitted (`hardware/cooker-set/power-s59/DAMPER.md`); then take the step again. (`hardware/cooker-set/tank/bus_caps.txt`) The readings must agree with `diag status` within 6 °C, **except the coil's:** put its thermocouple on the middle turns of the **inner** section, the hottest place. The coil's own sensor sits between the two sections and reads less there. Note both at the same moment.
   **While it runs,** the isolated meter on AC millivolts from F1's clip nearest the heatsink to RV1's lead nearest J1 reads relay K1's contact and a little copper. Over 8 mV for each ampere from the wall (120 mV at 15 A), stop: the copper there is worked out for no more.
5. **Boil 1 litre,** checking every 5 minutes. Then 2 litres. Record power, time and the temperatures.

When 5 passes, the bench cooker does its first job: switch on, press START, boil water, attended.

## 3. Up to full power

Only with row 7 signed, `wall_meter_a`, `wall_error_a` and `wall_untrimmed_a` recorded, item 1's cold and hot comparison passed (`wall_drift`), and the bench proof that switching stays clean at 30 degrees of lag (BENCH-S57 F1).
The first run at each step has the second person at the stop switch.

**Where the first runs at each step are made: a room at 25 °C or less, both fans at full speed,** seen in `diag status` before START and again while it heats. The copper has room for one thing wrong, not for two. By our sums, limit 105 °C:

| Two things wrong together | Our model | The reviewer's, cautious |
|---|---|---|
| 40 °C kitchen, fans at 80 %, and 16.5 A from the wall with 29.4 A in the coil | 110, at F1 | 115, at F1 |
| 40 °C kitchen, fans at 80 %, and relay K1's contact at 10 mΩ | 112, at K1 | 111, at K1 |
| for comparison, nothing wrong, 28 A in a 25 °C room | 81 | not run |

So the steps go up only as the thermocouples allow. **After each step, before the next: take each place's rise over the room, times (next current ÷ this one)², plus 40. All under 105: go on. One at 105 or over: stop there,** and find out why; that place would be too hot in a warm kitchen. (F1 and K1 follow the wall's current: take its amps for them. U41, U42 and R152 give off the same heat at every step: rise plus 40, no factor.) No limit below is changed by this.
`bringup.py step` works this out for each place by its name, prints it, and refuses the next step where one reaches 105; for F1, K1 and J1 it takes the wall's current to grow with the coil's squared, to 15 A at most. So enter each reading under its own place: the same 83 °C at 17.5 A lets U42 go on (98) and stops W17 (115.8).
**A step or check that fails is entered like any other.** The program keeps it in its log, takes back the last good reading, every higher step and the releases that rested on it, and asks what was found and changed (`bringup.py cause`) before it may be tried again. Steps and the wall comparison count only for the board and the firmware they were made with.

**No step over 20 A in the coil,** until H37 in `hardware/cooker-set/OPEN.md` is closed, **and none at all over 20 A on a board marked R2 or without `top_guide`,** the printed air guide beside the transistors' pins: by the sums R2's copper passes 105 °C from 24.5 A on in a 35 °C kitchen, and from 22 A in a 40 °C one with slow fans. R3 with the guide stays at 104 or less at 28 A in both. **None over 20 A either before all five points of row 3a are signed,** the driver's delay of 190 ns or less and the reviewer's written yes to the untested hard edge among them, **and none at 22 A or more before [EDGE-TEST.md](EDGE-TEST.md) step 5.** At 20 A the four transistors and R10, R12, R18 and R20 must be as warm in one leg as in the other. **After that, none over 26 A while the kitchen is over 35 °C,** until H35 is closed. Read the room beside the cooker before each step.

1. **Gate before any run that may reach 15 A: the wall sensor cold and hot.** The capacitor in its input filter (C72) may change by 15 % with temperature; that alone would let the cord carry about 15.3 A.
   Still at 17.5 A in the coil and 13.5 A from the wall, with the image that holds the trim. Leave the cooker off and open to the room for two hours. Heat the same pan of water at the highest setting and note, at the first
   steady reading, then after 5, 10, 20 and 30 minutes, the meter's current **plus its stated error** and the board's own trimmed wall current (the first figure of `diag power`), the two together. Divide the first by the second each time.
   **Pass: every ratio is 1.010 or less.** Enter the highest: `bringup.py set wall_drift`. It refuses a higher one, `reviewer_raised` without it, and every coil limit over 17.5 A without it.
   **Fail: this board gets no 15 A.** It stays at 13.5 A until C72 is changed (`OPEN.md`, Housekeeping). A new trim does not cure it. A new trim, for any reason, clears `wall_drift`: repeat this at the current step.
   The wall-sensor trim must be taken again whenever the wall current passes 12 A for the first time; a trim at low current is worth less. First record the 17.5 A step: `bringup.py step 17.5` with every place it asks for, the room, and the photo's name (`bringup.py` without words lists them). Then `reviewer_raised`. Set `tank_a` to 20, have it released (`reviewer_mains`, again at each step), build, flash, repeat 2.4 and record the step. Then 22, 24, 26 and 28; over 20 A it also asks for the five points of row 3a, EDGE-TEST step 5, H37 and the air guide, each by itself, and a board marked R3 or later. `bringup.py` refuses a skipped step, a passed limit, and a trim taken below 12 A once more has flowed.
   **Then check the trim on a second, different load** at 12 A or more: another kind of pan (thin steel after cast iron). The same ratio must be 1.010 or less there and at the end of every step's five minutes. If not, stop: the
   current's shape or the filter's capacitor is not what `hardware/cooker-set/tank/wall_wave.txt` assumes, and the cord could carry over 15 A.
   **The coil sensor's stop (`coil_max_c`) is 105 °C until the first step is recorded.** After it, `bringup.py` allows at most 130 less 10, less what the inner turns ran over the sensor grown to the next current's trip, and never over 115. It prints the figure at each step and refuses more. The 10 are for cooling that gets weaker later. **Changing `coil_max_c` clears the reviewer's releases:** settle it before asking for the next one.
2. At each step stop, and go no higher, if: the coil's inner turns are over 120 °C by the thermocouple; the heatsink over 75 °C; any capacitor over 100 °C, or 20 °C above its air; the air round C5 and C6 over 70 °C, that beside C38 to C41 over 69 °C;
   BR1's back edge over 123 °C; K1, F1's clips, J1 or any board copper over 100 °C; the air under the board over 45 °C; the power meter over 15.0 A at any time.
3. **H1:** at 28 A with the reference pan and 3 litres of water, ten minutes. The meter before the box, **with the 15 V adapter on the same meter**, must hold 1710 W or more and never pass 15.0 A.
4. **H2:** the same for each other suitable pan you have: 1200 W or more.

Every temperature behind these steps is calculated. If one is reached early, that is the finding: write it down and lower `tank_a`.
