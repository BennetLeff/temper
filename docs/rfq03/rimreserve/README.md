# In2 rim return margin · U264–U266

**The first In2 miss moves from +2 to +42 µm while the local ground clearance increases from 0.175 to 0.195 mm.** B.Cu now shows the first RIM_SENSE miss at +16 µm. The screen measures projected copper geometry. It cannot certify actual manufacturing tolerance or noise immunity.

The hardware baseline is native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This disposable branch starts at [U251](../rimfront/README.md), independently of the [U262 stencil trial](../finegrid/README.md). Keep the original RFQ unchanged, J4 disconnected and manufacturing on hold.

## U264 · Straighten the In2 exit

The [editor](edit.py) changes four unlocked 0.150 mm RIM_SENSE segments between the via at (184.200, 39.600) and the joint at (183.600, 39.900) mm. A 45° exit leads to (183.900, 39.900) before turning west. Three collinear 0.100 by 0.100 mm diagonal steps retain the existing item UUIDs. The [geometry delta](geometry.diff) keeps total route length at 32.537701 mm and the In2 portion at 5.097056 mm. All four RIM_FRONT windows on In1 now use 0.195 mm. No other zone setting, track, via or pad changes.

## U265 · Test the first missed projection and the clearance limit

The [524 samples](samples.tsv) repeat the [U262 sweep](../finegrid/range.sh) on exported artwork at 1 µm steps through +130 µm. Both reference planes must agree with the saved pours. The test uses the largest connected polygon and the same 0.200 mm allowance at the net’s own through terminals. The first hit is a sampled upper bound. At +42 µm the In2 miss measures only 0.000000652 mm² near (183.733, 39.783) mm.

| In2 expansion | U251 regions | U266 regions | U251 missed mm² | U266 missed mm² |
|---|---:|---:|---:|---:|
| 0 µm | 0 | 0 | 0 | 0 |
| 2 µm | 1 | 0 | 0.000000022 | 0 |
| 125 µm | 3 | 4 | 0.021194874 | 0.010473075 |
| 130 µm | 3 | 3 | 0.025426809 | 0.014300922 |

In2 missed area decreases at every sampled expansion from +2 to +130 µm. The revised projection has four separate regions from +125 through +128 µm and three again at +129 µm. All samples on the other three layers match [U262](../finegrid/clearance.tsv). F.Cu first misses at +86 µm, B.Cu at +16 µm and In3 has no rim segments or pads. At +130 µm there are still 12 misses across all layers.

Restoring only RIM_FRONT_3 to the surrounding 0.200 mm setting in an [in-memory refill](control.sh) reopens [one nominal In2 gap](sensitivity.tsv), 0.000302488 mm². On the earlier route even 0.195 mm [left a nominal gap](../rimfront/sensitivity.tsv). Review the remaining local reduction of 0.005 mm and the fan and rail exposure before adoption.

## U266 · Verify identity, exports and drills

The [runner](run.sh) repeats expanded saved and refill DRC on KiCad 10.99.0 and saved DRC on 10.0.4 with four inherited ignores. Each reports zero violations, opens and schematic parity issues. DFM and 22 layout checks pass. The [artwork reader](read.sh) now expects 91 In1 regions, up from 90. It retains 31 In4 regions and 5,694 strokes. [In1 and In2 plots](plots.sha256) change. The other four copper plots and drills match after timestamp removal. The [comparison](verify.sh) also requires identical clock, RTD and via evidence and retains the [rail and fan measurements](../rimnext/clearance.tsv).

Run from a completed U251 disposable replay with its KiCad environment. The [board pins](boards.sha256) require trial SHA-256 `c6dbc4bccae1a4b4cbf5e6f32cc495536d07a2ba8969286f10f47cc05b5dd572`.

```sh
root=/Users/bennet/Desktop/temper
study="$root/worktrees/rfq03-integration/docs/rfq03/rimreserve"
sh "$study/run.sh" "$root"
```

For a retained trial, `(cd rimreserve && sh "$study/check.sh")` repeats the pinned geometry, projection and control checks without regenerating the DRC reports.
