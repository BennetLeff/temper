# Parity with the Breville Control Freak

2026-12-23. The owner's goal (H6 in `REQUIREMENTS.md`): "keep pushing on this until it's at parity or near parity with a breville control freak".
**Nothing of ours has been built.** "On paper" below means calculated or tested on a computer.

Theirs: [CMC850 spec sheet](https://savagebros.com/wp-content/uploads/2024/10/Breville-ControlFreak-CMC850_USA.pdf), read 2026-12-23. "Manual" is the BMC800 and GMC850 books, excerpts kept in
`output/temper-r33-studies/08-undrilled-glass-sensor/sources` of the main checkout. Its full manual could not be read.

| | Control Freak | Ours today | Gap |
|---|---|---|---|
| Power | 100 to 1800 W, 120 V | 1754 W typical on paper | **none on paper** |
| Size, W x D x H | 350 x 470 x 110 mm | 399 x 501 x 121 mm (`enclosure`) | near |
| Set temperature | 30 to 250 °C, 1 °C steps | main firmware 30 to 250; the bench build stops at **100** | **large: needs the sprung sensor** |
| Pan sensor | through the glass; the pan must touch it (manual) | flat sensor under solid glass: 12 to 46 °C low, 18 s or slower | **large** |
| Holds within | ±1 °C, "temperature stability" | C1 sensor in the model: within 3 °C of the pan's centre in 15 of 16 cases | medium; the two figures are not measured alike |
| Food probe | 0 to 300 °C, and it can control the heat ("Probe Control") | control written: in the model 1 to 2 kg of water goes at most 1.8 °C over, then holds within 0.2 °C | the probe itself is not chosen; never run |
| Heating speed | "Intensity" | speed 3 to 10 of 10 | none on paper |
| Timer | 72 h, then repeat, continue, keep warm or stop | 72 h, starts once at temperature, same four endings | none on paper |
| Stored settings | yes | none kept; profiles exist inside the firmware with no way to reach them | firmware |
| Display and controls | colour screen, two knobs | 256 x 64 screen, three buttons, magnetic knob | acceptable |
| Water | IPX3 | not designed for a rating | medium |
| Noise | not published | loud: a 110 CFM fan | **large, unmeasured** |
| Certified | UL, NSF | none; needs a qualified reviewer even to switch on | not a goal unless the owner sells it |

## Order of work

1. **Q1 Box.** Done on paper: boards under the coil.
2. **Q2 Cooking functions.** Done, on the computer model only. BACK steps through temperature, timer, what follows, speed and probe; the knob changes the one shown (1 °C a click, 5 when turned fast).
   Keep warm is 65 °C and never raises the target. Speeds 1 and 2 are left out: a full pot would hit the preheat time limit. Stored settings are still to do.
3. **Q3 Probe control.** Written. The probe only chooses the pan's target, at most 50 °C above the liquid's and never past the pan limit; every pan check stays in charge underneath.
   Heating stops if the probe is unplugged for 2 s, or does not warm by 1 °C in 5 minutes beside a hot pan. Left on the counter it was caught after 6 minutes in the model, with the water at 80 °C.
   Still open: choose a 4-wire Pt1000 food probe for J9, and have the reviewer look at its insulation, since the cook touches it.
4. **Q4 Sprung sensor.** C1 is designed (`output/temper-sensor-r3`), with its firmware. Before it fits this box:
   - its cable leaves downwards into the shield, so it needs a side exit; the body itself ends 2 mm above the shield;
   - the glass needs an 18 mm hole. The Vollrath glass is undrilled and glass-ceramic must be drilled by its maker or a specialist;
   - its parts are custom (polyimide, silicon nitride, moulded seal) and unquoted.
   - **To measure against:** Breville sells its own sensor as spare [SP0011266, £35](https://www.sousvidetools.com/spare-part-s/the-control-freaktm-induction-hob-spare-parts-accessories) at a UK dealer. One on the bench would show what "good enough" is.
5. **Q5 Limits above 100 °C.** Only with Q4 working: raise the bench limits step by step to 250 °C, with the oil and empty-pan tests in the reviewer's hands.
6. **Q6 Noise.** Measure on the first build, then slow the fans at low power. The fans now run flat out by choice.

Q2 and Q3 change no safety limit. **Q5 does,** and is the reviewer's and the owner's to approve.
