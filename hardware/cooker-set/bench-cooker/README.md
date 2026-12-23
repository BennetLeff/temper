# Bench cooker for board set s57

An open test cooker on a wooden base, using the locked boards and a real coil, glass, pan and sensors. The product enclosure waits.

**Status: designed and priced, not built. Nothing here is released for ordering or mains.** Every current, temperature and
coil value below is calculated or taken from earlier design work. No part has been measured.

![Plan view](layout.svg)

| File | What it holds |
|---|---|
| `parts.csv` | the one parts list: every price has a basis (quote, read or estimate), a date and a source |
| `wiring.csv` | every board connector, contact by contact, with its mating part and lead length |
| `check_cooker.py` | checks the wiring against the four boards, checks the layout, adds up the parts; result in `summary.txt` |
| `factory_br1.py` | how the heatsink fits when the factory solders BR1; answer in `br1.txt` |
| `make_order.py` | writes `order/`: the power board's order files with BR1, RV1 and the fuse clips added |
| `../bringup.py` | keeps your readings, works out the settings, builds and flashes each firmware image |
| [`../OPEN.md`](../OPEN.md) | what is still open and who decides |

## Using it, once built and released for mains

1. Pan with 1 to 2 litres of water on the glass, knob on the panel.
2. Turn the mains switch on. The panel says `PRESS START` after a few seconds, or says what is missing.
3. Press START once. It tests itself, finds the pan and heats. In the model, water boils in 8 to 25 minutes, depending on
   the amount and on the power the pan really takes.
4. STOP, lifting the pan or lifting the knob ends it. For the next pan, press START again. After a latched trip, turn the switch off and on.

`firmware/test/test_bench_cooker.c` runs steps 2 to 4 through the real control code against a model of the pan and sensor. The
old settings failed that model: a fixed 10-minute limit stopped most pans of 1.5 to 2 kg with a fault before they boiled.
A pan that boils dry, or starts empty, settles near the 100 °C target and peaks at 193 °C in the model. **It is a model.** Stay with it.

## Cost

See `summary.txt` for the totals. Four lines have no price: the fuse clips, the controller, the panel with its knob tab, and shipping with duty.
The meters and supplies cost more than the cooker if bought. Borrow or rent them.

## Decisions, 2026-12-22

1. **Coil: try a bought one first, wind one if it fails.** A portable 1800 W cooktop costs about $51 to $98. It supplies the glass
   in any case, and a coil that may suit. Its values are unknown, so it must pass the test below. If not, build the R1 coil in
   `output/temper-coil-r1` (about $680 to $1,120 more; the procedure and former files are ready). Its printed former is for winding practice and
   inductance only. Cooking needs the machined G11 former, which has not been quoted.
   **Use the donor whole if it fits:** strip out its electronics and fan, and keep its shell, glass, coil mount and gap. That replaces
   the wooden coil frame, foam seat and coil alignment. Its two coil leads come out to J2 and J5.
2. **Pan sensor: under undrilled glass for now.** The product's sprung sensor through an 18 mm hole needs custom parts and drilled
   glass-ceramic. The bench uses a flat Pt100 pressed up against the glass in the coil's eye. It is slow and reads low
   (`output/temper-r33-studies/08-undrilled-glass-sensor` in the main checkout: 12 to 46 °C low at 200 °C). **So: water only, no oil, no frying.**
   It can prove boiling and simmering. It cannot prove temperature control or frying.
   The bench image (`TEMPER_BENCH_COOKER`) holds the target at 100 °C or less and stops at 130 °C as read.
3. **Heatsink: `bench-sink-r1` plus the plate in item 4**, in `zapote/power-stage-120v/validation-results/11-candidates`. It is calculated to hold
   17.5 A by natural convection up to 30 °C room temperature. Its old steps that tie hv_ret to earth, or leave BR1 off for the low-voltage tests, are replaced by
   `BENCH-S57.md`.
