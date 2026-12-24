# First mains and first cook, power board s59 with R8-VIA on the bench cooker

**HOLD. No step here may start until every row of the first table is signed by the qualified reviewer.** Written from the design and host tests;
nothing here has been run. It replaces COMMISSIONING.md steps 5 to 10 for one purpose: boiling 1 to 2 litres of water on the bench cooker at
the 17.5 A ceiling, then raising the ceiling to the 28 A that 1800 W needs (part 3). It releases nothing else. COMMISSIONING.md still stands for the product, other pans and 132 V.

## The reviewer signs first

| # | Item | Signed |
|---|---|---|
| 1 | BENCH-S57 A to F passed, with the readings in `hardware/cooker-set/bringup.json` | |
| 2 | The bus error bound for mains (`mains_bound_uv`), with temperature and drift added to D1's | |
| 3 | The hardware trip test at 180 A or more has passed (recommended as required: `OPEN.md` R2). **No method is written yet and it needs a pulse rig, so this row cannot be signed today.** `bringup.py` refuses every cook image without `trip_test_a` of 180 or more | |
| 4 | The rows R0 to R11 in `hardware/cooker-set/OPEN.md` | |
| 5 | The soft start on the board, the two mains leads at T2 and J1 (own sleeves, tied down), covers, earth, fuse, stop switch, coil sensor insulation, as built. **The thermal cutoffs only remove the 24 V: the board stays connected to the mains, and nothing notices a relay K1 that has welded shut** | |
| 6 | Which COMMISSIONING.md items may stay open for this use: the inlet estimator error (7), endurance (8), the per-pan loop (9a) and the physical fault injections (9) | |
| 7 | Before part 3 only: the three raised limits (15 A from the wall, 28 A in the coil, 30 degrees of lag), with part 2's readings in hand. Recorded as `reviewer_raised`. Until then the image holds 13.5 A, 17.5 A and 45 degrees | |

COMMISSIONING.md's rule for a commissioned image is a signed record. Here the record is `bringup.json`, `reviewer_mains` is the signature, and `bringup.py`
refuses the cook image without them.

## Mains path

Outlet → GFCI → stop switch → isolation transformer → variable transformer → lamp limiter with bypass → power meter → box inlet → T2 → J1. The 15 V adapter plugs in
straight after the stop switch, ahead of the isolation transformer, so its voltage does not follow the variable transformer.

A second person is present. **Before touching anything: stop switch off, wait 60 s, then read the bus monitor pair with a meter. It must be under 5 V.**
Do not rely on `diag power` for this: the controller goes off with the same switch. Never above 126 V.

## 1. No power stage: `inhibited` image

1. Every test lead except the bus monitor pair, HOT and SELV, the stand-in and the 10 kΩ resistor are gone; J4.13 is closed. Insulation test and earth check repeated. Covers on. Fuse in. J3's cutoff
   connected. J14 to J16 cable in. Meter from F1's clip nearest the heatsink to RV1's lead nearest J1: 33 to 45 Ω, or K1 is welded: stop.
2. Lamp in circuit, variable transformer at zero, pan with water on. Switch on. The panel says `SETUP IMAGE: NO HEATING`.
3. Raise slowly to 120 V. The relay K1 clicks once, somewhere under 100 V, when the 24 V comes up. It must not chatter: if it does, switch off. The lamp may flash, then goes dark. If it stays lit: switch off.
   **Then, before any START,** with the isolated meter: 24 V present (TP4 to TP26, 22.8 to 25.2 V) and under 0.1 V AC and DC across R147. More means K1 has not closed, and
   the first heating would open F3, which is soldered. No 24 V with 170 V on the bus means the cutoff loop on J3 is open.
4. `diag power` within 5 V of the meter on the bus monitor pair (add 2 % for its resistors), near 170 V; BUS_FAULT 0. The meter shows only standby power.
5. With an isolated probe, measure the line zero against the LINE_ZC pulse centre: within 250 µs. Enter nothing if it is; otherwise stop, because
   `bringup.py` does not set that offset.
