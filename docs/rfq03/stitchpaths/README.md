# Clock crossings and ground corridors · U370–U372

**All 40 approaches have a continuous 0.150 mm wide route in the plotted ground model. Only 17 of the 40 reach the nearest shared stitch in a straight line at this width on U357.** Shorter centre distances help, but the approaching trace direction matters. Keep these controller trials separate from the unchanged RFQ. J4 stays disconnected and manufacturing remains on hold.

## U370 · Check the direct radial paths

The [U336](before-paths.tsv) and [U357](after-paths.tsv) records use the twenty clock transitions that change reference groups in the [seven-via study](../clockstitch/README.md). Each has one approach on In1 from F or In2 and one on In4 from B or In3. The [reader](read.py) reuses the checked KiCad polygon comparisons with the saved fills. The largest plotted ground regions and their holes agree exactly between the two boards. The [path calculation](paths.rs) also excludes all plated and unplated drill disks from the corresponding absolute metric drill export. The seven added ground barrels change the available stitch choices and the drill obstacles.

A favorable radial test starts 0.600 mm from the clock via centre toward its nearest shared ground via. It ends 0.250 mm from the stitch centre on the near side, inside its 0.300 mm copper radius. This avoids claiming an unbroken path through an antipad or a drill. On U336 four crossings force detours on both planes. Their coordinates in mm are RTD (61.5, 79.6) and (205.8, 59.2), plus UI (215.3, 49.5) and (216.5, 50.7). All eight of those lanes clear on U357.

## U371 · Follow the actual approaching traces

For the second test, follow each connected plotted track to its first exit from a circle of radius 0.650 mm about the clock via. Three short tracks terminate at pad centres first. The calculation extends the centreline within the corresponding rounded pad at R113.2, U4.19 or U4.33 and checks containment. The target point is on the near side of the chosen stitch relative to this new approach, at the same 0.250 mm radius. These anchors are screening choices. Neither the initial region around the signal via nor the final barrel connection is included in the length.

| Measure at 0.150 mm width | U336 | U357 |
|---|---:|---:|
| Direct radial lanes | 32/40 | 40/40 |
| Direct trace or pad approaches | 14/40 | 17/40 |
| Trace or pad approaches with a verified path | 40/40 | 40/40 |
| Longest verified approach, mm | 7.677899 | 4.318721 |

The longest trace approach remains on In4 at RTD (205.8, 59.2) mm. All 16 approaches with a new nearest stitch have shorter witnesses and 24 retain their original lengths. The U357 approach at RTD (176.3, 38) mm on In4 illustrates why the two tests differ. Its radial path is clear, but the 1.235688 mm trace chord crosses an obstacle. The verified path is 2.736977 mm long.

The straight width column gives the floored usable full width in µm along the chord after subtracting 1 nm of radial margin. At blocked chords, the search uses a 25 µm grid extending 2 mm beyond the endpoint box. It rejects nodes within the trial radius plus half a grid diagonal and a 1 nm guard of any obstacle. Each shortcut must clear the entire swept disk. The final 0.150 mm witnesses are rounded to integer nm, then rechecked against every boundary segment and drill using the [before](before-vertices.tsv) and [after](after-vertices.tsv) coordinates. Path lengths use the unrounded geometry. The 0.100 mm comparison also permits the wider path if shorter. These are feasible lengths for the chosen endpoints. A search failure would leave the result unresolved.

## U372 · Check alternate barrels

For each crossing on U357 the [comparison](alternatives.tsv) considers all 420 shared ground vias. Two straight chord lengths give a lower bound for reaching the candidate from the two approach anchors. Seven alternatives survive the bound against the summed path to the nearest barrel. Six give shorter summed witnesses, including one with a tied centre distance. At RTD (193.1, 32.4) mm, the barrel at (194, 36) mm reduces that sum from 6.660231 to 5.672471 mm. The sum omits any travel around or through the selected barrel. The search does not establish global shortest paths, actual current distribution, impedance, emissions or noise performance.

The [replay](check.sh) takes the absolute U336 directory followed by U357. It checks the pinned boards, plot readers, ground rings, stroke inventories and date-normalized drill files. Four tests exercise a blocked chord with a detour, a sealed barrier, a drill within solid fill and oblique or tangent contacts.
