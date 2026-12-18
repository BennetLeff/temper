# U200–U202 · Matching three sensor-tab seats

Original root `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Identity only. Keep disconnected.

[Inputs](inputs.sha256) separate the RFQ 03 A1-Q1 tab `5893738d9b5d4676f3735a627afae4935cf3321f162cc9fbd2f098b3e401e6e7` from the WP2 r5.4 cap-only coupon. The [H3 position and M2 versus M2.5 conflicts](../fasteners/README.md) remain. These axial examples assume alignment and rigid seating. All dimensions are mm. No parts, order or drawings changed.

## U200 · Keep the Hall datum

Knob contract I03 preserves the die position. Use the shared w = −4.00 target and a tab parallel to the front as an exact construction. No numerical tab tilt allowance is inferred. The UI's `layout/gates.py` predicts w = −4.10 to −3.80 from E5 and solder allocation. That envelope is not a signed magnetic acceptance band.

WP2 `sim/field_inputs.json` places the D10 × 5 magnet centre at +4.80, lower face +2.30. At the target die, rest separation is **6.30**, or **5.20** at the 1.10 nominal stop travel in `sim/sensing_sheet_info.json`. The UI floorplan's 5 mm comment assumes another face datum. WP2's rest face range 1.533–3.067 gives 5.533–7.067 to the fixed die. The 1.283–3.317 `sensing_gap_total` in `sim/tolerance_a4.json` is centred on 2.30 with extra panel variation and a null requirement. Do not treat it as absolute die separation or add panel variation twice.

## U201 · Measure all three seats

Let A be the installed die rise above the PCB, Z = 4.00 + A the desired front PCB depth, Tᵢ the local fascia thickness from the common front datum and Bᵢ the local PCB thickness. PEEK height Sᵢ = Z − Tᵢ must meet E5 [1.68, 1.88]. A 1.02 bore plus 0.48 point requires Tᵢ ≥3.00 for the 1.50 web. Assume this drill exactly. The [one-pitch sensitivity](../stack/README.md) requires 3.28–3.40 grip with the exact 4.00 screw and G3 gap. For a level board require Z inside **all three** intervals

`Tᵢ + [max(1.68, 3.28 − Bᵢ), min(1.88, 3.40 − Bᵢ)]`.

For uniform T = 3.00 the UI model uses 1.10 package height less 0.32 Hall depth plus solder. Measure A before matching. Package height is a maximum.

| A | S | Accepted B with original screw |
|---:|---:|---:|
| 0.78 | 1.78 | 1.50–1.62 |
| 0.83 | 1.83 | 1.45–1.57 |
| 0.88 | 1.88 | 1.44–1.52 |

A constructed case with T = (3.00, 3.05, 3.10), B = (1.48, 1.55, 1.67), A = 0.83 gives S = (1.83, 1.78, 1.73). Common Z is 4.80–4.83, so the target 4.83 just fits. At T = 3.175 and A = 0.78 the target requires 1.605, below E5.

A counterexample at uniform T = 3 and B = 1.56 uses S = (1.73, 1.83, 1.78). All three axial projections meet grip limits. The support plane interpolates to 1.78 at the axis using H1–H3 weights (14,14,27)/55, yet slopes 0.10 over 22, or 0.2604°. A centre reading misses this tilt. This is an ideal plane example, without finite contact patches or board bending.

## U202 · Adjust grip behind the PCB

**Simplest conditional option** at T = 3.00 and A = 0.78 keeps 1.78 PEEK and the original screw. A hypothetical 0.10 underhead shim covers B = 1.44–1.52 and no shim covers 1.50–1.62. Positive shims cannot rescue thicker boards.

For the entire 3.12–3.64 E5 grip range, consider a hypothetical 4.248 underhead length with the donor tip geometry. Choose each rear shim from the [five intervals](results.txt). Zero through 0.416 in steps of 0.104 brings every grip to 3.536–3.640. Penetration is 0.608–0.712, leaving **only ±0.008 combined penetration error** before reaching either 0.600 or 0.720. Five settings including zero are minimal because four windows of width 0.120 cover at most 0.480 of 0.520. Equal slices maximize uniform reserve. With the same 1.30 head height the maximum rear reach stays 4.94 from the local rear surface. This construction applies only after web, E5 and plane checks.

Neither shim nor alternate length is established by the BOM. Require measured seats, clamped heights, face flatness, U8 and C16 clearance, usable thread, bearing, insulation, tool access and a field check before reconsidering. No strength or retention conclusion.

Run `sh docs/rfq03/matching/check.sh /Users/bennet/Desktop/temper` from the integration checkout. [Rust tests](matching.rs) compare interval predictions to individual seats, check the 1 µm grip grid and reject a further 1 µm of uniform error.