6. Variable transformer at 120 V, lamp bypassed: use the stop switch three times, a minute apart. With the isolated probe on the bus, the peak must stay below 217 V
   (about 170 V expected). K1 must click about 1.5 s after each switch-on.
7. Switch off and time the bus down to 5 V on the meter. Over 60 s: stop, the wait above is too short.

## 2. First heat: `cook` image

The firmware needs 100 to 140 V. Below that it waits and says so; once armed, leaving that range trips it until a power cycle.
So bypass the lamp and set 120 V **before** the controller's first arming.

0. **Iron or magnetic steel pans only. Never aluminium or copper, at any step:** 150 to 210 A in the first cycles, more at the worst tolerances (`hardware/cooker-set/tank/start_peak.txt`), with only the hardware trip to save the transistors.
1. **Empty glass.** Press START. It must stop by itself within about 6 seconds and report no pan. Meter: no sustained power.
2. **Pan with 1 litre.** Press START, let it run 10 seconds, press STOP. Tank current 17.5 A or less, wall current 15 A or less, no fault.
   `diag power` must call the wall current `ok`. Record the figure after **"before trim"** and the power meter's current together, at the highest current this step reaches: they are `wall_raw_a` and `wall_true_a`. Never use the first figure: it already holds the last trim, and a second trim worked out from it would undo the first.
   A trip at once: read `diag power`. A current-direction trip means C1 of BENCH-S57 was wrong; stop.
3. **Each stop, once, while heating:** STOP; lift the pan; lift the knob; open board fan 1's tach switch; open
   board fan 3's tach switch (the bench switches, reused; no hands near plugs). The middle fan's stop was proved in BENCH-S57. Then the stop switch, last.
   Each must end heating, within about 6 seconds for the fans. Closing a tach switch again must **not**
   restart it. After a fan fault, switch off and on.
4. **Five minutes,** then stop and check by thermocouple: coil, heatsink, the back edge of BR1's case (stop above 123 °C), the hottest resonant capacitor, J1's screws. Coil under its limit, heatsink under
   80 °C, capacitor no more than 20 °C above the air and under 105 °C, no smell, no discoloration. The readings must agree with `diag status` within 6 °C.
5. **Boil 1 litre,** checking every 5 minutes. Then 2 litres. Record power, time and the temperatures.

When 5 passes, the bench cooker does its first job: switch on, press START, boil water, attended.

## 3. Up to full power

Only with row 7 signed, `wall_true_a` and `wall_raw_a` recorded, and the bench proof that switching stays clean at 30 degrees of lag (BENCH-S57 F1).
The first run at each step has the second person at the stop switch.

1. The wall-sensor trim must be taken again whenever the wall current passes 12 A for the first time; a trim at low current is worth less. First record the 17.5 A step: `bringup.py step 17.5 coil= sink= cap= cap_air= br1= other= under= wall=`. Then `reviewer_raised`. Set `tank_a` to 20, have it released (`reviewer_mains`, again at each step), build, flash, repeat 2.4 and record the step. Then 22, 24, 26 and 28. `bringup.py` refuses a skipped step, a passed limit, and a trim taken below 12 A once more has flowed.
2. At each step stop, and go no higher, if: the coil is over 120 °C; the heatsink over 75 °C; any capacitor over 100 °C, or 20 °C above its air;
   BR1's back edge over 123 °C; K1, F1's clips, J1 or any board copper over 100 °C; the air under the board over 45 °C; the power meter over 15.0 A at any time.
3. **H1:** at 28 A with the reference pan and 3 litres of water, ten minutes. The meter before the box, **with the 15 V adapter on the same meter**, must hold 1710 W or more and never pass 15.0 A.
4. **H2:** the same for each other suitable pan you have: 1200 W or more.

Every temperature behind these steps is calculated. If one is reached early, that is the finding: write it down and lower `tank_a`.
