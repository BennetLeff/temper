# Parity with the Breville Control Freak

2026-12-23. The owner's goal (H6 in `REQUIREMENTS.md`): "keep pushing on this until it's at parity or near parity with a breville control freak".
**Nothing of ours has been built.** "On paper" below means calculated or tested on a computer.

Theirs: [CMC850 spec sheet](https://savagebros.com/wp-content/uploads/2024/10/Breville-ControlFreak-CMC850_USA.pdf), read 2026-12-23. "Manual" is the BMC800 and GMC850 books, excerpts kept in
`output/temper-r33-studies/08-undrilled-glass-sensor/sources` of the main checkout. Its full manual could not be read.

| | Control Freak | Ours today | Gap |
|---|---|---|---|
| Power | 100 to 1800 W, 120 V | 1754 W typical on paper | **none on paper** |
| Size, W x D x H | 350 x 470 x 110 mm | 367 x 399 x 122 mm (`enclosure`): 17 wider, 71 less deep, 12 taller | near |
| Set temperature | 30 to 250 °C, 1 °C steps | first build 30 to **100, as read** (the pan may be 12 to 46 °C hotter); with the sprung sensor 30 to 250 is the aim | **large.** The sensor is drawn; its software is locked until Q5's points are solved |
| Pan sensor | through the glass; the pan must touch it (manual) | first build: flat, under solid glass: 12 to 46 °C low, 18 s or slower. Next: C1, through the glass, 0.4 to 1.1 s, drawn into this box | **large until made** |
| Holds within | ±1 °C, "temperature stability" | C1 in the model, pan's middle: -0.7 to +1.5 °C at 150 to 250 °C with oil or empty; within 3 °C of the pan in 15 of 16 harder cases | small on paper; the figures are not measured alike |
| Food probe | 0 to 300 °C, and it can control the heat ("Probe Control") | control written: in the model 1 to 2 kg of water goes at most 1.8 °C over, then holds within 0.2 °C | the probe itself is not chosen; never run |
| Heating speed | "Intensity" | speed 3 to 10 of 10 | none on paper |
| Timer | 72 h, then repeat, continue, keep warm or stop | 72 h, starts once at temperature, same four endings | none on paper |
| Stored settings | yes | five memories: temperature, timer, ending, speed and probe (tested on the computer only) | none on paper |
| Display and controls | colour screen, two knobs | 256 x 64 screen, three buttons, magnetic knob | acceptable |
| Water | IPX3 | rail, louvres, sealed posts and drain drawn; no rating, not tested | medium |
| Noise | not published; [two fans](https://d3ld6frh4bdurh.cloudfront.net/pdf/811-CMC850BSSUSA.pdf) | two fans, slower at low power: about 40 dBA idle, 48 at half speed, 54 at 20 A, 62 at 28 A, by rule; full speed (63) from switch-on to the first START | medium, unmeasured |
| Certified | UL, NSF | none; needs a qualified reviewer even to switch on | not a goal unless the owner sells it |

## Order of work

1. **Q1 Box.** Done on paper: boards under the coil.
2. **Q2 Cooking functions.** Done, on the computer model only. BACK steps through temperature, timer, what follows, speed and probe; the knob changes the one shown (1 °C a click, 5 when turned fast).
   Keep warm is 65 °C and never raises the target. Speeds 1 and 2 are left out: a full pot would hit the preheat time limit. Memories are the last step of BACK, in READY only: the knob picks 1 to 5, a tap of BACK loads it, holding BACK 1.5 s keeps the present settings there. Loading never starts heating.
3. **Q3 Probe control.** Written. The probe only chooses the pan's target, at most 50 °C above the liquid's and never past the pan limit; every pan check stays in charge underneath.
   Heating stops if the probe is unplugged for 2 s, or does not warm by 1 °C in 5 minutes beside a hot pan. Left on the counter it was caught after 5 minutes in the model, with the water at 72 °C.
   **Candidate probe, 2026-12-24:** [Pimzos 4-wire Pt1000, class A, 6 x 50 mm, 3 m silicone cable, IP67](https://www.pimzos.com/en/pt1000-4-wire.html), listed to 180 °C against Breville's 300: enough for water, sous-vide and sugar up to there, not for hot oil. It needs a 4-contact 3.5 mm plug for the box's jack. No 250 °C probe with four wires was found.
   Still open: its price, and the reviewer's look at its insulation, since the cook touches it.
4. **Q4 Sprung sensor.** C1 is drawn into this box: [`sensor-c1`](sensor-c1/README.md), checked against the box's own parts by `sensor-c1/c1.py`.
   - **The jet plate is its mount,** and carries the first build's flat sensor too, so nothing already ordered is replaced but the glass.
   - Its body is 2 mm shorter and its wires leave sideways, 2.4 mm above the shield's cover. Its springs warm by under 1 °C in this coil's field.
   - Its parts have drawings and a request for prices (`SEND/9-later-pan-sensor-C1`); none is quoted.
   - **Open:** the disc's glue joint to the post at 260 °C; heat cycling of the chip's glue; the glass.
   - **Glass with an 18 mm hole: no ready source found.** [Capska's black hob glass](https://capska.com/en/glass-cut-to-measure/14403-neoceram-black-for-hob.html) has no drilling option; its [drilled glass](https://capska.com/en/glass-with-drilling/14394-19352-drilled-rectangle-glass-panel.html) is a different one and stops at 15 mm.
     Next: ask Capska and a glass-ceramic maker for a quote. Fallback: have a glass shop drill one of the two Vollrath tops, for heat and strength tests only until the reviewer accepts it.
   - **Breville's own parts, at a UK dealer:** the [sensor](https://www.sousvidetools.com/spare-part-s/the-control-freaktm-induction-hob-spare-parts-accessories) is £35 and out of stock; the whole 120 V top with glass and sensor is £450, listed in stock. Worth having only to measure against.
5. **Q5 Limits above 100 °C. Locked: `bringup.py` has no way to set them.** The firmware part is written and off (`TEMPER_BENCH_SPRUNG_MAX_C`). A review on 2026-12-24 ran it with faults and found these to solve first:
   - The firmware cannot tell which sensor is fitted. With the flat one and a 250 °C limit, oil reached 280 to 314 °C and an empty pan 412 °C, with no fault. It must recognise C1 by itself.
   - A frozen C1 reading let an empty pan reach 313 to 397 °C before the second sensor noticed, 2 to 4 minutes later.
   - Water set above about 115 °C, and 2 to 4 kg of oil at low power, never arrive and end in a latched fault (Q7).
   - A sensor that loses touch with the pan is confirmed only after 19.8 to 20.6 s in its study; the goal was 15.
   - Settings of 241 to 250 °C are held by the safety cap, not by the control loop.
   The model also has no ring-shaped hot spot; the sensor's own study saw 18 °C of overshoot where this one sees 3.5.
6. **Q6 Noise.** Done on paper 2026-12-24: two fans in place of five, their speed set by the coil current. Measure on the first build.
7. **Q7 Heat-up time limit.** A pan that takes over 45 minutes to reach its target (10 in the main build) ends in a latched thermal fault. In the model 6 kg of water at 650 W does that, and so does any water set above its boiling point. A Control Freak would not. Judging progress instead of time is a safety change, so it goes to the reviewer with Q5.

Q2 and Q3 change no safety limit. **Q5 does,** and is the reviewer's and the owner's to approve.
