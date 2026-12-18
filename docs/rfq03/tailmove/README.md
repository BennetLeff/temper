# Moving the J3 protection diodes · U598–U600

**The U561 trial permits a straightened J3 tail to approach D2 or D4 too closely.** The [separate clearance study](../j3posts/README.md) checks the two original poses and the shifted parts under the same assumptions. This study changes only a private copy of the [compiled controller](../sourceboard/README.md). Keep J4 disconnected, the quote unchanged and manufacturing on hold. The selected power reference remains native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U598 · Move the diodes and retain the ground coverage

The [six-line edit](route.patch) moves D2 and D4 from board Y 25.432 to 25.512 mm. X stays at 206.870 and 213.170 mm, respectively. The two signal tracks and two ground links follow their land centres. J3, all vias and every other footprint and track stay fixed. The [resulting board](trial.sha256) has a fresh fill and retains the compiled schematic, rules, project and libraries.

| Part | Signal before (mm) | Signal after (mm) | Ground before (mm) | Ground after (mm) |
|---|---:|---:|---:|---:|
| D2 | 1.862844 | 1.942773 | 0.695932 | 0.748973 |
| D4 | 2.225351 | 2.292677 | 1.851741 | 1.905063 |

The [eight signal branches](branches.tsv) keep their In4 coverage at nominal width and with 0.125 and 0.175 mm expansions. C42 remains longest at 2.993422 mm, only 0.006578 mm inside the 3 mm screen. Both copies match the earlier 56 layer measurements for 22 analog nets and three clocks. The [eight feedback measurements](../biasroute/feedback.tsv) and [nine nominal readback gaps](../biasroute/after.tsv) are unchanged. Projected ground coverage leaves sensor noise and transient response unverified.

## U599 · Check the emitted geometry

The [comparison](compare.py) checks the full PCB apart from refreshed polygon caches. It rejects a reverted placement, a reverted signal endpoint and a reverted ground endpoint. Exported position CSV changes only the two rows. IPC-D-356 changes four pad coordinates at its 0.00254 mm resolution. The four inner copper plots, front copper, front mask, front paste and both drill files match after removing timestamps. Rear mask and paste move exactly four flashes apiece. The rear copper has the corresponding four flashes and four track endpoints.

The ground refill changes four runs of vertices within X 205–215 and Y 23–26.5 mm. The other 13 changed runs retain common endpoints. The checker matches each old and new polyline by monotone distance along their common chord. The separation is convex on every interval between vertex projections. Checking both sets of breakpoints bounds the displacement along the paired paths. The largest measured distance is 0.724731 nm in the plot coordinates, within the 2 nm check. This is a comparison of serialized geometry only.

The [opening check](openings.py) compares all 16 rear SMD mask and paste openings with the 1,334 nominal Ø0.300 mm plated via drills. It reconstructs each round rectangle from the aperture macro and checks its position and dimensions against KiCad. None of the [nearest gaps](openings.tsv) shrink. The minimum rises from 0.157407 mm at D2.2 to 0.162142 mm at C43.2 and C44.2. D2.2 now has 0.203846 mm. These gaps exclude registration, drilling and assembly tolerances. Retain the fill and cap requirement and review the actual assembly process.

## U600 · Replay and hold

Use the [U561 review directory](../sourceboard/README.md), KiCad 10.0.4 with its Python, and the same pinned 10.99.0 `KICAD_DEV_CLI` as the [controller verification](../LOCAL.md). From the integration checkout run

```sh
sh docs/rfq03/tailmove/check.sh "$TEMPER_ROOT" "$COMPILED_REVIEW" "$SHIFTED_REVIEW"
```

The optional third argument names a new absolute directory for the review copy. The [runner](check.sh) checks both hardware identities, the RFQ inputs and the compiled directory before and after. It runs DFM, all 22 layout checks and [nine DRC and schematic parity runs](../j4split/drc.sh). Expanded saved and fresh-fill runs ignore no checks. Stable saved runs keep four inherited ignores. Each configuration runs three times. Only the reviewed project files are retained when requested. The board checks do not establish connector insertion, solder clearance or actual installed post geometry.
