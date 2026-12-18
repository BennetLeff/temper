# Mask rotation and translation · U349–U351

**On U337, allowing ±0.050° of rigid rotation as well as 50 µm of translation raises the maximum front overlap count from 172 to 234.** The rear stays clear. The angle and travel come from the [earlier registration study](../joinart/README.md). These are sensitivity cases. Supplier capability, local distortion, fill, cap and solder behavior remain unverified. Keep all 1,328 vias filled and capped, the quote unchanged, J4 disconnected and manufacturing on hold.

## U349 · Combine the two motions

The [replay](check.sh) uses the [U337 artwork](../dualroute/outputs.sha256), its nominal 0.300 mm via drills, 1,129 mask openings on both faces and the native net labels. It checks the 166 nominal identities against the earlier contact inventory. The [zero-angle results](envelope.tsv) reproduce the [translation-only maxima](../dualroute/continuous.tsv) at 25 and 50 µm. Each via counts once per face even when it can reach multiple openings.

| Rotation about (123, 58) mm | Radial travel | Maximum front hits | Maximum added hits |
|---|---:|---:|---:|
| None | 50 µm | 172 | 6 |
| ±0.010° | 50 µm | 172 | 6 |
| ±0.025° | 50 µm | 213 | 52 |
| ±0.050° | 0 µm | 169 | 6 |
| ±0.050° | 25 µm | 202 | 41 |
| ±0.050° | 50 µm | 234 | 73 |
| Fixed +0.050° | 50 µm | 224 | 58 |
| Fixed −0.050° | 50 µm | 234 | 73 |

The two objectives are independent. A motion can lose some nominal hits while adding new ones. A positive angle rotates the entire artwork counterclockwise as viewed from the front. In board coordinates Y increases downward. The [solver](solve.rs) uses the [U186 inverse transform](../angleart/twist.rs) on drill positions. The translation vector (u, v) in the table is expressed in the unrotated artwork axes. Rotate it with the artwork to obtain the offset in board axes. The circular travel limit is invariant to this choice.

## U350 · Locate the added contacts

At −0.050° and (u, v) = (45.102, 17.967) µm the front gains 73 contacts and loses five. Of the 73 additions, 71 lie right of X = 123 mm. The 70 locked additions comprise 45 selv_gnd and 25 v3v3 drills. The three unlocked additions touch C85.1, R41.1 and U4.26. Moving only these three cannot clear the locked population at this pose.

The [exposure list](exposure.tsv) records 144 individually reachable additional pairs. Of these, 142 involve holes that were clear at nominal alignment. The U8.3 and U30.6 openings reach drills already touching U8.2 and U30.7 respectively. Across the 166 original and 144 further pairs, every reachable opening shares its drill's net. This does not establish solder quality. The last two columns mark pairs present at the two full-envelope witness poses. Native labels use one-to-one drill matching within 500 nm per axis. The actual plotted coordinates drive every gap calculation.

## U351 · Bracket the first increase

With 50 µm of radial travel, 172 remains the upper limit through ±0.01265°. A 173rd hit is possible at −0.01270°. With ±0.050° fixed as the allowed range, 5.20 µm of travel keeps the peak at 172 and 5.25 µm allows 173. The [thresholds](thresholds.tsv) also bracket 200 and 220 contacts. These intervals describe joint motion. The separate maxima cannot be combined as independent tolerances.

The search bisects translation and angle together. At the angular midpoint it computes each inverse-rotated via center. The largest possible component speed is bounded by the other component's initial magnitude plus the maximum arc travel, in nm per radian. This bounds each coordinate over the angular interval. Broadening the translation rectangle by these amounts gives a lower bound on the distance to each opening's rectangular core. The corner radius and drill radius then give an upper count of possibly touching holes. Cells outside the translation disk are discarded. Feasible common poses supply lower counts. Any unresolved cell at 1 nm and 1 microdegree that could change the result fails the run. A separate angular search tests individual pairs using the full radial allowance and the arc length bound.

The floating-point comparisons include a 0.01 nm allowance on the outer bounds and on nonzero-angle witness margins. At zero angle, integer-nm witnesses include tangency. This numerical allowance is separate from any fabrication uncertainty. Five tests check the asymmetric KiCad rotation oracle, signed off-axis motion, a peak missed by both angular endpoints and zero, double counting and rounded-corner tangency.

Run `sh docs/rfq03/maskangle/check.sh "$U337_DIRECTORY"` from the integration checkout. All working files are temporary. The selected power reference is native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. No power-board geometry enters this controller-only comparison.
