# Ordering the power board s59, revision R3

The print must say **TEMPER POWER S59 R3** and 2026-12-29: on top beside J19, 29 mm in from the rear edge, clear of every part. **Never order R2:** its copper reaches 118 °C or more at 28 A. A board that says only S59 is older still and does not go with the new controller's 4-way cable.

**Not released. An order needs the owner's yes.** Upload `fab/gerbers.zip`, then `fab/bom-jlcpcb-order.csv` and `fab/cpl-jlcpcb-order.csv`. They already include BR1, RV1 and the fuse clips.

| Setting | Value |
|---|---|
| Board | 290 x 226.5 mm (L-shaped), 4 layers, 1.6 mm, stackup JLC041622-7628 |
| Copper | **2 oz outer and 2 oz inner** |
| Material | KB6164 TG135 |
| Finish, colour | ENIG; green with white print; remove the order number |
| Vias | epoxy filled and capped (994: 819 of 0.3 mm, 175 of 0.4); the ten 0.8 mm ones tented. 294 of the filled ones touch a solder pad, 91 of them under six of the copper bars, so the filling is a must |
| Assembly | **Standard, both sides:** 412 placements on top, 17 copper bars underneath |
| Board remark | "Material KB-6164 core with KB-6064 prepreg throughout; please state the laminate on the shipment documents" |

**Assembly remark, to paste:**

> Q2, Q3, Q5, Q6 upright on center drain shoulders. Jig toward Y=0 edge. Hold tab faces coplanar within 0.2 mm and perpendicular within 1 deg. Inspect both Q5-Q6 and Q3-Q2 metal gaps >=3.20 mm. Fit BR1, RV1 and both F1 clips. F1A and F1B: clip ears at the OUTER ends, no fuse. RV1 leads fit without bending. C208, C218, C55, C56, C62 and C63 stay EMPTY: they are in no list, do not fill them. R147 and R153: hold the body 3 mm above the board; R153 with high-melting solder if you have it. F4: holder only, no fuse. K2 is the 12 V relay. T2: the two outer pins (1 and 2) toward the board's top edge, the single middle pin toward J1; keep its center hole clear. D3, D17: bend leads in a jig, not against the body. Preheat the board for hand soldering: power pins join 2 oz copper on all layers. Selective solder only. Trim leads to <=2.5 mm below PCB. W1 to W31 are plain copper bars 1 mm thick, no polarity, 14 on top and 17 on the bottom: each lies on two pads of ONE net, so solder between the two pads is wanted. Long axis as in the print's outline; please make a footprint for each of the ten types and show all of them in the preview. All 31 by stencil and reflow on their own side, none with an iron, also the three types your list calls hand solder (C56124847, C49353902, C56124825); if you cannot place C48642456 or C48686842, tell us before you build. Stencil 0.12 mm, not thinner; paste windows as in the file. They must lie flat, solder on all four sides. W17, W18, W25 are plain nickel, no tin: inspect their wetting and send a close photo of each. K1 pins 3 and 4: bars W26, W27, W30, W31 lie 0.9 to 1.4 mm from these two holes on the same copper. Keep both holes clear of solder in reflow, then hand solder with the board preheated until solder shows on the top side; do not move the bars. The other pins near bottom bars are 2.4 mm or more away: by hand or selectively, no open wave. PS2 flat on the board, pushed away from bars W2 and W3.

**The remark is about 1,950 characters.** If the field takes fewer, nothing may be dropped quietly: put W1 to W31, K1 and PS2 first and attach the whole text as a file. **Edge rails with fiducials: ask for them, both sides.** The bottom has no fiducial of its own and 17 bars go there by machine.

**Stock at JLCPCB, read 2026-12-29. Read it again on the day of the order.** For two boards:

| Short: buy in through JLCPCB, or send | Number | Needed | There |
|---|---|---|---|
| L1 B82726S2203A020 | C1534260 | 2, and **1 loose in the box**: its stray inductance is measured before mains (`OPEN.md`, H30) | 0; DigiKey 200 at $16.85 (2026-12-29), then 38 weeks: **buy early** |
| Q2, Q3, Q5, Q6 IPW65R018CFD7 | C3289047 | 8, and 4 spare | 2 |
| C5, C6 TDK B32676G1106K, 10 µF 750 V | C7079099 ("Z 1") or C3789525 (…K000) | 4 | 0 and 0; **DigiKey 495-B32676G1106KZ1-ND: 18,689** at $11.39, $8.72 from ten (2026-12-29) |
| J2, J5 7466004R | C6708126 | 4 | 0 |
| J6, J17 1704004 | C5481600 | 4 | 0 |
| U41, U42 R24C2T25/R-R | C9900245652 | 4 | 0 |
| T2 AC1020 | C5576130 | 2 | 0 |
| C201 to C207, C211 to C217 | no public number | 28 | - |
| D3, D17 30KPA150CA Good-Ark | no public number | 4 | - |
| R153 AC05000008209JAC00 | C1364739 | 2 | 5: reserve them |

Thin: C2181873 (C0603C102J5GACTU, 19 a board) 54 for 38; F3 69 (2026-12-23). Enough: the ten kinds of copper bar for W1 to W31, 1,000 or more of each for at most 12 (table below); BR1 **C526644** 91, RV1 **C1527834** 109, K1 365 (2026-12-23), K2 800, F4's holder 8,000, J3/J18/J19 21,663, J16 71,421, the 74LVC1G17GV 1,701.