4. **BR1, RV1 and the fuse clips: JLCPCB fits them**, using the files in `order/`. BR1 could not be factory-fitted before because it could stop
   the heatsink short of the transistors. A 2 mm aluminium plate behind the transistors only, and thermal putty behind BR1 and on both faces of the strip there, removes that:
   the putty gap is 0.47 to 4.46 mm, so BR1 never touches first, and BR1 is calculated at 130 °C or less with the heatsink at its 80 °C
   limit (`br1.txt`). You then solder nothing permanent on the power board, and need no board preheater. If JLCPCB declines a part, it goes back to you.
5. **Three small fans, always at full speed.** One blows across both faces of the power board, because at 17.5 A the resonant capacitors
   are at their self-heating limit in still air. One blows on the heatsink fins from 40 mm behind. An 80 mm fan at the front blows under the glass
   on the coil; it replaces a blower that is hard to buy. If the board fan or coil fan stops, heating ends with a fault and does not resume by itself. It cannot see the heatsink
   fan, which plugs into the board fan; the 80 °C heatsink limit covers that, and BR1 is calculated at that limit. Whether 80 mm is enough for the coil is unmeasured; the coil limit covers that.
6. **15 V from a plug-in adapter after the stop switch, not from the power board.** This removes the mains lead to J11, the supply under the cover,
   and the bench supply for the controller after the first power-up. One switch
   controls everything, so switching off and on also clears a latched trip.
7. **Tank current stays at 17.5 A.** Earlier work estimates about 650 W to 1.0 kW into an ordinary iron or steel pan. This cooker will not reach 1800 W.
8. **Food probe (J9) stays empty.** Its plug also fits J3, so label J3's lead.

## Layout rules

- Position everything from the power board's rear left corner, as in `check_cooker.py`. The base is 620 × 750 mm, 18 mm birch.
- The boards sit at least 155 mm from the coil's centre, as in the coil study.
- **Red parts are at mains potential whenever power is on, including the coil, its leads and its terminals.** Resonance puts several
  hundred volts on the coil. The heatsink is earthed.
- Covers: a tall polycarbonate box over the power board, heatsink and fans, stepping down to 70 mm at the front so a wide pan clears it;
  a low part over the board's front tongue, because the glass passes over it; a skirt around the coil, with an opening for the
  coil fan at the front and a grille for the exhaust on the right, away from the electronics. All are held by nylon screws, so opening one needs a tool. Vents are behind the heatsink fan,
  on the board fan's side and on the far side, never on top, too small for a finger.
- The glass stands on a wooden frame with high-temperature silicone foam, 4.7 mm above the winding. The
  wound coil's centre lead crosses 3.6 mm above it, so less than 4.7 mm would rest the glass on a live lead. For a donor coil, use its own cooktop's gap. A raised silicone lip keeps a
  boil-over off the electronics. Pan limits: base up to 260 mm, widest part up to 320 mm.
- The adapter's jack is at the left edge, away from the mains side.
- The panel stands on 30 mm supports, because its J7 plug is underneath.
- **J3 (thermal cutoff) and J11 take the same plug, and the cutoff on J11 shorts the mains.** Glue an empty housing into J11, which is live
  and unused. Keep the cutoff's lead too short to reach it.
- Coil and sensor leads leave the coil on opposite sides. The sensor leads drop straight down through the eye.
- Earth: one stud at the rear of the base. The cord's earth, J6 and the heatsink go there. Nothing on the mains side is ever tied to it.

## Mains path (only after the qualified review)

20 A outlet → 20 A GFCI → stop switch → isolation transformer → variable transformer → lamp limiter → power meter → J1.
The 15 V adapter plugs in straight after the stop switch.

- The stop switch breaks both wires and sits at the front edge, away from the pan.
- **The transformer listed needs a 20 A outlet (5-20).** Never change its plug. Confirm that its output is not bonded to earth.
- The GFCI does not protect anyone from the cooker, because it is ahead of the isolation transformer.
- The listed variable transformer stops at 130 V, so COMMISSIONING's 132 V points need another one or a smaller claim.

## Coil test, before any board is connected

