# Rim return geometry · U238–U240

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The trial starts from the disposable U225 revision of the [U217 joined board](../joined/README.md). **Keep J4 disconnected and RFQ 03 unchanged. Manufacturing remains on hold.**

## U238 · Move five signal segments

Start from the [U225 rim route](../rim/README.md). The [trial](edit.py) replaces the short dogleg near the two RIM_SENSE vias with a direct diagonal between their centers at (180.700, 28.200) and (181.300, 28.800) mm. The branch toward J12 now bends at (181.460, 28.200) mm. The lower branch reaches (181.300, 29.600) mm before turning toward the existing joint at (181.000, 29.900) mm. All five affected B.Cu segments keep their 0.150 mm width. Fixed pads, vias and locked items remain in place.

## U239 · Check ground windows independently

Four local In4 ground windows cover the [previous nominal gaps](../rim/locations.tsv). Each uses the 0.195 mm local clearance previously exercised on the clock trials in place of the surrounding 0.250 mm ground pour setting. The full In4 count rises from 25 to 29 filled ground zones. The [projection](projection.py) compares plotted and saved ground polygons and selects the largest connected polygon. The 0.200 mm allowance around own terminals is unchanged. Review the reduced local clearance and proximity to RTD_AVDD before adoption.

[Crossed projections](cross.tsv) test the previous and revised B.Cu routes against each plane independently. The two off-diagonal cases are analytical controls. Only the paired old and paired new rows represent exported boards.

| B.Cu route | In4 reference | Nominal gaps | Nominal missed mm² | Missed mm² at +0.130 mm |
|---|---|---:|---:|---:|
| U225 | U225 | 5 | 0.047171068 | 0.314790750 |
| Revised | U225 | 5 | 0.037268739 | 0.250822189 |
| U225 | Revised | 2 | 0.003582177 | 0.170355447 |
| Revised | Revised | 0 | 0 | 0.120045871 |

**Five nominal gaps remain on the rim net** across front and In2. At +0.130 mm the [rim projection](rim-planes.tsv) retains 15 across the three routed layers, including six on B.Cu. The three clock and 22 RTD projections retain their prior coverage through +0.130 mm.

## U240 · Check exact changes and costs

The [zone names](layout-check.json.diff) and pilot UUIDs are kept with their individual window bounds in the [editor](edit.py). KiCad places new regions in UUID order. Independent random IDs changed the plot order on a second build. Preserving these four IDs allows checking all [changed plots](plots.sha256) after removing only timestamps. Four unaffected copper plots and the drill export match U225. The branch checker now expects 29 In4 zones and the [artwork reader](read.sh) expects 31 filled regions rather than 27. Neither change alters a clearance or gap test.

The [route](geometry.diff) retains a 0.295820 mm minimum to RTD_RAIL_OK and a 0.401923 mm minimum to FAN_TACH. Total [length](clearance.tsv) rises from 32.351602 to 32.537701 mm. Length within 1 mm of FAN_TACH grows from 3.141561 to 3.811939 mm. [Rear ground copper](back.tsv) loses 0.463003 mm². Check the four local clearance changes and test rail and fan interference before any adoption.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` from the integration checkout. The [runner](run.sh) depends on a completed U225 replay. It checks expanded saved and refill DRC with KiCad 10.99.0, saved DRC with 10.0.4 and four inherited ignores, DFM and 22 layout checks. To recheck a retained trial, invoke [check.sh](check.sh) from the scratch `rimnext` directory using its absolute path. Manufacturing remains on hold.

The retained board and the final rebuild have SHA-256 `bb50aea956eafd2b36b207a3af2616e2dfa6c2be23138071719d030e52308da5`. A substitution test using the U225 parent in place of the revised board failed on the [geometry pin](geometry.sha256).
