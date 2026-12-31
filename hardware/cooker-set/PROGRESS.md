# Where the cooker stands

Written 2026-12-30, on branch `cooker/s57-set`. This page is the story and the state. The reasons are in [README.md](README.md) (decision log),
the open points in [OPEN.md](OPEN.md), the fixed targets in [REQUIREMENTS.md](REQUIREMENTS.md), the comparison with the Control Freak in [PARITY.md](PARITY.md).

## In short

- **The first cooker is designed, on paper, from the wall plug to the glass.** Boards, program, coil, box, wiring, test methods and one order folder per manufacturer exist.
- **Nothing is built, bought or measured.** Every temperature, power and cooking result here is calculated or simulated.
- **It is not released for ordering or for mains.** Missing: quotes and one total price, JLCPCB's answer and preview, a qualified electrical reviewer, and the test gear.
- **It is not yet at parity with a Control Freak.** Close on paper in power, size and cooking functions. Behind in temperature range and holding, because the first build has a slow sensor under the glass.
- **The next real thing to happen is small:** a cold test of the better pan sensor, built in Mexico City.

## The goal

"Order, open the package from JLCPCB, plug in a board, and have a near working or working induction cooker."

| | Requirement | Today |
|---|---|---|
| H1 | 1800 W from a 120 V outlet | 1754 W typical on paper. Not met with the first build's flat sensor when a pot starts over about 45 °C |
| H2 | At least 1200 W with every suitable pan | 98 to 99 % of pans, on paper |
| H3 | Order, assemble, turn on | designed, not built |
| H4 | Our own coil, on our own jig | designed, not wound |
| H5 | Its own box and glass | 367 x 399 x 122 mm, every part drawn, not built |
| H6 | Parity or near parity with a Control Freak | partly, see below |
| H7 | Case easy to clean, then easy to make; no sharp corners, no rim, knob on the right | not met by today's box; new forms sketched, none chosen |

## How we got here

| When | What happened | Why it mattered |
|---|---|---|
| Before 22 Dec | Audit of the older "Bench 1" power stage | It showed a test setup, not a cooker. The goal became a whole cooker |
| 22 Dec | First set locked: power board s57, controller, panel; bench cooker, parts list, open items | First complete picture. s57 was then held: its noise choke did not fit |
| 23 Dec | 1800 W and 1200 W became hard requirements; Control Freak parity became the goal | s57 and s58 could not do it. **One new power board, s59,** was laid out by hand, reviewed, and given a pre-mortem that found two power-up faults |
| 23 to 24 Dec | Boards moved under the coil; box fully drawn in 3D; five fans became two; menu, timer and food probe written; order folders made | Box shrank from 407 x 474 to 367 x 399 mm |
| 24 to 27 Dec | Guard against an empty pan (four reviews); spill protection (five versions) | Safety layers. The guard has a price: the flat sensor cannot hold 60 to 90 °C well |
| 28 Dec | Sprung sensor through a hole in the glass chosen; coil's live lead moved; second earth path; case rules set | Infrared and coil-as-thermometer were studied and did not replace it. One Day Glass offers 4 mm black Neoceram with a plain hole |
| 29 Dec | Second revision of all three boards; program for them, reviewed three times; cooking functions, sharing a circuit, lock, HOT GLASS | Two separate models then put the power board's copper at 118 to 125 °C, limit 105. **s59 R2 must never be ordered** |
| 30 Dec | **s59 R3:** copper bars and an air guide, 91 to 93 °C at full current, 104.2 at worst. Processor speed put right; pan-swap rule; JLCPCB asked | Without the speed fix a sound cooker would have locked at START |
| 30 Dec | Sensor test moved to Mexico City; knob paused; boil-dry rule merged | First step into real parts |

**How we work.** The same loop each time: study, build, then a review by somebody who did not make it, fix, and record the decision. It has caught faults that our own checks passed:
a watchdog chip that could have kept the cooker from ever heating, a wrong cooling formula, copper 20 °C hotter than we had said, and a wiring table with two different plugs on one cable.

## What exists

| Part | State |
|---|---|
| Power board s59 R3 | Drawn and reviewed. Orderable once JLCPCB's engineers have accepted the copper bars and its preview is checked |
| Controller R2, panel R2 | Drawn and reviewed. No quote yet |
| Knob tab | Drawn. Knob itself paused |
| Program | Written. 157 of 157 tests pass on the computer; never run on the real boards |
| Coil and jig | Designed. A practice coil can be wound without any board |
| Box, wiring, cooling | Drawn and checked in 3D. The insides are current; the outside will be redesigned |
| Order folders | `SEND/`, one per manufacturer |
| Test methods | Low voltage, trip test, switching edges, first mains. None has been run |
| Whole check | Passed on a clean copy of `f3158eb02`; later commits changed papers, the sensor rig's judging script, and the sprung sensor's program (boil-dry rule, host tests only) |

