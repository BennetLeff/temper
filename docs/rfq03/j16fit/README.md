# J16 feedback connector fit · U511–U513

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep J4 disconnected.** J4.1 on stage15b carries 15 V. No mating harness, powered test, purchase or manufacture is authorized by this study.

Only the [combined controller trial](../j4split/merged.sha256), PCB SHA-256 `65e59d6a47a3585796a1d51fa295788ca694fba6ca4e819a52cc143448cc1621`, contains the exact studied layout. The [RFQ 03 originals](../originals.sha256) are unchanged. All external distances are for the [historical R43 overlay](../harness/README.md) using the separate U61 comparison. They cannot establish fit in an enclosure for stage15b. Dimensions below are millimetres.

## U511 · Verify the mounting side and mating pair

[JST GH catalogue, pages 1–3](https://www.jst-mfg.com/product/pdf/eng/eGH.pdf#page=2), reviewed 17 December 2026, gives the top-entry BM02B-GHS-TBT, two-way GHR-02V-S housing and SSHL-002T-P0.2 contact. The wire range is AWG 30–26 with insulation Ø0.76–1.00. Confirm the actual crimp, housing key, latch, polarity and temperature rating on the assembly. The catalogue drawing is a reference. There is no qualified wire assembly in this trial.

The [reader](cases.rs) inspects the board's actual front-side footprint at (221.225, 72.200), zero rotation. The mounting-face view places circuit 1 at X 220.600 on bias_good_j16 and circuit 2 at X 221.850 on selv_gnd, both at Y 74.150. Preserve cavity numbering when viewing the opposite side of the mating housing.

| Top-entry reference | Combined PCB |
|---|---|
| 1.25 pitch, signal width 0.60 | Two 0.60 × 1.70 signal pads with 1.25 centre distance |
| Retention pads 1.00 × 2.80 | Centres (218.750, 70.800) and (223.700, 70.800) |
| Signal centre to inner retention edge 1.35 | 2.475 − 0.50 − 0.625 = 1.350 on each side |
| Rear row edge to signal edges 3.90 and 5.60 | 69.400 to 73.300 and 75.000 |

These are bounding dimensions. They exclude pad corner cutback, actual stencil transfer and registration. The header F.Fab outline is 5.75 × 4.25 with its centre at (221.225, 71.825). The new STEP body has X bounds 160.350–166.100 in the R43 frame, leaving 1.900 to the board edge at X 168. The retention pads leave 1.800. R123 is the closest other solid, 6.244474 away.

## U512 · Reserve withdrawal and release access

Translate KiCad XY to (X − 58, 110 − Y) and place the exported slab bottom at Z 23. The header body centre from F.Fab then lies at (163.225, 38.175) in the original pose. The alternative moves the controller and all six supports by −2.5 in enclosure Y. The STEP slab top is Z 24.51. The 24.6 handoff plane is 0.09 higher.

Use a centred 3.75 × 4.35 plug allocation spanning 1.60–7.30 above the slab. Its height is 5.70 and the depth includes the assembly reference. For a wider check, bound the entire 5.75 header width, keep 4.35 depth and add 0.50 on every face. Simulate 30 straight up for withdrawal. A separate 12 × 12 square from 4.25 above the slab to the same withdrawal height tests a tool allocation. Each is checked against other solids. The plug and tool deliberately exclude J16 itself. These boxes cannot demonstrate actual latch travel, an operator's grip, or access with the leads attached.

| [Minimum distances](clearance.tsv) | Other controller parts | R43 original mounts | R43 forward mounts |
|---|---:|---:|---:|
| Seated plug | 6.267827 | 13.987151 | 14.074699 |
| Straight withdrawal | 6.267827 | 5.994661 | 4.560720 |
| Expanded withdrawal | 5.701939 | 5.298296 | 3.864355 |
| Tool allocation | 4.410018 | 3.800731 | 2.366790 |

R123 limits the local comparisons. The fascia limits withdrawal and tool access. The modelled foot bounds the external seated case. The 33 historical power-class objects stay at least 52.488918 from these four cases across both poses. The [STEP distance replay](j16.py) loads all 344 components and the board, checks supports separately, and uses the same historical exclusions as [the J12 study](../joinfit/README.md). The floor is excluded and two obsolete harness paths remain absent. No electrical clearance or isolation conclusion follows.

## U513 · Bend inboard

A pair of Ø1.00 leads at 1.25 pitch fits a radius 1.125 circle if the exits stay centred. Add 0.375 for path error and 0.004 for chord approximation. The 32 equal segments of a radius 10 quarter circle deviate from the arc by at most 0.003012. The radius is a proposed routing allowance. Confirm actual bend and strain-relief requirements with the wire and harness suppliers.

In the original frame the local pair leaves at Z 31.81, runs straight up to Z 40, bends toward decreasing X and continues straight to (138, 38.175, 50). The first straight is 8.19 long. The forward case moves this entire path with the board. Both retain 9.273680 to the closest controller part, at least 13.978434 to the surrounding assembly and at least 27.563211 to the Wi-Fi coax. Turning outward instead toward X 190 intersects the U-wrapper in **both** poses. The recorded −1.504 is centreline distance minus the allocated radius. It is a collision flag, not a penetration depth.

Keep the inboard corridor available for the local exit. Reserve removable restraint and slack for a straight unplug before committing any downstream route. The far-end source, routing, interaction with updated harnesses, maximum pull, movement under vibration, service sequence and signal integrity remain open. There is no approved source for this feedback on stage15b.

Run `sh docs/rfq03/j16fit/check.sh /Users/bennet/Desktop/temper "$absolute_combined_board"` from the integration checkout. Use the same KiCad 10.0.4, Rust, OpenCascade and historical inputs as the [full harness replay](../harness/check.sh). The [runner](check.sh) enforces the exact PCB and connector-model hashes, rejects four footprint mutations, recreates both STEP exports and compares all 70 clearance rows. The 1 mm local and 8 mm historical power screens are project comparisons only.
