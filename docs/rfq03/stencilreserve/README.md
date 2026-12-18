# U4 paste geometry on the seven-via controller trial · U426–U428

**The revised openings retain 14 µm of modeled clearance under the three-mark constraint and at least 4.262 µm under the board-centre constraint.** Both results include a 25 µm local allowance. The board, footprint library and exports exist only in the replay directory. Keep all 1,335 vias filled and capped. Keep J4 disconnected and manufacturing on hold.

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. All geometry below concerns the [U357 controller copy](../clockstitch/outputs.sha256).

## U426 · Recover area at the corners

The [new outlines](outline.rs) recess sides facing a drill in either direction. Each contains a 922 × 792 µm rectangle. A side facing the land boundary stays flat. A side facing a neighbour extends to 495 µm from the aperture centre at each end. The 1.400 mm grid and 410 µm web remain unchanged.

| Opening | X recess, flat end / slope end along Y | Y recess, flat end / slope end along X |
|---|---:|---:|
| Four corners | 114 / 201 µm | 69 / 245 µm |
| Top and bottom centres | 145 / 260 µm | 150 / 300 µm |
| Left and right centres | 152 / 262 µm | 220 / 398 µm |
| Centre | 180 / 324 µm | 254 / 432 µm |

Subtract each recess depth times the sum of its two offsets from the bounding rectangle. Depths are 34 µm in X and 99 µm in Y. For example, a corner has area 956 × 891 − 34 × 315 − 99 × 314 = 810,000 µm². The [reader](inspect.rs) independently measures every exported polygon. All nine retain 0.810000 mm² each, totalling 7.290000 mm² on the 3.9 mm square land. The shortest straight segment rises from 60 to 63 µm. This segment length does not establish stencil cutting capability. The changed perimeter and additional recesses need paste transfer, rounding and voiding review.

## U427 · Test both registration assumptions

| Model | Prior land / drill | Trial land / drill | Trial minimum after local error |
|---|---:|---:|---:|
| Three 50 µm mark limits | 30 / 30 µm | 39 / 39 µm | 14 µm |
| 50 µm board-centre limit | 20.497 / 20.906 µm | 29.504 / 29.262 µm | 4.262 µm |

The first two numeric columns give clearance before local error. Each model permits up to ±0.050° rotation subject to its displacement limits. The same 25 µm local allowance applies once per comparison. [Results](results.tsv) follow column order from left to right, then top to bottom. The centre model uses [U274's swept chord bound](../scallop/README.md). Each land coordinate is monotonic over the short arc. Numerical distances round down with an extra 1 nm guard.

For the three-mark case, [U416](../maskpriority/README.md) bounds X travel by 50 µm. Y travel is conservatively bounded by the entire radial allowance at each point using the FID1–FID3 span. For each polygon edge, project this uncertainty box and the edge onto separating axes. The largest positive separation is a lower bound. Include the exact X interval distance. At each limiting vertical sidewall, 700 − 461 − 150 − 50 = 39 µm. Pure signed X translation attains this bound for all six between-column drills, one side per direction. The 39 µm land bound is also attained at the outer X edges.

The reader counts 1,335 Ø300 µm drills and checks all 14 within 4 mm of the land centre. The remaining centres are more than 1 mm outside the nominal 3.9 mm square. These are assumed motion limits. Actual stencil, drill and paste registration still require evidence. The trial changes neither the mask nor the original quote.

## U428 · Reproduce and challenge the exported geometry

Run `sh docs/rfq03/stencilreserve/check.sh "$U337_DIRECTORY" "$U357_DIRECTORY"` with the parent replay's pinned KiCad tools. The [runner](check.sh) edits nine F.Paste polygons in disposable copies of the board and matching library. Stable KiCad 10.0.4 exports the artwork. All six copper layers, both masks, rear paste and both drill files match U357 after date normalization. All unrelated front-paste instructions agree after tool renumbering.

Five scratch mutations must fail, covering a shifted aperture, distorted profile, unrelated paste shift, nonzero macro rotation and moved drill. [DRC](drc.sh) runs three times each on saved and refilled 10.99.0 with all checks enabled, and saved 10.0.4 with the four inherited ignores. All nine runs report zero violations, zero unconnected items and zero schematic parity issues. No release package is generated.
