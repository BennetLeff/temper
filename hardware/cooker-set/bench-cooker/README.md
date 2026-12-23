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
| `factory_br1.py` | asks whether the heatsink would fit if the factory soldered BR1; answer in `br1.txt` |
| [`../OPEN.md`](../OPEN.md) | what is still open and who decides |

## Cost

See `summary.txt` for the totals. Four lines have no price: the fuse clips, the controller, the panel with its knob tab, and shipping with duty.
The meters and supplies cost more than the cooker if bought. Borrow or rent them.

## Decisions, 2026-12-22

1. **Coil: try a bought one first, wind one if it fails.** A portable 1800 W cooktop costs about $51 to $98. It supplies the glass
   in any case, and a coil that may suit. Its values are unknown, so it must pass the test below. If not, build the R1 coil in
   `output/temper-coil-r1` (about $680 to $1,120 more; the procedure and former files are ready). Its printed former is for winding practice and
   inductance only. Cooking needs the machined G11 former, which has not been quoted.
2. **Pan sensor: under undrilled glass for now.** The product's sprung sensor through an 18 mm hole needs custom parts and drilled
   glass-ceramic. The bench uses a flat Pt100 pressed up against the glass in the coil's eye. It is slow and reads low:
   the earlier model (`output/temper-r33-studies/08-undrilled-glass-sensor` in the main checkout) gave 12 to 46 °C low at 200 °C, and a
   thin dry pan reaching 324 to 484 °C with the 250 °C limit working normally. **So: water in the pan at all times, no oil, no
   frying, no empty pan.** It can prove boiling and simmering. It cannot prove temperature control or frying.
   **Nothing stops a pan that boils dry until firmware item F1 in `OPEN.md` is done, so F1 comes before mains.**
3. **Heatsink: `bench-sink-r1` as designed**, in `zapote/power-stage-120v/validation-results/11-candidates`. It is calculated to hold
   17.5 A by natural convection up to 30 °C room temperature. Its old steps that tie hv_ret to earth, or leave BR1 off for the low-voltage tests, are replaced by
   `BENCH-S57.md`.
4. **BR1: you fit it, as the order files already say.** I had recommended factory fitting. `factory_br1.py` shows it can stop the heatsink before
   the transistors touch, and BR1's own shim could reach 2.33 mm against the 2.2 mm the design covers. The existing owner procedure
   (`bench-sink-r1` §6.3) avoids both. The cost is a board preheater.
5. **Two always-on fans on J15.** One blows across both faces of the power board, because at 17.5 A the resonant capacitors are at their
   self-heating limit in still air. The other blows on the heatsink fins from 40 mm behind, because the 72.8 °C estimate assumes open air and the cover takes
   that away. It plugs into the first fan, so the firmware cannot see it stop. It logs the first fan's speed but does not act on it.
6. **15 V supply: MPM-90-15ST, or MPM-65-15ST on the bench.** The worst bench load is about 49 W. The larger one is only needed in the hot
   enclosure, and it is hard to buy.
7. **Tank current stays at 17.5 A.** Earlier work estimates about 650 W to 1.0 kW into an ordinary iron or steel pan. This cooker will not reach 1800 W.
8. **Food probe (J9) stays empty.** Its plug also fits J3, so label J3's lead.

## Layout rules

- Position everything from the power board's rear left corner, as in `check_cooker.py`. The base is 620 × 750 mm, 18 mm birch.
- The boards sit at least 155 mm from the coil's centre, as in the coil study.
- **Red parts are at mains potential whenever power is on, including the coil, its leads and its terminals.** Resonance puts several
  hundred volts on the coil. The heatsink is earthed.
- Covers: a tall polycarbonate box over the power board, heatsink, fans and 15 V supply, stepping down to 70 mm at the front so a wide pan clears it;
  a low part over the board's front tongue, because the glass passes over it; a skirt around the coil, with an opening for the
  blower at the front and a grille for the exhaust on the right, away from the electronics. All are held by nylon screws, so opening one needs a tool. Vents are behind the heatsink fan,
  on the board fan's side and on the far side, never on top, too small for a finger.
- The glass stands on a wooden frame with high-temperature silicone foam, 4.7 mm above the winding. The
  wound coil's centre lead crosses 3.6 mm above it, so less than 4.7 mm would rest the glass on a live lead. For a donor coil, use its own cooktop's gap. A raised silicone lip keeps a
  boil-over off the electronics. Pan limits: base up to 260 mm, widest part up to 320 mm.
- The PS3 15 V pair runs under the base in plastic conduit, so it never crosses the mains-side leads.
- The panel stands on 30 mm supports, because its J7 plug is underneath.
- **J3 (thermal cutoff) and J11 (15 V supply) take the same plug, and the cutoff on J11 shorts the mains.** Label both. Their leads are too short to reach each
  other's socket; keep them so.
- Coil and sensor leads leave the coil on opposite sides. The sensor leads drop straight down through the eye.
- Earth: one stud at the rear of the base. The cord's earth, J6 and the heatsink go there. Nothing on the mains side is ever tied to it.

## Mains path (only after the qualified review)

20 A outlet → 20 A GFCI → stop switch → isolation transformer → variable transformer → lamp limiter → power meter → J1.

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
thermocouple. The firmware does not protect either one:** its 2-second bench sessions stop at 145 °C and normal heating trips at 165 °C. It also
keeps the coil blower at its lowest speed until the coil nears 140 °C. That must change before mains; see `OPEN.md`.

## Sensors

| Sensor | Where | Rule |
|---|---|---|
| Coil, J1 | on the winding between two turns, in PTFE tube inside a silicone-glass sleeve | it is a low-voltage part touching a mains part. The reviewer must accept this insulation |
| Heatsink, J2 | screwed to the sink as in `bench-sink-r1` | |
| Pan, J3 | flat Pt100 pressed up against the glass by a non-metal spring post in the coil's eye | keep 10 mm or more from the winding |
| Rim, J12 | glass bead beside the Pt100, against the glass | reads `cold/open` below about 92 °C: normal |
| Air, J14 | glass bead under the tall cover, at its front left | |

All five must be real parts: the firmware will not switch without a fresh cooling proof. The coil blower must have a tachometer wire. Its pulses per turn are
set in `firmware/config.yaml` and have not been checked.

## Build order

1. Test the coil. Nothing else is worth cutting until it passes, because the frame height and lead exits depend on it.
2. Cut the base and frame. Dry-fit the boards, heatsink, coil and glass.
3. Crimp and label the leads. Check every contact against `wiring.csv` with a meter, plugs off the boards. J13 and J15 can destroy parts if reversed.
4. Follow `firmware/components/power/BENCH-S57.md` from A to F: low voltage only. A.3 covers the test leads, the board, the heatsink and the sensors.
   At B.2 warm the coil sensor alone, then the heatsink sensor alone, and see the right reading move: the two plugs are the same and both sensors read alike when cold.
5. Stop. The qualified person reviews the results, the insulation and this cooker. Only then connect the mains path.
6. Seat the magnetic knob: heating will not start without it. First mains runs: one to two litres of water, a second person present, never unattended.

## What the check does not cover

Creepage across the finished wiring, cover strength, fan airflow, coil temperature, the donor's real size, and stock. The glass is assumed to be 280 × 280 × 4 mm.
Heights and part sizes in `check_cooker.py` are typed in from earlier designs and data sheets, not measured.
