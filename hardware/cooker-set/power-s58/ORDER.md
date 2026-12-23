# Ordering the power board s58

**Not released. An order needs the owner's yes.** Upload `fab/gerbers.zip`, then `../bench-cooker/order/bom.csv` and `cpl.csv` (they add BR1, RV1 and the clips to the lists in `fab`).

| Setting | Value |
|---|---|
| Board | 290 x 190 mm, 4 layers, 1.6 mm, stackup JLC041622-7628 |
| Copper | **2 oz outer and 2 oz inner** |
| Material | KB6164 TG135 |
| Finish, colour | ENIG; green with white print; remove the order number |
| Vias | epoxy filled and capped (776); the ten 0.8 mm ones tented |
| Board remark | "Material KB-6164 core with KB-6064 prepreg throughout; please state the laminate on the shipment documents" |

**Assembly remark, to paste.** It replaces the one in `../power-s57/fab/FAB-NOTE.md`, which leaves BR1, RV1 and F1 empty:

> Q2, Q3, Q5, Q6 upright on center drain shoulders. Jig toward Y=0 edge. Hold tab faces coplanar within 0.2 mm and perpendicular within 1 deg. Inspect both Q5-Q6 and Q3-Q2 metal gaps >=3.20 mm. Fit BR1, RV1 and both F1 clips. F1A and F1B: clip ears at the OUTER ends, no fuse. RV1 leads fit without bending. All five X190.5 bank holes stay open: seat the capacitors at X163 and X185.5. Mark H. R130 upright: use a loose part with leads of 32 mm or more. D3, D17: bend leads in a jig, not against the body. Selective solder only. Trim leads to <=2.5 mm below PCB.

**Check in the preview before paying:** C126 to C129 polarity (new part C542293); L1 centred on its four pins; F1A, F1B, BR1, RV1; J2 and J5 are C6708126.
Parts JLCPCB must buy or receive first, and the rest of the assembly rules, are still as in s57's `FAB-NOTE.md`.
