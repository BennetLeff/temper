# Shaped U4 stencil openings · U273–U275

**Nine shaped apertures preserve 0.810000 mm² each and raise the modeled minimum reserve to 20.497 µm.** The [shifted rectangle study](../windowshift/README.md) bounds what simple rectangles can do. The new profile moves area into corners beside the drill rows. Review its narrow features, concave edges, cutting accuracy, paste release and actual process data with the assembler. Keep all 1,328 vias filled and capped, J4 disconnected and the original RFQ on hold.

## U273 · Recover area at the corners

The [board and library edit](outline.awk) retains the centered 1.400 mm grid on the U4.41 land. Each aperture starts as a 940 × 810 µm rectangle. The outer boundary stays flat where it faces the edge of the land. On each side facing another row of apertures, the ends extend 90 µm toward the next row. The center remains recessed beside the via. Each shape is a single KiCad custom F.Paste pad. The internal anchor lies entirely inside the polygon.

| Profile | Flat extension at each corner | Sloping section, horizontal run | Area at outer rows | Area at middle row |
|---|---:|---:|---:|---:|
| Common extension | 70 µm | 265 µm | 0.797850 mm² | 0.834300 mm² |
| Equal area, outer row | 165 µm | 210 µm | 0.810000 mm² | — |
| Equal area, middle row | 60 µm | 150 µm | — | 0.810000 mm² |

Each extended side adds twice the 90 µm height times the flat length plus half the sloping run. The outer rows have one extended side and the middle row has two. Both profiles sum to **7.290000 mm²** with a 0.410 mm minimum web. The [pilot](original.sha256) used U251 with the common extension. The replay retains the [common extension](uniform.sha256) and [equal-area version](equal.sha256) on the revised U266 rim board.

## U274 · Measure the exported polygons

The [Rust reader](verify.rs) reads the actual KiCad FreePoly tools, requires positive filled outlines, zero macro rotation and exact cyclic vertex order up to reversal. It converts Gerber Y into board coordinates. The nine centers, row assignments, land and every unaffected front-paste instruction must match the earlier control after tool renumbering and removal of creation timestamps. Area comes from the signed polygon sum. Bounding rectangles establish minimum web.

The land check rotates every vertex by ±0.050° about (123, 58) mm. Both coordinate derivatives keep the same sign along each short arc. The extreme coordinates therefore occur at endpoints. Subtract 0.050 mm radial translation. For drills the reader rotates the hole center into the stencil frame. For each of 64 angle intervals, it projects the chord and each aperture edge onto a separating axis and subtracts a circular arc error bound. It subtracts the 0.150 mm hole radius and the translation allowance. An actual endpoint distance bounds the minimum from above. The raw bounds agree within 1 nm. Reported lower bounds round down and subtract another 1 nm. The reader counts all 1,328 vias and excludes centers at least 4 mm from the center of the 3.9 mm square land.

| Trial | Land lower bound | Drill lower bound | Minimum web |
|---|---:|---:|---:|
| [U262 rectangles](../windowmargin/README.md) | 7.983 µm | 7.970 µm | 429.5 µm |
| [Common extension](uniform.tsv) | 20.497 µm | 20.906 µm | 410 µm |
| [Equal area](equal.tsv) | 20.497 µm | 20.906 µm | 410 µm |

Tables use Gerber flash order by column from left to right, then bottom, top and middle within each column. The lower-right opening limits the land margin. None of these figures accounts for local stencil distortion, corner rounding or paste spreading.

## U275 · Replay and challenge the outputs

[check.sh](check.sh) runs in the controller scratch directory after U266. For each profile it checks the parent identity, edits the board and its matching library, runs saved and refilled 10.99.0 and stable 10.0.4 DRC, DFM and 22 layout checks. Stable retains the four inherited ignores. The [export comparison](export.sh) checks all six copper layers, both masks, rear paste and both drill outputs against the U266 parent. Only front paste changes. The 193 contact flags remain, with 181 at unchanged paste and 12 between the new openings. Each of four [altered Gerbers](inspect.sh) must fail for each profile, covering a shifted center, shortened extension, unrelated paste shift and nonzero macro rotation.

The [local collector](../LOCAL.md) builds these copies from the original pinned inputs. No supplier package was generated.