**Check in the preview before paying:** every part below whose angle was changed for R2: J4 (pin 1 at the board's left), PS2 (its two mains pins toward J3's side), T1 on its four pads, K2 (coil pins at the board's top edge), J16 (pin 1 at the left). **RV1 will look wrong:** JLCPCB's own drawing has its second lead on the other side; ours follows Littelfuse's sheet. Ask them to fit it by the holes. **U41, U42: JLCPCB gives no drawing; compare pin 1 with the print by eye.** C5 and C6: four pins each, 37.5 x 20.3 mm. C126 to C129 polarity; L1 centred on its four pins; F1A, F1B, BR1, RV1; J2 and J5 are C6708126; K1 is the **012D** (12 V) relay; D10's stripe on the pad away from the board edge; T2's pins as above.

**W1 to W31, the copper bars: what the preview must settle, before paying.** JLCPCB's library has a drawing of only one of the ten types, 3 x 30 (one pad as large as the bar; ours are two, with 1 mm between). It must make the other nine. Turned by 180 degrees they are the same; turned by 90 they are wrong.

| Look at, by name | Because |
|---|---|
| all ten types, long axis along the print's outline: W17 or W18, W5, W30, W28, W8, W12, W2, W10, W1, W9 | no file here can show how JLCPCB draws them |
| **W12, W16 (5 x 21) and W2, W3, W11 (5 x 40): does it place them at all?** | JLCPCB's own record marks these two types "for mailing only". If it does not: ask it to, or buy them in and send them; never leave W11 off |
| **W9, W13 to W15, W21, W23 (6 x 25), W10, W22, W24, W29 (6 x 11), W28 (4.5 x 14): by reflow?** | its records file these three types, 11 bars, as hand solder. An iron does not heat a 1 mm copper bar on four 2 oz layers through |
| **the size of 3 x 6, 3 x 30, 4.5 x 14, 5 x 16 and 6 x 25** | not in the maker's sheet; JLCPCB's records give the sizes below and no tolerance |

| Type, all by Milliohm | Number | Real size, mm | JLCPCB's record says | On a board | There, 2026-12-30 |
|---|---|---|---|---|---|
| HoT-1-3-6-I-N-D | C56124824 | 6 x 3 x 1, plain nickel | reflow | 3: W17, W18, W25 | 3,580 |
| HoT-1-3-30-I-W-D | C54291960 | 30 x 3 x 1 | reflow | 3: W5 to W7 | 8,985 |
| HoT-1-4-11-I-W-D | C56124826 | 11 x 4 x 1, in the maker's sheet | reflow | 2: W30, W31 | 5,000 |
| HoT-1-4.5-14-I-W-D | C56124825 | 14 x 4.5 x 1 | **hand solder** | 1: W28 | 2,900 |
| HoT-1-5-16-I-W-D | C56124839 | 16 x 5 x 1 | reflow | 2: W8, W19 | 4,910 |
| HoT-1-5-21-I-W-D | C48642456 | 21 x 5 x 1, in the maker's sheet | reflow, **"for mailing only"** | 2: W12, W16 | 1,050 |
| HoT-1-5-40-I-W-D | C48686842 | 40 x 5 x 1, in the maker's sheet | reflow, **"for mailing only"** | 3: W2, W3, W11 | 2,670 |
| HoT-1-6-11-I-W-D | C49353902 | 11 x 6 x 1, in the maker's sheet | **hand solder** | 4: W10, W22, W24, W29 | 4,245 |
| HoT-1-6-18-I-W-D | C49353899 | 18 x 6 x 1, in the maker's sheet | reflow | 5: W1, W4, W20, W26, W27 | 3,441 |
| HoT-1-6-25-I-W-D | C56124847 | 25 x 6 x 1 | **hand solder** | 6: W9, W13 to W15, W21, W23 | 1,000 |

- **Tolerances: none given for these ten,** neither by JLCPCB nor in the [maker's sheet](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/7157/HoT-I%20%28%20Datasheet%20%29.pdf). The maker's drawings of sister parts: [3 x 6.4 x 1](https://datasheet.lcsc.com/datasheet/pdf/053ee60565365a799e56f55bff8434dc.pdf) ±0.2 in length and width, ±0.05 in thickness; [2 x 11 x 1](https://datasheet.lcsc.com/datasheet/pdf/0275cc6a8a7fe6f37bc1cbab063a88c8.pdf) length ±0.5, width ±0.2, thickness ±0.1. Our pads stand 0.2 mm out all round, so ±0.2 fits; +0.5 in length would stick out 0.05 mm at each end, over its own net's copper.
- **Metal:** solid copper, nickel 2 to 3 µm, tin 3 to 5 µm. **No tinned 3 x 6 x 1 exists in the stock.** The tinned 3 x 6 is 1.5 mm thick and would come within 4.4 mm of the clamp bar. A tinned [3 x 6.4 x 1](https://datasheet.lcsc.com/datasheet/pdf/053ee60565365a799e56f55bff8434dc.pdf) (C5367533, 1,106 there) is as long as our pad and could stick out over it, at W17 toward a gate track 0.20 mm away. So the nickel ones stay, with the inspection and the photos of the remark.
- **Paste: windows over 78 % of each pad, 61 before.** The maker's sheet shows a reflow curve and no stencil or land. 61 % leaves about 35 µm of solder under a bar with a 0.12 mm stencil, 78 % about 47: more room for a bar that is not quite flat. Not more, because the gas needs the webs, 0.26 to 0.40 mm wide, to get out from under 40 mm of copper.
- **The heaviest is 5 x 40 x 1 mm, 1.79 g on 2.1 cm² of solder:** 0.009 g/mm², so it stays on when the other side is soldered.

**When the board arrives:** each bar flat, solder on all four sides, none tilted over 0.3 mm; none may be pushed off by hand. One that hangs over its pad: stop. Then BENCH-S57 A1 and its millivolt table, W11 first, and K1's two contact pins from both sides.

**When the board arrives, first of all, mains off and nothing plugged in: fit F4's fuse,** before F1's fuse and before the thermostat K18 is glued beside it. F4 stands between two live places: later, take its fuse out only with the plug pulled, 60 s waited, and a plastic fuse puller.
Then: all 13 holes take nylon screws, washers and standoffs only. The live lead goes through T2 and then into J1 pin L; the neutral goes straight to N. **Meter it before the cord is ever plugged in: from the inlet's L pin to F1's clip nearest J1, under 1 ohm; from its N pin to that clip, F1's fuse out, open.** Swapped, everything works and the fuse sits in the neutral. Put an insulating sleeve over each, and tie both down, the live one so that it cannot touch J16's plug. **R153 is always hot (160 to 195 C on its face by Vishay's curve): no wire within 10 mm of it.** Unplug the thermostats at J3, J18 and J19 one at a time, mains off in between: each must take the 24 V away. The controller's sounder plug (J17 there) fits these three sockets too: keep it away from them.

**Other rules, brought here so this page stands alone:**

- U41/U42 are RECOM **R24C2T25/R-R** (C9900245652). JLCPCB's matcher offers C22466894 "R24C2T25-R": reject it. Moisture level 3: have them baked.
- D3/D17 are **Good-Ark** 30KPA150CA; C19111562 is another maker's part.
- Q2, Q3, Q5, Q6: one lot of IPW65R018CFD7 for the whole order, four per assembled board plus four spare.
- **D6 to D9 are ROHM RB058LAM150TR, 150 V (C509924). D10 beside K1 stays PMEG6030EP (C456127):** same case, so do not merge the two lines. 8 needed, 3,000 there on 2026-12-30, one reel: read it again on the day. If it is gone: RB058LAM150TFTR (C3759613, 2,681), the same diode in ROHM's car grade. **No 60 or 100 V part instead.** In the preview the stripe of all four points to the board's left (pin 1, cathode).
- C55, C56, C62, C63: JLCPCB's preview must show these four places bare. **Nothing is ever fitted there;** they are probe points.
- Loose in the box at the most, never on the board: 10 ferrite beads BLM31PG121SN1L, C85841 (`parts.csv` P11). They can be left out.
- C5/C6: **10 µF, 750 V, four pins.** TDK's sheet does not explain DigiKey's "Z 1". So before one is soldered, look: four pins of 1.2 mm at 37.5 x 20.3 mm, at least 5 mm long, body at most 30 x 45 x 42 mm, "750" and 10 µF printed. Not B32676T (low, other pins), not B32676G1905 mixed with it: both of one board must be the same type.
- J2/J5: solder paste in quadrants round the 5.2 mm hole; keep the hole clear.
- First board, before power: look for solder bridges under C8, C10, C11, C15, C17 and C145 to C148 beside the gate drivers.
- J16's holes have a 0.265 mm ring, over the 0.254 mm JLCPCB asks for on 2 oz copper; its placement angle is 180, as the controller's J14.

## What R3 changes, and why (2026-12-29)

The heat (`../OPEN.md`, H37). No part moved, no value changed for it; the sums before and after are in `../heat-1800/README.md`.

| Change | Why |
|---|---|
| **Print and paste only, 2026-12-30, after three reviews:** the revision mark, the danger text and 189 names moved off the solder pads and the board's edge, five small names left out (R82, R85, R91, R98, R109); paste under the bars 61 to 78 % | the first two lay under W28, W21 and W22: the finished board would not have said which revision it is. `print_check.py` looks at every text. Copper, solder mask and holes are the same, byte for byte |
| **C55, C56, C62 and C63, 4.7 nF from gate to source, are ordered EMPTY, 2026-12-30.** One BOM line (C85980) and four placements fewer; pads, paste windows and names stay, and board and schematic say "do not fit" | in two models that did not know of each other the transistor that has just switched off comes on again with them, from 30 to 40 A on; without them not up to 50 A. What is given up: `../../../zapote/power-stage-120v/DECISIONS.md` 95. The bench decides: `EDGE-TEST.md`. `circuit.py` fails if one comes back |
| **D6 to D9, the gates' turn-off diodes: 150 V RB058LAM150TR for the 60 V PMEG6030EP, 2026-12-30.** One BOM line more, no other row, no copper, no hole and no placement changed | with the gate places empty an over-current trip puts 83 to 141 V on them by our run of the model, and the 60 V parts would break down. Same land (ROHM's is 1.4 x 2.0 at 4.4 mm, ours 1.4 x 2.1), same drawing at JLCPCB, bar = cathode = pin 1. Forward voltage 0.84 V at 3 A against 0.53: the other gate still stays at −0.7 V or lower where the transistor needs +2.7 or more. Leakage about 0.3 mA at 125 °C and 150 V, no matter against 1 Ω and 68 Ω |
| W1 to W31, copper bars 1 mm thick, soldered flat on the pours of `sw_a`, `sw_b`, `l_filt`, `n_filt`, `l_sw`, `l_f`, `hv_ret` at R5, and at R152 | 5 to 20 times the pour's copper. JLCPCB's machine puts them on, nothing to solder by hand |
| The drivers' return, `leg_ret`, comes down from R5 on top. Its via at (46.4, 23.3) is gone, and R13 is turned round | the via stood in the middle of `sw_b`, its track cut the return plane |
| The shunt's two sense tracks run on top, side by side, from R5 to C40's pin; Q6's driver track (`leg_b-out_l`) goes round them | they cut two slots into the return plane. The pair picks up less than before from all three things that switch beside it |
| Six new vias in the upper edge of R5's return pad and six at its other pad; the old six are gone | they stood where `sw_b` and the plus plane needed the copper |
| The return's vias beside C5 stand in one row at x 209.2, and at y 63.5 instead of 71 | they cut the plus plane between C5 and C6 in two |
| R11's via 0.55 mm lower; `sw_a` and `sw_b` under the transistors as wide as the 3.2 mm to their neighbours allows; five spare `l_filt` tracks gone | wider copper at the warmest places |
| Pours at the ends of the gate resistors, at K1's coil pins and at F1 (`l_sw`, `l_f`), vias in R152's pads | cooler parts' ends. The one of `l_sw` at F1 is kept short: it would also cool the copper under thermostat K18, which must feel a bad contact of K1 in time |

## What R2 changed, and why (2026-12-29)

| Change | Why |
|---|---|
| The 24 V supply's mains feed runs on the board: F4, R153, J3, J18, J19, K2, then PS2 | fuse and resistor hung in a cable; each thermostat has its own plug now. All six are in series: whatever opens takes the 24 V away |
| K2, a 12 V relay with 5 kV and over 8 mm between coil and contact, D21 across its coil, J16 4 ways | the controller can take the 24 V away itself. It adds to the thermostats and bridges none |
| R38 gone; NT1, 8 mm of copper at J6, joins low-voltage ground to earth | the old tie burned open at 23 A2s |
| l_filt keeps 3.3 mm to L1's pin 1 | 1.28 mm before in one spot; the two are the ends of one choke winding, and a surge appears between them |
| L1 is the 20 A type B82726S2203A020. **No other type without a new check** | the 24 A one resonates with C1 and would overload it (about 2.6 A against 2.0; now 0.5), and is out of stock; the 18 A one does not fit the holes. Same drawing and pins as the 24 A one; 1.6 mH, 4.5 mohm: 2.0 W cold and about 2.7 W hot at 15 A, 0.8 more than before. TDK's curve allows 15 A up to about 83 C of air |
| C5, C6 are TDK's 10 µF B32676G1106K, not the 9 µF B32676G1905K. Values only; Gerbers and drill files are the same | the 9 µF type has no authorised stock. Same case and pins; 20.5 A against 19.5, 850 A pulse against 765. The bus is 20.4 µF (18.4 to 22.4), so the trip test stops at 95 V (`TRIP-TEST.md`) |
| U15, U24, U40, U47 are Nexperia 74LVC1G17GV, not TI's SN74LVC1G17-Q1 | JLCPCB has 3 of the old one. U40 times the bias-loss trip: worst case 83 us with the old part, **135 with the -Q1 one and almost no margin at the start**, 74 with Nexperia's |
| R42, D4 and D5 move from T1 to the comparators; C183, 10 pF, new | the 90 mm run of the coil-current signal is now 3 ohm, not 1 kohm. Same delay within 2 ns, same trip levels |
| R153 stands between J3 and H2, R147 beside PS2 | R153 is always hot, 1.6 to 2.3 W. It has 10 mm or more to every plug, case and post, and copper that cools its joints: 88 C at 100 V mains instead of 135, by the sums. R147 is cold but for the moment of plugging in |
| R152 8 mm to the left, F3 0.6 mm toward the board's edge | R152 away from R153's heat; room for the thermostat's body beside F3 |
| TP60 to TP66 on top | 24 V, its return, bus fault, bias good, ct_zc, U12's input, ground |

**Fuse for F4: 315 mA slow, 5 x 20 mm, ceramic, Littelfuse 0215.315MXP.** It is not in the order. Never more than 315 mA.
