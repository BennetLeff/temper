# Ordering the power board s59, revision R2

The print must say **TEMPER POWER S59 R2** and 2026-12-29. A board that says only S59 is the older one and does not go with the new controller's 4-way cable.

**Not released. An order needs the owner's yes.** Upload `fab/gerbers.zip`, then `fab/bom-jlcpcb-order.csv` and `fab/cpl-jlcpcb-order.csv`. They already include BR1, RV1 and the fuse clips.

| Setting | Value |
|---|---|
| Board | 290 x 226.5 mm (L-shaped), 4 layers, 1.6 mm, stackup JLC041622-7628 |
| Copper | **2 oz outer and 2 oz inner** |
| Material | KB6164 TG135 |
| Finish, colour | ENIG; green with white print; remove the order number |
| Vias | epoxy filled and capped (975: 801 of 0.3 mm, 169 of 0.4, 5 of 0.5); the ten 0.8 mm ones tented |
| Board remark | "Material KB-6164 core with KB-6064 prepreg throughout; please state the laminate on the shipment documents" |

**Assembly remark, to paste:**

> Q2, Q3, Q5, Q6 upright on center drain shoulders. Jig toward Y=0 edge. Hold tab faces coplanar within 0.2 mm and perpendicular within 1 deg. Inspect both Q5-Q6 and Q3-Q2 metal gaps >=3.20 mm. Fit BR1, RV1 and both F1 clips. F1A and F1B: clip ears at the OUTER ends, no fuse. RV1 leads fit without bending. C208 and C218 stay EMPTY. R147 and R153: hold the body 3 mm above the board; R153 with high-melting solder if you have it. F4: holder only, no fuse. K2 is the 12 V relay. T2: the two outer pins (1 and 2) toward the board's top edge, the single middle pin toward J1; keep its center hole clear. D3, D17: bend leads in a jig, not against the body. Preheat the board for hand soldering: power pins join 2 oz copper on all layers. Selective solder only. Trim leads to <=2.5 mm below PCB.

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

Thin: C2181873 (C0603C102J5GACTU, 19 a board) 54 for 38; F3 69 (2026-12-23). Enough: BR1 **C526644** 91, RV1 **C1527834** 109, K1 365 (2026-12-23), K2 800, F4's holder 8,000, J3/J18/J19 21,663, J16 71,421, the 74LVC1G17GV 1,701.

**Check in the preview before paying:** every part below whose angle was changed for R2: J4 (pin 1 at the board's left), PS2 (its two mains pins toward J3's side), T1 on its four pads, K2 (coil pins at the board's top edge), J16 (pin 1 at the left). **RV1 will look wrong:** JLCPCB's own drawing has its second lead on the other side; ours follows Littelfuse's sheet. Ask them to fit it by the holes. **U41, U42: JLCPCB gives no drawing; compare pin 1 with the print by eye.** C5 and C6: four pins each, 37.5 x 20.3 mm. C126 to C129 polarity; L1 centred on its four pins; F1A, F1B, BR1, RV1; J2 and J5 are C6708126; K1 is the **012D** (12 V) relay; D10's stripe on the pad away from the board edge; T2's pins as above.

**When the board arrives, first of all, mains off and nothing plugged in: fit F4's fuse,** before F1's fuse and before the thermostat K18 is glued beside it. F4 stands between two live places: later, take its fuse out only with the plug pulled, 60 s waited, and a plastic fuse puller.
Then: all 13 holes take nylon screws, washers and standoffs only. The live lead goes through T2 and then into J1 pin L; the neutral goes straight to N. **Meter it before the cord is ever plugged in: from the inlet's L pin to F1's clip nearest J1, under 1 ohm; from its N pin to that clip, F1's fuse out, open.** Swapped, everything works and the fuse sits in the neutral. Put an insulating sleeve over each, and tie both down, the live one so that it cannot touch J16's plug. **R153 is always hot (160 to 195 C on its face by Vishay's curve): no wire within 10 mm of it.** Unplug the thermostats at J3, J18 and J19 one at a time, mains off in between: each must take the 24 V away. The controller's sounder plug (J17 there) fits these three sockets too: keep it away from them.

**Other rules, brought here so this page stands alone:**

- U41/U42 are RECOM **R24C2T25/R-R** (C9900245652). JLCPCB's matcher offers C22466894 "R24C2T25-R": reject it. Moisture level 3: have them baked.
- D3/D17 are **Good-Ark** 30KPA150CA; C19111562 is another maker's part.
- Q2, Q3, Q5, Q6: one lot of IPW65R018CFD7 for the whole order, four per assembled board plus four spare.
- C5/C6: **10 µF, 750 V, four pins.** TDK's sheet does not explain DigiKey's "Z 1". So before one is soldered, look: four pins of 1.2 mm at 37.5 x 20.3 mm, at least 5 mm long, body at most 30 x 45 x 42 mm, "750" and 10 µF printed. Not B32676T (low, other pins), not B32676G1905 mixed with it: both of one board must be the same type.
- J2/J5: solder paste in quadrants round the 5.2 mm hole; keep the hole clear.
- First board, before power: look for solder bridges under C8, C10, C11, C15, C17 and C145 to C148 beside the gate drivers.
- J16's holes have a 0.265 mm ring, over the 0.254 mm JLCPCB asks for on 2 oz copper; its placement angle is 180, as the controller's J14.

## What R2 changes, and why (2026-12-29)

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
