# Parity with the Breville Control Freak

2026-12-23. The owner's goal (H6 in `REQUIREMENTS.md`): "keep pushing on this until it's at parity or near parity with a breville control freak".
**Nothing of ours has been built.** "On paper" below means calculated or tested on a computer.

Theirs: [CMC850 spec sheet](https://savagebros.com/wp-content/uploads/2024/10/Breville-ControlFreak-CMC850_USA.pdf), read 2026-12-23. "Manual" is the BMC800 and GMC850 books, excerpts kept in
`output/temper-r33-studies/08-undrilled-glass-sensor/sources` of the main checkout. Its full manual could not be read.

| | Control Freak | Ours today | Gap |
|---|---|---|---|
| Power | 100 to 1800 W, 120 V | 1754 W typical on paper | **none on paper** |
| Size, W x D x H | 350 x 470 x 110 mm | 367 x 399 x 122 mm (`enclosure`): 17 wider, 71 less deep, 12 taller | near |
| Set temperature | 30 to 250 °C, 1 °C steps | first build 30 to **100, as read** (the pan may be 12 to 46 °C hotter), full power only once the pan has shown it is not empty: 3 to 7.5 minutes with 1.5 kg of water or more, hardly any power for a pot that starts over about 45 °C, **it does not hold 60 to 90 °C: after an hour the reading sits 2 to 41 °C under;** and a boil that lasts only about 8 minutes with 1.5 kg and 26 with 4 kg, in the model (`pan_dry_guard.h`, OPEN.md R13); with the sprung sensor 30 to 250 is the aim | **large.** The sensor is drawn; its software is still locked: Q5 is partly solved, on a computer model only |
| Pan sensor | through the glass; the pan must touch it (manual) | first build: flat, under solid glass: 12 to 46 °C low, 18 s or slower. Next: C1, through the glass, 0.4 to 1.1 s, drawn into this box | **large until made** |
| Holds within | ±1 °C, "temperature stability" | C1 in the model, pan's middle: the loop alone -0.7 to +1.5 °C at 150 to 250 °C; **with the safety checks it now needs, 15 under to 9 over at 230**, the worst cook 10 under on average (Q5) | **medium, on paper only** |
| Food probe | 0 to 300 °C, and it can control the heat ("Probe Control") | control written: in the model 1 to 2 kg of water goes at most 2.1 °C over, then holds within 2 °C at 60 °C; at 85 °C the dry-pan guard lets it sag, up to 16 °C (OPEN.md R13) | a probe to 250 °C is chosen, not priced or bought (Q3); never run |
| Heating speed | "Intensity" | speed 3 to 10 of 10 | none on paper |
| Timer | 72 h, then repeat, continue, keep warm or stop | 72 h, starts once at temperature, same four endings | none on paper |
| Stored settings | yes | five memories: temperature, timer, ending, speed and probe (tested on the computer only) | none on paper |
| Display and controls | colour screen, two knobs | 256 x 64 screen, three buttons, magnetic knob | acceptable |
| Water | IPX3 | every way in found is closed on the drawing: buttons under a silicone sheet, a rail with openings only over plain wall, a foam seal between top and walls, a trough over the mains inlet, vanes before the fan that cools the boards (against drops from 50 µm up, not fog), a closed edge under the coil, three drains, louvres that stop spray to 73° from upright (`enclosure/spill.py`, `enclosure/wet.py`). On paper, with sound glass, half a litre in 15 s at 1° does not pass the rail; at 2° 0.2 ml does, into the trough. If water gets under the glass the cooker is not safe until it is unplugged, and it needs a GFCI. No rating, never wetted | **large** until a pour test and the reviewer say otherwise |
| Noise | not published; [two fans](https://d3ld6frh4bdurh.cloudfront.net/pdf/811-CMC850BSSUSA.pdf) | two fans, slower at low power: about 40 dBA idle, 48 at half speed, 55 at 20 A, 63 at 28 A or 15 A from the wall (full speed), by rule; also 63 from switch-on to the first START | medium, unmeasured |
| Certified | UL, NSF | none; needs a qualified reviewer even to switch on | not a goal unless the owner sells it |

## Order of work

1. **Q1 Box.** Done on paper: boards under the coil.
2. **Q2 Cooking functions.** Done, on the computer model only. BACK steps through temperature, timer, what follows, speed and probe; the knob changes the one shown (1 °C a click, 5 when turned fast).
   Keep warm is 65 °C and never raises the target. Speeds 1 and 2 are left out: a full pot would hit the preheat time limit. Memories are the last step of BACK, in READY only: the knob picks 1 to 5, a tap of BACK loads it, holding BACK 1.5 s keeps the present settings there. Loading never starts heating.
3. **Q3 Probe control.** Written. The probe only chooses the pan's target, at most 50 °C above the liquid's and never past the pan limit; every pan check stays in charge underneath.
   Heating stops if the probe is unplugged for 2 s, or does not warm by 1 °C in 5 minutes beside a hot pan. Left on the counter it was caught after 5 minutes in the model, with the water at 72 °C.
   **Probe chosen on paper, 2026-12-24: Senseca `GES21-T-AA-LE-L01`,** a food probe with a PTFE handle: Pt1000, class AA, 3 x 100 mm stainless tip, 1 m PTFE cable, IP65, probe, handle and cable all to 250 °C, under 2 s in moving water ([data sheet](https://www.senseca.com/asset-center/portable/datasheets/temperature/probes/dsh_fam_GES21_en.pdf), read).
   Breville's is listed to 300; 250 is as hot as either cooker's pan setting. The maker has Pt1000 with two wires only. That fits: the bare ends go to a 4-contact plug, two contacts each, and 1 m of its thin wire adds well under 0.1 °C. No controller change. The probe on its page with four wires is a Pt100, which the controller cannot read.
   Fallback: [Pimzos 4-wire Pt1000](https://www.pimzos.com/en/pt1000-4-wire.html), to 180 °C, without a handle.
   Still open: its price; and its insulation from tip to wires, which the sheet does not give and the reviewer must see, since the cook touches it.
4. **Q4 Sprung sensor.** C1 is drawn into this box: [`sensor-c1`](sensor-c1/README.md), checked against the box's own parts by `sensor-c1/c1.py`.
   - **The jet plate is its mount,** and carries the first build's flat sensor too, so nothing already ordered is replaced but the glass.
   - Its body is 2 mm shorter and its wires leave sideways, 2.4 mm above the shield's cover. Its springs warm by under 1 °C in this coil's field.
   - Its parts have drawings and a request for prices (`SEND/9-later-pan-sensor-C1`); none is quoted.
   - **Open:** heat cycling of the glues (one is now chosen for each joint, `sensor-c1/README.md`); the glass.
   - **Glass with an 18 mm hole: one likely source, not asked yet.** One Day Glass (US) lists [black NeoCeram, 5/32 in, for cooktops](https://www.onedayglass.com/products/woodstove-glass/) and [drills NeoCeram](https://www.onedayglass.com/custom-orders/custom-glass-processing/hole-drilling/) (read 2026-12-27); no page offers both together, and there is no price. The question is in `SEND/6-glass`. Others: [Capska's black hob glass](https://capska.com/en/glass-cut-to-measure/14403-neoceram-black-for-hob.html) has no drilling option; its [drilled glass](https://capska.com/en/glass-with-drilling/14394-19352-drilled-rectangle-glass-panel.html) is a different one and stops at 15 mm.
     If they say no: Capska and a glass-ceramic maker. In the US, [Swift Glass](https://www.swiftglass.com/glass-cutting-waterjet) (Elmira, New York) cuts holes by water jet from one piece up; its pages read do not say that it takes cooktop glass-ceramic, so ask. Fallback: have a glass shop drill one of the two Vollrath tops, for heat and strength tests only until the reviewer accepts it.
   - **Breville's own parts, at a UK dealer:** the [sensor](https://www.sousvidetools.com/spare-part-s/the-control-freaktm-induction-hob-spare-parts-accessories) is £35 and out of stock; the whole 120 V top with glass and sensor is £450, listed in stock. Worth having only to measure against.
5. **Q5 Limits above 100 °C. Still locked: `bringup.py` has no way to set them.** The firmware part is written and off (`TEMPER_BENCH_SPRUNG_MAX_C`). A review on 2026-12-24 found five faults. Work since, **all on a computer model, nothing measured** (`firmware/test/test_sprung_cooker.c`; its pan now has a hot ring, from the sensor's study):
   - **Which sensor is fitted: solved in the model.** Each cook stops at about 100 to 120 °C and compares the pan sensor with the rim bead. The flat sensor was taken for C1 in 0 of 360 cooks (before: 126). Not recognised means 100 °C at most.
     The price: C1 itself was recognised in 55 of 80 cooks without water, up to 10 minutes after 95 °C. Often not: 2 mm steel or 5 mm iron with oil, 8 mm iron. With water, 3 of 40.
   - **Frozen or drifting reading: partly.** An empty pan's middle stays under 266 °C (before: 349), but the hottest ring of a 2 mm steel pan at 1750 W reaches 336 °C. If the reading freezes while water boils away, that pan's middle reaches 292 °C and its ring 392: the goal of 280 is missed. The middle's goal is missed in 17 of 632 such cooks, the ring's in 74. A reading 10 to 15 % low is accepted in 24 and 12 of 40 cooks, and the middle then reaches 302 °C.
   - **Pan lifted off the sensor: mostly.** Noticed in 288 of 288 (before: 36 of 320). The last heat comes within 15 s in 278 of them; the other 10 take up to 23.7 s, when the lift falls into a check already running. The message takes up to 30.8 s. A pan only 0.1 to 0.5 mm off is mostly **not** noticed; its middle reaches 264 to 318 °C.
   - **Contact that fades slowly: found and mostly closed in the model, 2026-12-27** (`firmware/components/control/pan_bead_check.h`): the rim bead shows a pan that gets hotter while the sensor does not. Faded to nothing over 10 minutes, the middle passes 280 °C in 0 of 693 cooks at 230 °C (441 without the check) and 9 of 642 at 250 (542). Reviewed twice. **Not enough to unlock.** Still to do:
     - A pan put back properly after "must touch" is stopped by THERMAL RUNAWAY within a minute in 139 of 337 cooks: the reading jumps up, which looks like a runaway.
     - After an alarm the power is held at 1.2 times what holding took, and that can starve a good cook: target raised from 150 to 230, 109 of 369 never arrive (16 without the check).
     - When the bead cannot be read after an alarm, full power comes back; keep a limit.
     - The fault can only be cleared by a power cycle, and the display does not say so.
     - A bead that drifts down or comes loose blinds the check: it needs a check of its own. False "must touch": a pan moved about 4 of 693, stirring 8.
     - The hottest ring still passes 280 °C in about half the fades at 250 °C.
     - Measure on the first build: the bead's drift over 3 hours, its offset and lag against the gap under the pan, and one fade on purpose with a thermocouple on the pan.
   - **241 to 250 °C: a choice is needed.** The loop holds to about 246. Above, the safety cap limits the power, and it holds 1 to 2.4 °C low on average at 248 to 250; one of 30 cooks set to 250 never arrived and ended at 45 minutes. Chosen: accept that. 250 stays a setting, as Breville's is, and the cap is unchanged; narrowing its band would relax a limit.
   - **Holding is less even than the table says.** The checks take the heat off for moments: at 230 °C the middle stays between 15 °C under and 9 °C over, and the worst cook averages 10 °C under. The hottest ring is 269 °C at a setting of 230, and 298 °C at 250: over 280 in 20 of 320 cooks.
   - **False alarms:** "pan must touch the sensor" came wrongly in 23 of 480 ordinary cooks, mostly after cold food or water; the heat came back within 82 s. One cook in 480 ended in a fault (pan off for 5 s and back).
6. **Q6 Noise.** Done on paper 2026-12-24: two fans in place of five, their speed set by the coil current. Measure on the first build.
7. **Q7 Heat-up time limit.** A pan that takes over 45 minutes to reach its target (10 in the main build) ends in a latched thermal fault. In the model all 10 cooks of 6 kg of water at 650 W did, and 14 of 30 of 2 to 4 kg of oil at 400 W (2 before the dry-pan guard).
   **Written, off, and waiting for the reviewer: `TEMPER_BENCH_PREHEAT_BY_PROGRESS`.** The power still goes off at 45 minutes, but comes back if the pan sensor's reading falls within 45 s, as a heated pan's does. If not: the same latched fault. Asked again every 10 minutes.
   In the model (`firmware/test/test_preheat_progress.c`), with it on: 6 kg of water stopped in 1 of 10 cooks, 2 to 4 kg of oil at 400 W in 0 of 30 (off: 2), 5 kg of water at 1750 W in 2 of 10 with the flat sensor (off: 2) and 0 of 10 with C1. Water set to 130 °C boiled on in 9 of 10.
   A reading that dies before the 45 minutes gets no heat after them, as today. One that dies after passing may be heated up to 10 minutes longer than today: that is what the reviewer has to accept.

Q2 and Q3 change no safety limit. **Q5 and Q7 do,** and are the reviewer's and the owner's to approve.
