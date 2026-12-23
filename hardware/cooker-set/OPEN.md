# Open items: decisions and to-do

Updated 2026-12-22. "Blocks" says what cannot happen until the item is closed. Nothing here is released for ordering or mains.

## Your decisions

| # | Decision | Recommendation | Blocks |
|---|---|---|---|
| D1 | Who is the qualified reviewer? | An electrical engineer with mains power-converter experience | BENCH-S57 step E, and all mains work |
| D2 | Buy the donor cooktop and an LCR meter now? About $150 to $275 | Yes: it gives an early answer on the coil. Full acceptance also needs a scope, a signal source, a four-wire resistance reading and an insulation tester | Coil choice, base and frame |
| D3 | Borrow, rent or buy the test gear? | Borrow or rent; bought new it can exceed $10,000 | BENCH-S57 steps B to F |
| D4 | Order the controller and panel first, then the power board? | Yes, as in the plan, once step 5 gives the full total | Everything after |
| D5 | Is a 20 A outlet available for the isolation transformer? | If not, choose a transformer with a 15 A plug. Either way confirm its output is not bonded to earth | First mains |
| D6 | Send the open questions to JLCPCB | Send them with the step 5 quote | Power board order |

## The reviewer decides

| # | Question |
|---|---|
| R1 | Is the bus calibration in BENCH-S57 D1 good enough to set the "verified" switch? |
| R2 | Is a full-current (70 to 115 A) trip test needed before mains? |
| R3 | Is the coil sensor's insulation acceptable, winding to low voltage? And the glass, between the winding and a pan people touch? |
| R4 | Are the bench cooker's covers, earth, fuse and stop switch acceptable? |
| R5 | The listed variable transformer reaches 130 V. Is that enough in place of the 132 V points? |
| R6 | The remaining COMMISSIONING items that BENCH-S57 lists as not covered |

## To do before an order (step 5)

| # | Item | Blocks |
|---|---|---|
| T1 | Refresh stock. Last read 11-12 December: L1 and J6 out; U21 zero; U14 ten for three boards | Any order |
| T2 | Get quotes for the controller, the panel and the knob tab. None is on record here | The total |
| T3 | Refresh the power board quote ($590.09 plus about $411 to $562 of parts JLC did not price) | The total |
| T4 | Settle the magnetic knob: magnet, size and holder that the panel tab accepts. Heating cannot start without it | First heating |
| T5 | Transistor spacing (S34): written acceptance that the metal gap is at least 3.20 mm, or a fixture | Power board order |
| T6 | Drain-copper and fuse (S33): bench uses the 20 A CCMR020; whether F2 opens before it is unproven | Product, not bench |
| T7 | Read a live price for every line in `bench-cooker/parts.csv` that is still an estimate | The total |
| T8 | Hard-to-get parts: the exact blower (BFB1012VH-F00, or prove a substitute's tachometer), the MPM-90-15ST supply, and the 104GT-2 bead (marked obsolete at Mouser) | Cooker parts order |
| T9 | Quote the G11 coil former, in case the donor coil fails | Cooking on a wound coil |
| T10 | Confirm the display's pin order against panel J3, and the 10-way cable pin 1 to pin 1 | Panel power-up |

## To do in firmware before mains

| # | Item |
|---|---|
| F1 | **A bench-cooker limits setting that can only lower the normal limits.** It needs: a pan limit near 130 °C as read under the glass (today 250 °C, so a dry pan is not stopped); coil 105 or 130 °C (today 165 °C); heatsink 80 °C (today 95 °C); and the coil blower at full speed whenever heating |
| F2 | Stop or limit power when the board fan fails. Today it is only logged, and the heatsink fan's speed is not seen at all |
| F3 | Trial changes for U18 to U25 are not merged |
| F4 | Aluminium pans: no detection yet, and one may trip the current limit at start. Do not use them |

## To measure on real hardware

| # | Item |
|---|---|
| H1 | The coil sensor cannot tell a cold coil from a broken wire below about 8 °C, or 17 to 22 °C at worst. Measure it on the first controllers |
| H2 | How often a loose plug while heating stops the cooker until it is unplugged |
| H3 | Resonant capacitor temperature at 17.5 A with the board fan running (S25) |
| H4 | Blower tachometer pulses per turn |
| H5 | Heatsink and air temperature under the closed cover with both fans on. The 72.8 °C estimate is for open air at 30 °C; about 36 °C around the sink already brings it to 80 °C without a fan |
| H6 | Calibration: every build starts with power off until it is done |

## Waits for the enclosure

- R43 enclosure: R8-VIA parts and the display mount overlap it.
- J1 is a 15 A terminal. The product's inlet rating and the off-board interference filter are not settled.
- Factory fitting of BR1 needs a heatsink mount that allows for it. The bench one does not.
- The pan sensor through the glass: custom parts, drilled glass, and the drop test.

## Housekeeping

- `35b385e3e` and the last small fixes in step 3 have had no independent review.
- `52bffb6fd` on `codex/rfq03-j4f-1219` is not pushed.