## Against the Control Freak

| | Ours, on paper |
|---|---|
| Power, size, speed settings, timer, wall-power limit | equal or near |
| Range | 30 to 100 °C in the first build, theirs 30 to 250. With the sprung sensor 240, **still locked** |
| Holding | poor at 60 to 90 °C with the flat sensor: 21 % of pots within 5 °C after 4 h at 70 to 85 °C. With the sprung sensor all of them, in the model |
| Noise | about equal when idle or simmering, louder at a full boil and over 180 °C |
| Smallest pan | 18 cm, theirs 14 |
| Water, certification | nothing tested, no rating |

## In hand now

**1. Sensor test, stage 1a (cold, $146 estimated).** It asks whether the sensor's cap springs back, stays dry and bears pans pushed sideways.
**Do not print the A1 file of 30 December** (`~/.local/share/temper/sensor-1a/sensor-1a-jigs.gcode.3mf`): it has the old collar, which never reaches the disc. The jigs are corrected here; they need a new print file and the owner's yes. Shops and prices: `BUY-CDMX.md` beside it, about 1,890 pesos before the aluminium,
small parts, and the silicone's shipping and tax. Not found: an 18 mm punch; a printed cutting guide replaces it. Nothing bought.

**2. Boil-dry rule for the sprung sensor: merged on 30 December with the owner's yes.** 156 of 156 tests pass.
Over 280 °C at 100 °C boiling point, both pan models together: 29 to 1 of 800 pans that dry evenly, 664 to 180 of 1,600 that dry unevenly.
Price: long reductions take 1.25 to 1.5 times as long; a stuck pan sensor may be noticed later (1,375 of 4,571 such cooks still heat after 20 minutes, 1,352 before); more stops at the 45-minute limit
when a pot of water is set over about 103 °C at Mexico City's height.
An independent review then found that a warm start, STOP and START or a turn of the knob got round it (up to 425 °C). Fixed and merged on 31 December, in the model only: 279 to 9 of 4,013 such cooks over 280 °C.
Price: a big pot started warm only simmers, and the panel says so. The sprung sensor stays locked.

**3. JLCPCB:** asked on 30 December whether its machines solder our copper bars. Answered on 31 December: not guaranteed for 16 of the 31, and its engineers decide only from the uploaded files, before payment. A no means other bars, then a new layout review and heat check.

**4. Knob:** paused. The dome samples are in Austin. The 10 x 5 mm magnet, magnetised across its width, is still missing.

## What is not solved

- **Over 100 °C stays locked.** With a sound sensor 13 of 99 swapped pans still pass 280 °C in the model. Thin pans that dry unevenly, or get liquid while very hot, do too.
- **A hard switching edge at full voltage may not finish,** and no cure is proven. Hence no more than 20 A in the coil without tests and the reviewer's written yes.
- **Power board heat has 1 °C of margin** in a hot kitchen with slow fans. Only a measurement settles it.
- **Radio noise:** about 31 dB over the US limit at 70 kHz by calculation. A separate filter board is needed before regular use on a house circuit.
- **Spills** have been designed for, never tested with water.

## What it will cost, as far as known

Our estimates in US dollars, before tax, shipping and duty (`bench-cooker/summary.txt`). No board has a quote.

- **The cooker itself: 4,577 to 7,633,** of which the boards are 2,021 to 2,704 (five of each made, two assembled).
- **With every tool and all test gear bought new: 9,358 to 26,920.** Some gear has no price yet. Rent it or use a laboratory instead.
- **Sensor tests:** 146 for 1a, 542 for 1b (hot), 651 for a whole sensor in real glass. Each only if the one before passes.

## Decisions waiting for the owner

| Decision | Recommendation |
|---|---|
| Buy the parts for stage 1a | yes, silicone first: its stock is not shown |
| Who is the electrical reviewer | look now; no heating before their yes |
| Test gear: rent, or test at a laboratory | rent or laboratory, not buy |
| Three L1 chokes, about $51, before they sell out | yes |
| Upload the boards for JLCPCB's preview and quotes | yes, now: it decides about the bars only from the files |
| Burnt-sugar test on the sensor rig | yes |
| START while the glass still cools, at 60 instead of 50 °C | not needed; saves 2 minutes at most |

## The way from here

1. Now: print the jigs, measure the hollow under the pans, buy the parts of 1a, find the reviewer.
2. If 1a passes: hot test 1b, then a whole sensor in real glass.
3. Meanwhile: JLCPCB's review of the bars, preview and quotes; one total price; then the order for the boards.
4. Wind the practice coil. It needs no board.
5. Boards here: low-voltage tests, trip test, switching edges, then the reviewer's yes, then mains in steps.
6. First supervised heat with the flat sensor, up to 100 °C. Measure what the models only guess.
7. Case redesign, knob, sprung sensor, and only then the range over 100 °C.
