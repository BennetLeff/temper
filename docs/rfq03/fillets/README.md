# U4 corner radius and edge error · U281–U283

**The shortest flat sets the radius limit.** In the [U275 equal-area stencil](../scallop/README.md), a 25 µm common corner radius leaves at least 28.075 µm of the original 60 µm flat. The modeled loss of opening area is 0.066235%. An additional 5 µm of outward contour error on each side consumes all of the nominal 10 µm web reserve.

These are geometric scenarios on the disposable R8-VIA controller. The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep the RFQ unchanged, J4 disconnected, all 1,328 vias filled and capped, and manufacturing on hold.

## U281 · Model tangent fillets on the exported shapes

The [reader and model](round.rs) use [pinned U275 artwork](inputs.sha256) and the original [Gerber decoder](../scallop/verify.rs). Each corner becomes a circular arc tangent to both adjacent edges. For absolute direction change θ in radians and radius r, each tangent consumes r tan(θ/2) of straight edge. Adjacent tangents must fit within their shared edge. These outlines have monotone upper and lower chains along X and an 810 µm central height, so the local arcs in the tested range stay on separate boundaries.

The largest common radius on a whole-nanometre grid is **46.985 µm**. At 46.986 µm neighboring tangencies overlap on the middle row. The 165 µm outer-row flats allow up to 136.900 µm in that row alone. A zero-length surviving flat is a geometric endpoint. Any required residual straight edge reduces the allowed radius.

| Required surviving flat | [Maximum common radius](limits.tsv) |
|---|---:|
| 10 µm | 39.154 µm |
| 20 µm | 31.323 µm |
| 25 µm | 27.408 µm |
| 30 µm | 23.492 µm |
| 40 µm | 15.661 µm |

## U282 · Separate opening area from actual transfer

Each convex corner removes r²[tan(θ/2) − θ/2] of area. Each concave corner adds that amount. The inclined edges here always pair one convex and one concave turn of the same magnitude. With a common radius their area changes cancel. The four right angles leave a net reduction of (4 − π)r² per aperture. Perimeter decreases at both types of turn.

| Radius | [Total area](openings.tsv) | Change from 7.29 mm² | Ideal volume at 120 µm thickness |
|---|---:|---:|---:|
| 0 µm | 7.290000 mm² | 0 | 0.874800 mm³ |
| 25 µm | 7.285171 mm² | −0.066235% | 0.874221 mm³ |
| 40 µm | 7.277639 mm² | −0.169562% | 0.873317 mm³ |
| 46.985 µm | 7.272945 mm² | −0.233952% | 0.872753 mm³ |

At a common 25 µm radius, all nine openings retain 0.809463495 mm² each. Independent radii anywhere from zero through 25 µm can break that equality. Counting only convex losses for the lower bound and only concave gains for the upper bound gives 0.809446559–0.810016936 mm² per aperture.

For straight vertical walls the geometric area ratio is opening area divided by perimeter times thickness. At 25 µm radius and 120 µm thickness, the middle row has ratio 1.723399 and the outer rows 1.836286. The [sweep](openings.tsv) uses illustrative 100, 120 and 150 µm thicknesses. Ideal volume assumes complete filling. Wall taper, paste release, printing, reflow and voiding require process evidence.

## U283 · Bound drill, land and web clearances

The model fills the tangent triangles at all concave corners using the largest admitted radius, while retaining every original convex corner. This outer envelope contains every independently rounded aperture in the range. It preserves the original convex hull and bounding box. The [U274 continuous drill check](../scallop/verify.rs) runs on all edges of that envelope with ±0.050° about (123, 58) mm and another 50 µm of radial motion. The same 20.497 µm land, 20.906 µm drill and 410 µm web lower bounds still hold.

Separate, extra outward contour error up to e reduces the guaranteed land and drill gaps by e and the web by 2e. The [error budget](allowances.tsv) leaves 15.497 µm land, 15.906 µm drill and 400 µm web at e = 5 µm. Preserving a full 20 µm reserve on both land and drill allows only 0.497 µm of additional outward error by these bounds. Losing a guarantee does not establish contact. Verify actual contour and registration data before choosing a stencil.

Run `sh "$s/fillets/check.sh"` from the equal-area U275 scratch plots directory, with `s` set to the absolute integration checkout's `docs/rfq03` directory. Seven tests cover a square rounded to a disk, a re-entrant L shape, winding reversal, physical flats, one nanometre past the limit, clearance with filled tangent triangles and a changed Gerber slope.
