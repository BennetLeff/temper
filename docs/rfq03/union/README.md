# U248 · Combine the rim route and rectangular U4 openings

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This check concerns a temporary R8-VIA controller copy. Keep J4 disconnected and RFQ 03 unchanged. Manufacturing remains on hold.

The [replay](check.sh) starts from the [U240 route](../rimnext/README.md) and applies the [U243 builder](../windows/build.sh) to the disposable board and its project-local U4 footprint. The [parent pins](parent.sha256) match the U225 stencil trial inputs except for the routed PCB. The edits affect only U4's nine front paste apertures.

- The normalized F.Cu, In1, In2, In3, In4 and B.Cu plots must each match U240. This retains the new rim routing and four ground windows.
- The front and rear mask, front and rear paste, plated and nonplated drill plots must each match the [U243 fingerprints](../windows/plots.tsv). Every decoded opening and hole must match [the U243 record](../windows/oblong.sha256).
- The combined copy must pass expanded 10.99.0 saved and refill checks, the stable 10.0.4 saved check with four inherited ignores, DFM and 22 layout checks. The reader removes creation dates for file comparisons.

Three nominal rim gaps remain on the front and two on In2. So do the web and registration tradeoffs for the hidden U4 joint. No check models electrical noise, actual paste deposits or supplier process variation. The comparison covers the listed layers and holes only.

Run `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper` in the integration checkout. To recheck just this combination from retained controller scratch, run the absolute path to [check.sh](check.sh) with the original root as its argument from the directory containing `rimnext/`.

The combined scratch PCB had SHA-256 `d1183fa0d7a44f1b703b06540789908db4160570905dad61171e24ceb8586c37`. All twelve comparisons, the three DRC runs, DFM and the 22 layout checks passed. The [batch audit](../receipts/markers.tsv) checks this identity as well as the comparison result.
