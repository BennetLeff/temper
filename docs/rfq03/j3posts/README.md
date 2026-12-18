# Controller diode move and J3 seating · 18 December 2026

**Engineering review only. Keep J4 disconnected.** The selected stage15b PCB remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. It supplies 15 V at J4.1. The original R8-VIA controller expects logic there. The experimental controller isolates that pin. Its separate J16 input still lacks a qualified source, cable, protection and target firmware. No fabrication or assembly changes are authorized.

## U595–U597 · Distinguish seating from placement

The [JST XH drawing, pages 2 and 4](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf#page=2) shows Ø0.90–1.00 mm holes, 2.50 mm pitch, nonaccumulating ±0.05 mm pitch tolerance and 0.64 mm square posts. It flags hard board material for further review. The controller first-lot request still needs acceptance for the actual holes after plating. All six XH headers, J3, J7, J9, J10, J12 and J15, have nominal Ø0.950 mm holes. No change to those holes is proposed.

Local OpenCascade sections on the [compiled controller](../sourceboard/README.md) took 31 posts at each of Z = 0.095 and 0.900 mm. Both cuts lie inside the exported 0–1.51 mm substrate solid. The project thickness setting is 1.6 mm. The two outer post centers on each header moved 0.300 mm between sections. The other 19 centers coincided. This describes the library solids. The part drawing alone cannot establish the installed deflection.

A centered straight square needs a circle at least 0.905097 mm across. Its radial corner reserve in a 0.950 mm hole is only 0.022452 mm. Two opposite projected corners of the bent model span √(0.640² + 0.940²) = 1.137190 mm. A rigid vertical bore within the requested range cannot contain that model at both planes. Actual stamping, corner radii, elastic fit, force, finished pitch and post shape need physical confirmation. **Do not enlarge the bores based on the rigid solid.**

The [pin-1 placement study](../j3gap/README.md) retains its 0.987983 mm failure at +0.500°. Its failing pose moves pin 1 by 0.100 mm and pin 4 by about 0.165 mm. If **both outer axes** of the rigid header instead stay within 0.100 mm of nominal, their midpoint displacement is at most 0.100 mm by convexity. The midpoint is (210.000, 23.570875) mm. It differs from the center of the housing and the ends of the bent tails. The fresh interval check about this midpoint cleared 1.007017 mm across 36 body pairs and eight edge comparisons, using ±0.500° per body, 0.100 mm radial motion per part and 0.100 mm edge travel. This condition has not been demonstrated in assembly.

A second test allowed straightening. With a nominally aligned Ø1.000 mm bore, a straight square displaced 0.050 mm in board Y still fits because its farthest corner radius is 0.489183 mm. Move D2 or D4 by 0.100 mm in the opposite direction. Both local solid comparisons returned **0.991125 mm**, below the 1 mm screen.

## U598–U603 · Verify the two diode moves

The [exact edit](../tailmove/route.patch) moves both parts by +0.080 mm in board Y and adjusts their four connected trace endpoints. The input is the compiled U561 board. After the KiCad 10.0.4 refill, the [output pins](../tailmove/trial.sha256) distinguish the revised board from its predecessor.

| Controller copy | PCB SHA-256 |
|---|---|
| Compiled, U561 | `e9875429f8a6d2eb3fc9143f3aef6f16053d9ba0a726d698dcd44c886a00345e` |
| Shifted, U598 | `b3a1d30bbc506c1f937ef3678c9f612ab4c0daf2473b4210485cc7c43ac45bce` |

The local board passed nine DRC and schematic parity runs, DFM and 22 layout checks. The eight branches retained +0.175 mm projected coverage. The longest, C42, remained 2.993422 mm. All 56 clock and analog records and eight feedback records matched. Only two placement records and four IPC pad positions changed. The smallest nominal rear opening gap to 1,334 via drills increased from 0.157407 to 0.162142 mm. These checks do not qualify fill, cap, solder transfer, stencil registration or sensor noise.

All 44 midpoint comparisons remained above 1.007017 mm. Both previously failing straightened poses gave **1.071125 mm**. With 0.100 mm additional radial post error and ±0.500° rotation, the 32 rear projection bounds reached a minimum of **1.010766 mm** at C44 to J3.4. The moved diodes each cleared 1.011362 mm. Prefer the shifted copy for the next physical fit review. The tolerances still require evidence.

## U604–U605 · Project integrity and replay status

The local comparison verified two distinct PCBs and **47 identical supporting files**. It rejected swapped variants, changed schematic, project or symbols, an unexpected plot, a missing footprint table and a linked replacement. The Mac connection dropped during the combined replay. The individual U600 run completed and a native comparison confirmed both existing review directories during a brief reconnection. Its final status, the full cold controller rebuild, the remaining image pairs and the combined 97-suite receipt have not been verified. This checkpoint contains the measured results, the [KiCad replay](../tailmove/README.md) and a [separate analytical check](../postcheck/README.md). The local OpenCascade scripts and the combined build wrapper still need to be synchronized from the Mac. The individual KiCad results and the independent calculation are separate records.