Open the donor only when it has been unplugged for ten minutes, and measure its large capacitor below 5 V first.
Measure with the coil on its frame, away from metal, then with the reference pan on the glass.
For 40 kHz, put a known 0.33 µF film capacitor in series and find the resonant frequency with a signal source and scope.

| Check | Pass | If it fails |
|---|---|---|
| Inductance alone, 10 kHz | 63 to 88 µH | reject |
| Inductance with the cast-iron pan, 100 kHz | 41.5 µH or more | normal for a good coil: it reads lower than at 40 kHz. Measure near 40 kHz and reject only if that is below 41.5 µH |
| Pan ÷ no pan, near 40 kHz | 0.47 to 0.77 | do not use without a design check |
| DC resistance at 25 °C, four-wire | 0.100 Ω or less | reject |
| AC resistance at 40 kHz, ring-down | 0.193 Ω or less at 25 °C | reject |
| Size and leads | fits the glass; leads reach J2 (160 mm) and J5 (305 mm) | extend only with a crimped, sleeved joint clear of glass and wood, and show the reviewer |
| Insulation from winding to its ferrites and frame, 500 V DC | 100 MΩ or more | reject |

The specification's saturation test (98 A) is not done here, so the current limit must stay at 17.5 A.
The inductance limits come from `docs/hardware/TANK_COIL_SPECIFICATION.md`. The handheld meter does not read at 40 kHz; that is why 100 kHz, which should read
lower than 40 kHz with a pan, is used as the quick pass. Ring-down is step M5 in `output/temper-coil-r1/BUILD-AND-MEASURE.md`.

**Temperature limit: 105 °C on the donor winding (its wire class is unknown), 130 °C on a wound R1. Stop by hand from a separate
thermocouple as well.** The bench image stops there too: set `coil_max_c` in `bringup.py`.

## Sensors

| Sensor | Where | Rule |
|---|---|---|
| Coil, J1 | on the winding between two turns, in PTFE tube inside a silicone-glass sleeve | it is a low-voltage part touching a mains part. The reviewer must accept this insulation |
| Heatsink, J2 | screwed to the sink as in `bench-sink-r1` | |
| Pan, J3 | flat Pt100 pressed up against the glass by a non-metal spring post in the coil's eye | keep 10 mm or more from the winding |
| Rim, J12 | glass bead beside the Pt100, against the glass | reads `cold/open` below about 92 °C: normal |
| Air, J14 | glass bead under the tall cover, at its front left | |

All five must be real parts: the firmware will not switch without a fresh cooling proof. The coil fan must have a tachometer wire; PC fans give two pulses per turn,
which is what `firmware/config.yaml` has.

## Build order

1. Test the coil. Nothing else is worth cutting until it passes, because the frame height and lead exits depend on it.
2. Cut the base, and the coil frame if the donor's shell does not fit. Dry-fit the boards, heatsink, coil and glass.
3. Crimp and label the leads. Check every contact against `wiring.csv` with a meter, plugs off the boards. The fan and ready-made
   cables do not come in these boards' pin order. J10, J13 and J15 can destroy parts if reversed.
4. Follow `firmware/components/power/BENCH-S57.md` from A to F: low voltage only. A.3 covers the test leads, the board, the heatsink and the sensors.
   Cut its seven base windows in step 2, or the test leads cannot come off later without undoing the heatsink.
   At B.2 warm the coil sensor alone, then the heatsink sensor alone, and see the right reading move: the two plugs are the same and both sensors read alike when cold.
5. Stop. The qualified person reviews the results, the insulation and this cooker. Only then connect the mains path.
6. Follow `firmware/components/power/MAINS-S57.md`, which ends in "Using it". Heating will not start without the magnetic knob. A second person present, never unattended.

## What the check does not cover

Creepage across the finished wiring, cover strength, fan airflow, coil temperature, the donor's real size, and stock. The glass is assumed to be 280 × 280 × 4 mm.
Heights and part sizes in `check_cooker.py` are typed in from earlier designs and data sheets, not measured.
