# Local drill and mask error · U385–U387

**On U337, a 50 µm rigid residual at each front mark allows 172 drill overlaps. Adding 25 µm of independent radial error raises the maximum to 357.** All 196 previously clear vias that become individually reachable only with this extra allowance are locked. Moving unlocked vias alone cannot address that change.

This is a sensitivity study on the [U337 controller](../dualroute/outputs.sha256) with 1,328 nominal Ø0.300 mm vias and 1,129 plotted mask openings. An overlap flags a geometric intersection, including tangency. It establishes neither a solder defect nor supplier capability. Retain fill and copper cap on every via, keep J4 disconnected and manufacturing on hold. No results transfer to a later drill pattern or to the native-21 stage15b power board.

## U385 · Combine rigid motion and local variation

The [front model](../maskdatum/README.md) permits one common rotation of up to ±0.050° and translation satisfying all three 50 µm radial limits relative to the nominal drill pattern. Local error adds an independent disk of possible centre offsets for each drill. Uniform outward mask growth and drill radius increase have the same effect on the worst-case contact count. Add the three **radial** budgets once. For example, 10 µm of wander, 10 µm of outward growth and 10 µm increase in drill **diameter** consume 25 µm.

For a fixed pose, a drill can reach an opening if their gap is no greater than that sum. The [solver](error.rs) offsets each rounded opening by the sum while preserving its rectangular core. Each via can choose its own direction towards any one reachable opening. That makes the count attainable for the independent-error model. A via counts once per face, relative to the original 166 front and zero rear contacts. Real variation can be correlated.

| Local radius (µm) | Peak front total | Peak additions |
|---:|---:|---:|
| 0 | 172 | 6 |
| 4.999 | 172 | 8 |
| 5.000 | 172–173 | 8–9 |
| 5.010 | 173 | 9 |
| 10 | 183 | 19 |
| 16 | 210 | 45 |
| 16.30 | 228–230 | 63–65 |
| 16.40 | 259 | 94 |
| 17 | 296 | 131 |
| 20 | 298 | 133 |
| 24 | 309 | 144 |
| 25 | 357 | 192 |

The [bounds and poses](envelope.tsv) optimize total and added counts separately. The lower count has a witness. The upper count includes every remaining continuous search cell using the [U369 solver](../maskdatum/fit.rs) with its 0.01 nm guard and terminal widths of 1 nm and 1 microdegree. Ranges remain unresolved. The prefilter bounds rigid travel separately before adding the local allowance. Columns u and v are in unrotated artwork axes. The need_local column counts witness contacts impossible at that same rigid pose without local variation.

## U386 · Locate the affected vias and test a tighter residual

The [individual thresholds](exposure.tsv) cover all initially clear vias that could touch at 25 µm front or 50 µm rear local radius. Each row gives a proved miss and a feasible hit within 50 nm, with a dash when zero already works. The pose witnesses the hit. The final column lists the local budgets at which that via appears in the corresponding total-count witness. Different rows may require different rigid motions.

On the front, 11 vias are individually reachable even at zero local error, including all nine unlocked additions. The other 196 comprise 121 locked selv_gnd and 75 locked v3v3 vias. The earliest is the ground via at (216.056, 29.018) mm near C40.2, clear through 2.538 µm and reachable by 2.587 µm. At the 357-hit pose, 165 original overlaps remain and 192 are added, including 189 locked. Only U46.2, R41.1 and U4.26 have unlocked additions there. Every reachable addition has the same native net as its opening.

A tighter common motion bound can preserve both U369 counts. Each [transition](tradeoff.tsv) below lists a mark radius that still holds the indicated limit and a larger radius with a counterexample. To retain both counts use the smaller of the two demonstrated lower endpoints.

| Local error (µm) | 172 total holds / 173 possible (µm per mark) | Six additions hold / seven possible (µm per mark) |
|---:|---:|---:|
| 5 | 49.9 / 50.1 | 48.0 / 48.1 |
| 10 | 45.7 / 45.8 | 44.1 / 44.2 |
| 17 | 35.9 / 36.0 | 32.5 / 32.6 |
| 25 | 16.4 / 16.5 | 16.4 / 16.5 |

## U387 · Check the rear independently

All fiducials are on the front. The rear therefore uses the [independent centre case](../maskangle/README.md) with 50 µm radial travel at (123, 58) mm and ±0.050° rotation. The rear remains clear through 34.65 µm local error. At 34.66 µm the bound is zero to one. At 34.67 µm the locked selv_gnd via at (212, 21) mm reaches C44.2. One remains the maximum at 36.27 µm. At 36.28 µm both that via and (209, 21) mm at C43.2 can touch together. Two remains the maximum through 50 µm. Do not sum front and rear peaks because drill movement is shared.

Request separate evidence for rigid mask registration relative to the drill pattern on each face, remaining local centre error, aperture and diameter variation, and measurement uncertainty. The front marks are evaluation points. No production targeting method, scale or distortion limit is assumed. These numerical transitions preserve model counts only.

Run `sh docs/rfq03/maskerror/check.sh "$U337_DIRECTORY"` from the integration checkout. The [replay](check.sh) verifies the hashes, regenerates all three tables, checks opposite-direction wander, corner tangency and inherited rigid controls, then rejects an altered native net in a disposable copy.
