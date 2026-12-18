# R130 bottom copper on archived s57

**U57 · Offline comparison · 15 December 2026 UTC.** Prefer the 2.00 mm variant for a future s57 review if that power revision is chosen. Both alternatives stay outside the manufacturing files. The [current stage15b pairing](../interface/README.md) remains blocked. Neither patch applies to stage15b.

![R130 pad 1 and the trace from pad 2 in the original and both trial routes](comparison.svg)

## Why this gap matters

A fault at J11 sees F2 and R130 in series only while the limiter remains in circuit. A conductive bridge between blw_l and blw_lr would bypass R130. The closest approach is on B.Cu between the corner of R130.1 and the 1 mm trace from R130.2. The s57 rule file puts both nets in one potential group for the 3.2 mm inter-group check. The archived Gerbers have a 2.2 mm square pad and matching mask opening at pin 1. The adjacent track is nominally mask-covered. We found no evidence of a bridge or a rule violation at this location. Physical mask registration and fabricated dimensions are unknown.

| Variant | Shortest gap to blw_l | Routed length | Closest n_filt gap | Closest remaining foreign net |
|---|---:|---:|---:|---:|
| Archived s57 | 0.2354 mm | 29.1522 mm | 3.3042 mm | 8.7942 mm |
| [Same length](same.patch) | 1.5365 mm | 29.1522 mm | 3.3042 mm | 9.4212 mm |
| [Wider gap](wider.patch) | 2.0000 mm | 29.6209 mm | 3.3042 mm | 9.4212 mm |

The wider route leaves pin 2 vertically for 0.8 mm before the diagonal. Its horizontal run sets the new 2.00 mm minimum. It gains 1.765 mm for 0.469 mm of added length. Both trials preserve the 1 mm width, both endpoints, all footprints and the mask. Gaps are in-plane distances from **the blw_lr track** to other bottom copper. These are comparative results for one conductor. They cannot establish an insulation rating, a short probability, or [actual fuse coordination](../coordination/README.md).

## Evidence

| Variant | SHA-256 of the exact temporary PCB |
|---|---|
| Archived s57 | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| Same length | `dc2d45fc7bf4f80d762bebd15e3c6e44bbd2aa64738a392cb052b37e613e3e4a` |
| Wider gap | `a6b621588a6086f8a8891a7698751f949546f15fb732d9d4152e03cbd623d8bc` |

Run `sh docs/rfq03/routing/check.sh /Users/bennet/Desktop/temper` separately from the integration checkout. This uses the [U52 environment](../clearing/README.md#replay), the archived power Gerber ZIP, the [pinned library manifest](inputs.sha256) and KiCad 10.0.4. The [runner](check.sh) works only on temporary copies.

- The KiCad board API refilled 88 zones per copy. Each saved PCB matched its own input byte for byte. The [geometry comparison](geometry.py) removes just the blw_lr track records and checks the remaining copper primitives and outline for exact equality. GEOS uses centerline distance less the two stroke radii for tracks, and exported pad and zone boundaries.
- The original regenerated bottom copper and mask matched the archived plots after removing two timestamps. All three masks matched. The [Rust check](route.rs) compares every route stroke against the bottom Gerber, requires the rest of the plot to match, walks the chain from R130.2 to J11.1 and checks the closest gaps against the pad-corner geometry. It regenerates the drawing and [table](results.txt). Five mutations cover broken connectivity, width, gap, mask and plot changes.
- **U61 follow-up.** The [combined trial](../native/README.md) with the wider route, corrected legend and local U26 mapping passed three full KiCad 10.0.4 DRC and parity runs after independent native refill. These results apply to the combined hash only. The two standalone route patches have no full DRC claim. Before adoption, review legibility, rerun protection and mechanical checks and regenerate the power package under a new revision. Preserve the original s57 archive.
