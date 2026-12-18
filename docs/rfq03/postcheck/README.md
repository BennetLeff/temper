# Independent J3 checks · U606–U608

**Keep the boards disconnected and manufacturing on hold.** These checks review the [measured post sections and movement trials](../j3posts/README.md) and the [KiCad diode move](../tailmove/README.md). They cannot qualify a physical insertion, cable assembly, electrical interface or build for release.

## U606–U608 · Independent clearance calculation

Run `node docs/rfq03/postcheck/verify.cjs` from the integration checkout. The [reader](verify.cjs) uses the [U496 pivots](../j3gap/pivots.tsv), [older counterexample](../j3gap/poses.tsv), two board manifests and the six-line patch. It checks the two centers and four endpoints in micrometers. Optionally pass both review PCB paths in compiled, shifted order for an additional SHA-256 check. The check never writes to a board.

The calculation uses axis-aligned envelopes of 1.600002 × 0.800002 mm rear components. Each half-extent grows by the other half-extent times the rotation limit in radians. For a post the square half-extent becomes 0.320 × (cos θ + sin θ) at θ = 0.500°. The two outer posts may also occupy the whole range between straight and 0.300 mm toward the edge. The remaining post allowance covers all further lateral movement, mounting, registration, shape error and lean. Subtract the independent 0.100 mm component motion and a 0.000001 mm numerical allowance. Each comparison uses the distance between projected rectangles. No clearance credit comes from height.

The [results](results.tsv) report 8 board-edge, 28 component-pair and 32 tail comparisons for each move. With 0.100 mm post error, **69 µm** is the first passing equal move on the 0–80 µm integer grid. It leaves only 0.361 µm above the screen at the tail. The actual 80 µm trial has 10.765 µm above the tail screen and 7.017 µm above the edge screen. At 0.111 mm post error the 80 µm trial fails. The enlarged envelopes explain the small difference from the local projection results. Only the 80 µm change received the reported routing and KiCad checks.

Independent V8 and Node replays checked the five exact inputs and rejected six geometry cases and five truncated records. V8 also rejected an altered result. Node checked the hashes of both actual review PCBs. A passing projection cannot replace measurements of the installed connector, the solder joints or actual cable travel.

## Checking the two project folders

Run `node docs/rfq03/postcheck/projects.cjs` to reconcile the [47 common hashes](common.sha256) against the project, library, schematic, design-rule and PCB manifests. For an intact pair of retained directories, append the compiled and shifted directories as the two arguments, in that order. Each should contain exactly 48 files. The [comparison](projects.cjs) refuses other entries, including links and extra plots. Run it on pristine copies before opening KiCad, which may add local working files.

The U598 move uses the U561 project with its expanded rules. The [PCB patch](../tailmove/route.patch) alone changes only two footprint centers and four endpoints. The output digest applies **after** the existing [KiCad 10.0.4 refill](../j4split/refill.py) on a scratch copy and restoration of the expanded project. The [original project and companions](../j16parts/sidecars.sha256) and [local symbol library](../sourceboard/library.sha256) remain pinned. Never apply the patch to the quoted PCB. The companion hash lists and seven negative cases were rechecked independently in V8. Node also verified both retained project directories. The [separate project check](../reviewpair/README.md) tested altered copies, including an unexpected link.
