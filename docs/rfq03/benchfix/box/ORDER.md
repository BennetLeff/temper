# Ordering the box, and what to have ready

## Place the order

1. Make the files from a clean commit: `sh check.sh`, then `sh layout/package.sh OUT`. Upload `gerbers.zip`, then `bom-jlcpcb.csv` and `cpl-jlcpcb.csv`.
2. Options as quoted on 22 December 2026 ($295.17 before shipping): 180 × 120 mm, 4 layers, 1.6 mm, 1 oz outer and 0.5 oz inner copper, HASL with lead, vias plugged, 5 boards; Economic PCBA, top side, 2 assembled.
3. **Confirm Parts Placement is on in the uploaded draft** (set 22 December 2026, $0.45 on the quote), with "Do not confirm automatically" ticked. Check the $0.45 line is still there before paying.
   To set it again on a new upload: PCB tab, "Change PCB specifications", PCB Assembly section, Yes, then tick the box. Without the tick JLCPCB approves the placement itself after 72 hours.
   **Confirm Production File is on too** ($1.05), with its own "Do not confirm automatically" ticked; without that it approves itself after 48 hours. It is under the board's High-spec Options. JLCPCB waits for you to approve both the production files and the placement.
   **An order cannot be cancelled once board production starts**, and JLCPCB builds from the files as given.
4. At checkout choose **Review Before Payment**. JLCPCB says it holds the parts for up to 7 days. It is not confirmed for Economic PCBA.
   It matters because relay K1 had 4 in stock and P8 had 2 on 22 December 2026, and two boards need 2 of each.
5. Before paying, check: 65 part lines and 262 placements, none removed; P1 at 90° in the placement file; 2 boards assembled. If K1 or P8 has run out, stop and do not accept a substitute.
   P8 may be left off if you have the spare header below: it is easy to solder by hand.
6. When JLCPCB's placement picture or production files appear, look at P1, PS1 (body inside its printed box), every diode and LED, Q1, K1, and U40 to U44 and R27, which the preview does not draw.

Sources: JLCPCB's [review service](https://jlcpcb.com/help/article/review-before-payment-service-for-pcba-orders) and [assembly terms](https://jlcpcb.com/help/article/Terms-and-Conditions-of-JLCPCB-Assembly-Service), read 22 December 2026.

## Buy at the same time

Without these the boards cannot be tested. Quantities cover one box, its dummy harness and the cables to Bench 1.

| For | Part | Qty |
|---|---|---|
| P1 | Molex Micro-Fit 43025-0200 | 2 |
| P5 | Molex 43025-0400 | 2 |
| P2: dummy, and both ends of the Bench 1 cable | Molex 43025-1600 | 3 |
| P3: the same | Molex 43025-1200 | 3 |
| Micro-Fit contacts, 20 to 24 AWG | Molex 43030-0007 | 100 |
| Micro-Fit crimping | **buy pre-crimped Micro-Fit 3.0 female leads, 20 to 24 AWG**, instead of the contacts above and a tool. Molex's own tool, 63819-0000, is about $500: not worth it for one harness | about 60 |
| P4: dummy, and both ends of the Bench 1 cable | JST XHP-8 | 3 |
| XH contacts | JST SXH-001T-P0.6 | 40 |
| XH crimp tool | one made for JST XH (the Molex tool does not fit), or buy pre-crimped XH leads instead of contacts and tool | 1 |
| P8 | Phoenix 1803578 (2-way) | 1 |
| P12 | Phoenix 1803604 (5-way) | 1 |
| P10: TEST, BENCH and mains plugs. The mains plug carries a temporary wire during the bench test | Phoenix 1803617 (6-way) | 3 |
| P9 | Phoenix 1803633 (8-way) | 2 |
| P6, P7, P11 | 2.54 mm sockets: 2×7, 1×6, 2×6. Mark pin 1 | 1 each |
| Panel | 7 toggles; RESET push button, normally open; STOP push button, normally closed. **Gold or low-level contacts:** each switches only 0.3 mA at 3.3 V, and a poor STOP contact trips the box with no lamp | 9 |
| E-stop | latching, two normally closed contacts, rated to switch as little as 2.5 mA at 24 V. Schneider XB5AS8444 is the one in `../../benchdfm/Fixture-BOM.csv`; its lowest usable current is not confirmed. A poor contact trips the box, it does not hide the E-stop | 1 |
| Dummy harness | 24 V DC relays with a coil of 160 Ω to 3 kΩ, 2; switches for P4A and P4B, 2; switches or 2-pin jumpers for links L1 to L6, 6 | 10 |
| PWM source | the **original** Raspberry Pi Pico with header (Pico H, RP2040; **not a Pico 2**, which will not take the file), micro-USB **data** cable, jumper leads under 15 cm. Test it on a scope before the boards arrive | 1 |
| Spare | Phoenix 1803426, the P8 header: JLCPCB is nearly out | 2 |
| Multimeter | 0.1 % on DC volts, for the 3.3 V trip points | 1 |
| Supplies | two 24 V, floating and separate, and one 3.3 V, all with adjustable voltage **and** current limit; the 3.3 V one must set to 10 mV and the 24 V ones reach 27 V | 3 |

## When it arrives

Before any power: count the parts against the BOM; check that PS1's body fills its printed box; check pin 1 or the band on Q1, the diodes and every chip; look for solder drawn into the via holes 0.10 mm from these 15 pads: D8.1, R9.1, R52.1, R101.2, U11.2, U11.9, U12.10, U13.11, U14.10, U14.11, U16.11, U23.8, U25.2 (two holes), U31.10, U33.11; and C23.1, the next nearest at 0.11 mm;
then [BENCH-TEST.md](BENCH-TEST.md), from its first table. Keep the second assembled board untouched until the first has passed.
