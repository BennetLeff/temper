# Ordering the power board s59

**Not released. An order needs the owner's yes.** Upload `fab/gerbers.zip`, then `fab/bom-jlcpcb-order.csv` and `fab/cpl-jlcpcb-order.csv`. They already include BR1, RV1 and the fuse clips.

| Setting | Value |
|---|---|
| Board | 290 x 226.5 mm (L-shaped), 4 layers, 1.6 mm, stackup JLC041622-7628 |
| Copper | **2 oz outer and 2 oz inner** |
| Material | KB6164 TG135 |
| Finish, colour | ENIG; green with white print; remove the order number |
| Vias | epoxy filled and capped (877: 745 of 0.3 mm, 127 of 0.4, 5 of 0.5); the ten 0.8 mm ones tented |
| Board remark | "Material KB-6164 core with KB-6064 prepreg throughout; please state the laminate on the shipment documents" |

**Assembly remark, to paste:**

> Q2, Q3, Q5, Q6 upright on center drain shoulders. Jig toward Y=0 edge. Hold tab faces coplanar within 0.2 mm and perpendicular within 1 deg. Inspect both Q5-Q6 and Q3-Q2 metal gaps >=3.20 mm. Fit BR1, RV1 and both F1 clips. F1A and F1B: clip ears at the OUTER ends, no fuse. RV1 leads fit without bending. C208 and C218 stay EMPTY. R147: hold the body 3 mm above the board. T2: the two outer pins (1 and 2) toward the board's top edge, the single middle pin toward J1; keep its center hole clear. D3, D17: bend leads in a jig, not against the body. Preheat the board for hand soldering: power pins join 2 oz copper on all layers. Selective solder only. Trim leads to <=2.5 mm below PCB.

**Parts without a public JLCPCB number**, to be bought in or sent before the order: C201 to C207 and C211 to C217 (14 a board), D3, D17, T2, BR1, RV1.
**Stock read 2026-12-23:** K1 365, R152 11,287, F3 69.

**Check in the preview before paying:** C126 to C129 polarity; L1 centred on its four pins; F1A, F1B, BR1, RV1; J2 and J5 are C6708126; K1 is the **012D** (12 V) relay; D10's stripe on the pad away from the board edge; T2's pins as above.

**When the board arrives:** all 13 holes take nylon screws, washers and standoffs only. The live lead goes through T2 and then into J1 pin L; the neutral goes straight to N. Put an insulating sleeve over each, and tie both down so they cannot rest on the parts beside J16.

The remaining assembly rules are still in `../power-s57/fab/FAB-NOTE.md`; where they differ, this page wins.
