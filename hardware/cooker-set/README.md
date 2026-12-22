# Cooker board set

The boards and firmware that belong together for the 120 V bench cooker. Locked 2026-12-22. **Not released for ordering or for mains.**

| Part | Folder | Board file SHA-256 |
|---|---|---|
| Power board s57 | `power-s57` | `609c901d49151b26…` |
| Controller R8-VIA | `controller-r8via` | `6dc18e60b5d52bc0…` |
| Panel (K3 buttons) | `panel/board/ui.kicad_pcb` | `6c56d55e49aab57f…` |
| Knob sensor tab (A1-Q1 sensor) | `panel/board/tab.kicad_pcb` | `5893738d9b5d4676…` |
| Firmware | `../../firmware`, this branch | the commit you have checked out |

**Decision:** s57 is the cooker's power board. The stage 15b board (`9a9c43c6…`) is not part of this set and must never be plugged into this controller: its J4.1 is a 15 V supply, and R8-VIA expects the BIAS_GOOD logic signal there. s57 has BIAS_GOOD on J4.1 through R146.

**Parts lists:** the controller, panel and tab lists come from the quotation archive `8e496ef32ef5…`, not from the board folders. The controller folder's own list still had the older R23, R24, R47 and R152. The archive has the Vishay 0.1 %, 25 ppm parts. The controller also needs every 0.300 mm hole filled and capped (POFV), see `QUOTE-ONLY.md` in the archive.

**Check:** `sh check.sh` (macOS, KiCad 10.0.4, about 2.5 minutes). It checks:

- every file against `SHA256SUMS`;
- all three cables pin by pin, with injected faults: J4–J4 (16-way), J7–J7 (12-way), J8–J9 (10-way);
- the firmware's processor and expander pins against the nets on the controller's pads, and that a swapped pair is caught;
- KiCad design rules on all four boards: no errors, no unconnected items, no schematic mismatches.

It does not check the crimped cables themselves, stock, thermal behaviour, or anything on real hardware.

**Still open before an order:** s57 inrush control and a low-voltage test method with its bridge transistors already fitted, the fit of R8-VIA and the display in the enclosure, out-of-stock parts, and calibration. A build starts INHIBITED (no power) until calibration.
