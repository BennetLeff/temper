# Parity with the Breville Control Freak

2026-12-23. The owner's goal (H6 in `REQUIREMENTS.md`): "keep pushing on this until it's at parity or near parity with a breville control freak".
**Nothing of ours has been built.** "On paper" below means calculated or tested on a computer.

Theirs: [CMC850 spec sheet](https://savagebros.com/wp-content/uploads/2024/10/Breville-ControlFreak-CMC850_USA.pdf), read 2026-12-23. "Manual" is the BMC800 and GMC850 books, excerpts kept in
`output/temper-r33-studies/08-undrilled-glass-sensor/sources` of the main checkout. Its full manual could not be read.

| | Control Freak | Ours today | Gap |
|---|---|---|---|
| Power | 100 to 1800 W, 120 V | 1754 W typical on paper | **none on paper** |
| Size, W x D x H | 350 x 470 x 110 mm | 367 x 399 x 122 mm (`enclosure`): 17 wider, 71 less deep, 12 taller | near |
| Set temperature | 30 to 250 °C, 1 °C steps | main firmware 30 to 250; the bench build stops at **100** | **large: needs the sprung sensor** |
| Pan sensor | through the glass; the pan must touch it (manual) | flat sensor under solid glass: 12 to 46 °C low, 18 s or slower | **large** |
| Holds within | ±1 °C, "temperature stability" | C1 sensor in the model: within 3 °C of the pan's centre in 15 of 16 cases | medium; the two figures are not measured alike |
| Food probe | 0 to 300 °C, and it can control the heat ("Probe Control") | control written: in the model 1 to 2 kg of water goes at most 1.8 °C over, then holds within 0.2 °C | the probe itself is not chosen; never run |
| Heating speed | "Intensity" | speed 3 to 10 of 10 | none on paper |
| Timer | 72 h, then repeat, continue, keep warm or stop | 72 h, starts once at temperature, same four endings | none on paper |
| Stored settings | yes | five memories: temperature, timer, ending, speed and probe (tested on the computer only) | none on paper |
| Display and controls | colour screen, two knobs | 256 x 64 screen, three buttons, magnetic knob | acceptable |
| Water | IPX3 | rail, louvres and collars drawn; no rating, not tested | medium |
| Noise | not published | loud: four small fans of 52 to 54 dBA each | **large, unmeasured** |
| Certified | UL, NSF | none; needs a qualified reviewer even to switch on | not a goal unless the owner sells it |

## Order of work

1. **Q1 Box.** Done on paper: boards under the coil.
2. **Q2 Cooking functions.** Done, on the computer model only. BACK steps through temperature, timer, what follows, speed and probe; the knob changes the one shown (1 °C a click, 5 when turned fast).
   Keep warm is 65 °C and never raises the target. Speeds 1 and 2 are left out: a full pot would hit the preheat time limit. Memories are the last step of BACK, in READY only: the knob picks 1 to 5, a tap of BACK loads it, holding BACK 1.5 s keeps the present settings there. Loading never starts heating.
3. **Q3 Probe control.** Written. The probe only chooses the pan's target, at most 50 °C above the liquid's and never past the pan limit; every pan check stays in charge underneath.
   Heating stops if the probe is unplugged for 2 s, or does not warm by 1 °C in 5 minutes beside a hot pan. Left on the counter it was caught after 6 minutes in the model, with the water at 80 °C.
   **Candidate probe, 2026-12-24:** [Pimzos 4-wire Pt1000, class A, 6 x 50 mm, 3 m silicone cable, IP67](https://www.pimzos.com/en/pt1000-4-wire.html), listed to 180 °C against Breville's 300: enough for water, sous-vide and sugar up to there, not for hot oil. It needs a 4-contact 3.5 mm plug for the box's jack. No 250 °C probe with four wires was found.
   Still open: its price, and the reviewer's look at its insulation, since the cook touches it.
4. **Q4 Sprung sensor.** C1 is designed (`output/temper-sensor-r3`), with its firmware. Checked against this box on 2026-12-23, from its own CAD file:
   - **Its body fits:** 43 mm across in the coil's 44 mm eye, and 32 mm deep below the glass where the shield leaves 34.
   - **Its cable end does not:** it reaches 44 mm down. The six wires must leave sideways in the 2 mm under the body, or the box grows 10 mm. The side exit is the plan; not drawn.
   - Its jet-plate mount is not drawn, and its field check was done in another box, without this shield.
   - Its parts are custom (polyimide, silicon nitride, moulded seal) and unquoted.
   - **Glass with an 18 mm hole: no ready source found.** [Capska's black hob glass](https://capska.com/en/glass-cut-to-measure/14403-neoceram-black-for-hob.html) has no drilling option; its [drilled glass](https://capska.com/en/glass-with-drilling/14394-19352-drilled-rectangle-glass-panel.html) is a different one and stops at 15 mm.
     Next: ask Capska and a glass-ceramic maker for a quote. Fallback: have a glass shop drill one of the two Vollrath tops, for heat and strength tests only until the reviewer accepts it.
   - **Breville's own parts, at a UK dealer:** the [sensor](https://www.sousvidetools.com/spare-part-s/the-control-freaktm-induction-hob-spare-parts-accessories) is £35 and out of stock; the whole 120 V top with glass and sensor is £450, listed in stock. Worth having only to measure against.
5. **Q5 Limits above 100 °C.** Only with Q4 working: raise the bench limits step by step to 250 °C, with the oil and empty-pan tests in the reviewer's hands.
6. **Q6 Noise.** Measure on the first build, then slow the fans at low power. The fans now run flat out by choice.
7. **Q7 Heat-up time limit.** A pan that takes over 45 minutes to reach its target (10 in the main build) ends in a latched thermal fault. In the model 6 kg of water at 650 W does that. A Control Freak would not. Judging progress instead of time is a safety change, so it goes to the reviewer with Q5.

Q2 and Q3 change no safety limit. **Q5 does,** and is the reviewer's and the owner's to approve.
