# First mains and first cook, power board s58 with R8-VIA on the bench cooker

**HOLD. No step here may start until every row of the first table is signed by the qualified reviewer.** Written from the design and host tests;
nothing here has been run. It replaces COMMISSIONING.md steps 5 to 10 for one purpose: boiling 1 to 2 litres of water on the bench cooker at
the 17.5 A ceiling. It releases nothing else; 1200 W needs the 24 A steps in COMMISSIONING.md afterwards. Those steps still stand for the product, higher current, other pans and 132 V.

## The reviewer signs first

| # | Item | Signed |
|---|---|---|
| 1 | BENCH-S57 A to F passed, with the readings in `hardware/cooker-set/bringup.json` | |
| 2 | The bus error bound for mains (`mains_bound_uv`), with temperature and drift added to D1's | |
| 3 | The hardware trip test at 160 A or more has passed (recommended as required: `OPEN.md` R2). **No method is written yet and it needs a pulse rig, so this row cannot be signed today** | |
| 4 | The rows R0 to R11 in `hardware/cooker-set/OPEN.md` | |
| 5 | The soft start (`hardware/cooker-set/soft-start`), the capacitor board, covers, earth, fuse, stop switch, coil sensor insulation, as built | |
| 6 | Which COMMISSIONING.md items may stay open for this use: the inlet estimator error (7), endurance (8), the per-pan loop (9a) and the physical fault injections (9) | |

COMMISSIONING.md's rule for a commissioned image is a signed record. Here the record is `bringup.json`, `reviewer_mains` is the signature, and `bringup.py`
refuses the cook image without them.

## Mains path

Outlet → GFCI → stop switch → isolation transformer → variable transformer → lamp limiter with bypass → power meter → soft start → J1. The 15 V adapter plugs in
straight after the stop switch, ahead of the isolation transformer, so its voltage does not follow the variable transformer.

A second person is present. **Before touching anything: stop switch off, wait 60 s, then read the bus monitor pair with a meter. It must be under 5 V.**
Do not rely on `diag power` for this: the controller goes off with the same switch. Never above 126 V.

## 1. No power stage: `inhibited` image

1. Every test lead except the bus monitor pair, HOT and SELV, the stand-in and the 10 kΩ resistor are gone; J4.13 is closed. Insulation test and earth check repeated. Covers on. Fuse in. J3's cutoff
   connected; J11 blocked.
2. Lamp in circuit, variable transformer at zero, pan with water on. Switch on. The panel says `SETUP IMAGE: NO HEATING`.
3. Raise slowly to 120 V. The soft start's two relays click in by about 75 V; below that the board gets nothing. Neither may chatter: if one does, switch off. The lamp may flash, then goes dark. If it stays lit: switch off.
4. `diag power` within 5 V of the meter on the bus monitor pair (add 2 % for its resistors), near 170 V; BUS_FAULT 0. The meter shows only standby power.
5. With an isolated probe, measure the line zero against the LINE_ZC pulse centre: within 250 µs. Enter nothing if it is; otherwise stop, because
   `bringup.py` does not set that offset.
6. Variable transformer at 120 V, lamp bypassed: use the stop switch three times, a minute apart. With the isolated probe on the bus, the peak must stay below 217 V
   (210 V calculated). K1 must click before K2 each time.
7. Switch off and time the bus down to 5 V on the meter. Over 60 s: stop, the wait above is too short.

## 2. First heat: `cook` image

The firmware needs 100 to 140 V. Below that it waits and says so; once armed, leaving that range trips it until a power cycle.
So bypass the lamp and set 120 V **before** the controller's first arming.

0. **Iron or magnetic steel pans only. Never aluminium or copper, at any step:** about 160 A at the first cycles, with only the hardware trip to save the transistors.
1. **Empty glass.** Press START. It must stop by itself within about 4 seconds and report no pan. Meter: no sustained power.
2. **Pan with 1 litre.** Press START, let it run 10 seconds, press STOP. Tank current 17.5 A or less, inlet 13.5 A or less, no fault.
   A trip at once: read `diag power`. A current-direction trip means C1 of BENCH-S57 was wrong; stop.
3. **Each stop, once, while heating:** STOP; lift the pan; lift the knob; open the coil fan's tach switch; open the
   board fan's tach switch (the bench switches, reused; no hands near plugs). Then the stop switch, last.
   Each must end heating, within about 6 seconds for the fans. Closing a tach switch again must **not**
   restart it. After a fan fault, switch off and on.
4. **Five minutes,** then stop and check by thermocouple: coil, heatsink, the back edge of BR1's case (stop above 123 °C), the hottest resonant capacitor, J1's screws. Coil under its limit, heatsink under
   80 °C, capacitor no more than 20 °C above the air and under 105 °C, no smell, no discoloration. The readings must agree with `diag status` within 6 °C.
5. **Boil 1 litre,** checking every 5 minutes. Then 2 litres. Record power, time and the temperatures.

When 5 passes, the bench cooker does its one job: switch on, press START, boil water, attended.
