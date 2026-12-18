# Joined controller · J12 clearance and withdrawal · U218–U219

The selected power board is native-21 stage15b in the original root’s `hardware/CURRENT.tsv`, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. R8-VIA controller source SHA-256 is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. The enclosure distances below apply only to the historical R43 s57/U61 overlay.

**The 0.100 mm shift toward C75 retains 1.144049 mm around the expanded withdrawal path.** This passes the 1 mm local screen. The original mounting pattern still misses the separate 8 mm power-board screen. Keep the placement on hold for enclosure approval, with J4 disconnected and the quote unchanged.

## U218 · Compare the routed exports

The [joined controller](../joined/README.md) moves J12 by −0.100 mm along board X relative to the [J3 trial](../j3limit/README.md). The [export](export.sh) uses the same model library for both. The [OpenCascade comparison](j12.py) checks both X bounds of J12, its other four bounds and the unchanged bounding boxes of the board and remaining 342 components. This compares external extents. The [routing checks](../joined/check.sh) cover changes to internal drills and copper.

| Smallest local gap | J3 trial in mm | Joined in mm |
|---|---:|---:|
| Fixed J12 header | 1.466238 | 1.366238 |
| Straight withdrawal | 1.924195 | 1.846068 |
| Withdrawal with 0.500 mm added per face | 1.226041 | 1.144049 |
| With 0.600 mm added per face | 1.087762 | 1.004478 |
| With 0.610 mm added per face | 1.073978 | **0.990548** |

C75 is closest in every case. The [sweep](sweep.rs) uses a centered 9.8 × 5.7 × 7.75 mm plug box over a straight 30 mm vertical lift. Expansion increases the box on all six faces. The [two largest cases](cases.tsv) bracket loss of the 1 mm clearance because these boxes are nested. This is a geometric allowance for that box alone. It excludes latch motion, lead exit, cable bending, solder, actual plug dimensions and component placement tolerances.

## U219 · Check both mounting positions

The [R43 measurements](clearance.tsv) check J12 against the 33 power-class objects, the six supports and the surrounding assembly. The header remains 7.075875 mm from the power PCB on the original mounts and 9.575875 mm away after the controller and supports move 2.5 mm forward. The expanded withdrawal path leaves 6.600875 and 9.100875 mm respectively. The nearest surrounding object is the J13 barrier at 2.800875 and 5.300875 mm from that path. These distances to the power board and barrier are unchanged from the J3 trial.

The [historical harness model](../harness/README.md) excludes the obsolete probe and rim-sensor branches. The surroundings check also excludes the floor and checks supports separately. Verify the revised J12 lead and drain, latch access, actual withdrawal and the replacement support pattern on hardware. This comparison establishes neither electrical insulation nor current enclosure compatibility.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](check.sh) uses the completed J3 overlay and the [four board geometry hashes](../joined/geometry.sha256), then checks the [pinned outputs](results.sha256).
