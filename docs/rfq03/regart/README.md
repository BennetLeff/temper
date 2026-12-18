# U197–U199 · Rear paste registration and panel effects

These checks apply to the [U193 controller trial](../register/README.md) derived from RFQ 03 R8-VIA. The original root’s `hardware/CURRENT.tsv` pins native-21 stage15b at PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected, the quote unchanged and manufacturing on hold.

## U197 · Separate paste from mask

[Replotting](plots.tsv) changes only the two rear layers among the six [U185 exports](../angleart/plots.tsv). KiCad IPC-D-356 still identifies all 1,328 via centers within 1,720 nm per axis. The front retains all 193 via contacts and 181 paste contacts. Retain fill and cap on all vias. The [radial comparison](radial.tsv) shows zero rear paste contacts through 0.150 mm relative translation alone. At the same radius two rear mask openings can touch vias, J12.2 and J7.2. Both are through-hole pads without paste. A drill disk intersecting an opening is a geometric inspection flag. It cannot establish a solder defect.

| Rear opening group | Earlier closest gap, mm | U193 closest gap, mm | U193 continuous rotation with zero translation | Contact example |
|---|---:|---:|---:|---|
| All 16 paste | 0.093615 C45.2 | 0.155416 C44.2 | ±0.107° | +0.108° at C44.2 |
| All 76 mask | 0.093615 C45.2 | 0.096227 J12.2 | ±0.100° | −0.101° at J12.2 |
| Different-net paste pairs | 0.345000 D4.2 | 0.345000 D4.2 | ±0.381° | −0.382° at D3.1 |

The [rotation bounds](twist.tsv) reuse the [U186 method](../angleart/README.md) about (123, 58) mm. At ±0.050° they preserve 0.080915 mm on paste and 0.047574 mm on mask before relative translation. Subtracting 0.050 mm for a translation in any direction still leaves 0.030915 mm on paste. The mask bound then gives no guarantee. The first different-net front paste witness remains −0.246° at C39.2.

[Moving C42 to the right](rightward.tsv) by 0.054 mm leaves only 0.147725 mm to the fixed drill. At +0.058 mm the modeled opening clears 0.150 mm, but a [specific J3 placement](../regfit/right.tsv) has only 0.000138 mm of body margin. At +0.059 mm it fails. The retained move to the left increases the C42.2 gap to 0.176951 mm at the cost of [extra trace length](../register/all.diff).

## U198 · Check the separation tradeoff

[One of 736 combinations](counts.diff) changes. With both J10 and J15 delayed, five uniform 6 mm webs previously fit on the upper edge. No upper sequence now fits at that width. A [control](isolate.rs) restores only the earlier C42 body position while keeping the new mask and drills. That restores the five-web option.

The [J10-only layout](../webs/README.md) retains all eight cut sites and its ±0.075 mm center allowance in addition to the assumed 0.20 mm loss. At the upper cut 176.08 mm from the left, the [closest body](sites.diff) changes from J12 at 3.786081 mm to C42 at 3.063829 mm. The via still limits the site to 0.350000 mm before the extra loss. The other 31 site records across the four boards match. Retain the nine-joint option for fixture review only.

## U199 · Check registration at two points

The [two-point screen](residual.rs) asks which pair of identifiable opening centers gives the largest sufficient error allowance under rigid in-plane motion. Each layer is independent. This approach needs no assumed pivot. Coordinates are top-view board coordinates. The two measurement points are inspection locations, not new physical fiducials.

For a rotation and translation the displacement field in complex coordinates has form `d(z) = az + b`. If the displacement magnitude at both p and q is at most E, interpolation and the triangle inequality give

`|d(v)| ≤ E (|v − p| + |v − q|) / |p − q|`.

The inverse rigid motion moves a given via center by the same distance. For each via, divide its smallest signed opening gap less an independent reserve and 1 nm numerical allowance by that factor. Round down, take the minimum over all drills, then maximize over all 120 paste pairs or 153 mask pairs with known identities. All 76 mask openings constrain the result. This is a sufficient bound. It includes extrapolation beyond the measured span.

| Layer | Measure both centers | Span, mm | Maximum residual at each center with 0.025 mm reserve | Limiting opening |
|---|---|---:|---:|---|
| Rear paste | C42.2 and C45.2 | 15.010001 | 0.126997 mm | D2.2 |
| Rear mask | C42.2 and J7.2 | 113.112086 | 0.071140 mm | J12.2 |

[Other reserves](limits.tsv) include zero and 0.050 mm. These are relative pattern-to-drill limits only. Local distortion, drill and opening size errors and measurement uncertainty must fit any chosen reserve. No registration capability or allowance for component placement, paste transfer or exposed copper follows from this model.

Replay from the integration checkout with `sh docs/rfq03/extended.sh /Users/bennet/Desktop/temper`. The [runner](check.sh) compares exported plots, radial sweeps, interval bounds, the alternate C42 gaps and the two panel differences.
