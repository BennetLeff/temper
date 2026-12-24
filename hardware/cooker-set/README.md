# Cooker board set

**What it must do: [REQUIREMENTS.md](REQUIREMENTS.md). On paper s59 reaches 1800 W; nothing has been built or measured.**

The boards and firmware that belong together for the 120 V bench cooker. Power board changed 2026-12-23. **Not released for ordering or for mains.**

| Part | Folder | Board file SHA-256 |
|---|---|---|
| Power board for 1800 W **s59**, reviewed twice | `power-s59` | `ac696873408c15c0…` |
| Power board s58, only the base s59 is built from; never order it | `power-s58` | `1f2519476ca3b7b1…` |
| Controller R8-VIA | `controller-r8via` | `6dc18e60b5d52bc0…` |
| Panel (K3 buttons) | `panel/board/ui.kicad_pcb` | `6c56d55e49aab57f…` |
| Knob sensor tab (A1-Q1 sensor) | `panel/board/tab.kicad_pcb` | `5893738d9b5d4676…` |
| Coil: jig, former, acceptance | `coil` | |
| Box and glass | `enclosure` | |
| Later pan sensor for 100 to 250 °C, C1 | `sensor-c1` | |
| **Technical design, for a reviewer** | [`DESIGN.md`](DESIGN.md) | |
| **What goes to each manufacturer** | [`SEND`](SEND/README.md), made by `send.py` | |
| Firmware | `../../firmware`, this branch | the commit you have checked out |

**Decision:** s59 is the cooker's one power board ([one-board](one-board/README.md)): capacitors, soft start and wall-current sensor included. s57 and s58 are its sources and must never be ordered. `power-s59/edit.py` lists every change and `sh boards.sh FOLDER` rebuilds it.
**Power:** calculated 1754 W typically with the reference pan and 1200 W or more with 98 to 99 % of pans, at 28 A in the coil. It starts at 17.5 A until measurements allow more. The stage 15b board (`9a9c43c6…`) is not part of this set and must never be plugged into this controller: its J4.1 is a 15 V supply, and R8-VIA expects the BIAS_GOOD logic signal there. s59 has BIAS_GOOD on J4.1 through R146.

**Parts lists:** the controller, panel and tab lists come from the quotation archive `8e496ef32ef5…`, not from the board folders. The controller folder's own list still had the older R23, R24, R47 and R152. The archive has the Vishay 0.1 %, 25 ppm parts. The controller also needs every 0.300 mm hole filled and capped (POFV), see `QUOTE-ONLY.md` in the archive.

**The cooker around the boards:** [bench-cooker](bench-cooker/README.md) has the wiring, build order and priced parts list.

**Check:** `sh check.sh` (macOS, KiCad 10.0.4, about 3 minutes). It checks:

- every file against `SHA256SUMS`;
- all three cables pin by pin, with injected faults: J4–J4 (16-way), J7–J7 (12-way), J8–J9 (10-way);
- the firmware's processor and expander pins against the nets on the controller's pads, and that a swapped pair is caught;
- the firmware's sensor scaling (pull-ups, dividers, filters, bus and tank-current ratios) against the fitted resistors;
- the pads and holes of every part on the power board against its maker's drawing, and that s57's wrong L1 is caught;
- the sprung sensor C1 against the box's parts;
- the box in 3D: no two parts overlap, the top and tray lift off, every print fits the printer; the deck under 15 and 50 kg; the machined parts; that `SEND/` holds the present files;
- the box: fit, distances from live parts, the coil's metal-free zone, lead lengths, airflow estimates;
- every probe point and trip limit in the low-voltage test method against the power board;
- the plug-in surge calculation;
- the bench cooker's wiring table, added order lines' positions and parts totals, and that a reversed plug is caught;
- the arithmetic and refusals in `bringup.py`;
- KiCad design rules on all four boards: no errors, no unconnected items, no schematic mismatches.

It does not check the crimped cables themselves, stock, thermal behaviour, or anything on real hardware.

## Decisions, 2026-12-22

**Plug-in surge: no limiter, no board change** (*replaced 2026-12-23 by the soft start on s59; the figures below are the case without it*). The bus has only 18.4 µF of film capacitor. Worst calculated case, plugged in at
the crest of 140 V through a very stiff source: 623 A for about 20 µs, 3.9 A²s. That is 41 % of the capacitors' pulse
rating, about 16 % of the rectifier's rating scaled to so short a pulse, 1.7 % of the 25 A fuse's melting energy, and 7 % of the
lowest estimate for the 20 A bench fuse. Ordinary outlets give about 100 A. See `inrush.txt`.

**The surge did expose a firmware fault, now fixed for plug-in.** It lifts the bus to about 290 to 390 V, which takes 2 to 4 s to bleed
down. The firmware latched an over-voltage fault at 231 V even before start-up, so up to about half of plug-ins at high line
would have stopped the cooker until it was unplugged, with the same odds next time. It now waits for the bus to settle.
**While heating, the trip is unchanged:** a plug that bounces near the line crest can still stop the cooker until it is unplugged.
COMMISSIONING step 9a now measures both.

**The firmware had the wrong sensor values for this controller, now fixed.** R8-VIA changed the coil and heatsink sensor
resistors; the firmware still had the older ones, so both sensors would have read about 23 to 35 °C high (calculated). `pins.py` compared
connections, not values, so the first version of this set missed it. `analog.py` now covers it.

**Test method: no board change.** `firmware/components/power/BENCH-S57.md` tests the assembled board with the transistors fitted, from
isolated low-current DC supplies, with no mains on the board. It does not prove the response to a real 70 to 115 A fault.

**Rectifier BR1, RV1 and the fuse clips: the factory fits them.** This reverses the same-day decision to leave them to you. A 2 mm plate on the bench heatsink
makes room for a factory-soldered BR1 (`bench-cooker/br1.txt`). The files in `power-s59/fab` include them.

**Still open:** see [OPEN.md](OPEN.md), the one list of decisions and work left. A build starts INHIBITED (no power) until calibration.

**Known limit, not fixed:** the coil sensor cannot tell a cold coil from a broken wire below about 8 °C. With worst-case supply and
converter errors that rises to roughly 17 to 22 °C, and the cooker would then refuse to start. Measure it on the first controllers.
