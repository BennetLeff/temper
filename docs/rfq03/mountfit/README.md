# Sensor tab screws and UI notch bearing · U499–U501

The original root’s `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. Manufacturing and powered tests remain on hold. These are two separate mechanical comparisons in millimetres. No board, donor, hardware selection or order was changed.

| RFQ 03 PCB | SHA-256 | Separate mechanical model |
|---|---|---|
| A1-Q1 tab | `5893738d9b5d4676f3735a627afae4935cf3321f162cc9fbd2f098b3e401e6e7` | Fresh panel based on the WP2 r5.4 cap-only coupon |
| UI-K3 | `6c56d55e49aab57f9a1e442295cd3f46e9f3c895fcc32295e9ea4c0e7dd9fefa` | R43 carrier boss and UI fastener |

## U499 · Preserve the Hall datum while changing the screw stack

The [donor calculation](../stack/README.md) leaves only 0.14 tip clearance at the thin end against 0.30 required. The M2 screw also differs from the UI owner's M2.5 designation. Use the [new +28 pattern](../tapfit/README.md) on a fresh panel only. The old and new holes overlap. Do not cut the donor.

The [catalogue inputs](catalog.tsv) include [Westfield WF38645](https://www.westfieldfasteners.co.uk/Bolts-Screws-Metric/Machine-Screw-Slotted-Cheese-M2.5x5-solid-Brass.html), a brass slotted screw listed at M2.5 × 5, pitch 0.45, head Ø4.5 × 1.6. Screen for 4.90–5.10 actual underhead length and no head larger than this envelope. The following are proposed acceptance conditions. No supplier accuracy or availability is assumed.

- Replace all three blind thread envelopes with M2.5, full-diameter depth 1.30 ±0.02, no more than 0.02 extra bottom relief and a usable female thread to 1.00. A 2.85 sheet leaves 1.510 web at the bore. This changes the bore process. Pockets keep their own independent 1.50 web requirement.
- Keep insulating front supports in E5 at 1.68–1.88. For the [common plane](../matching/README.md), first require each front height to equal 4.00 plus installed die rise minus local sheet depth. A 3.15 sheet with 0.78 rise needs 1.63 and fails. No rear washer can fix it. At the U201 positive example the heights are 1.83, 1.78 and 1.73. The nominal 5.00 screw then uses rear shims of 0.80, 0.80 and 0.70. These shims stay behind the board, away from the [local film](../seat/README.md).
- At each seat measure screw length minus clamped front support and PCB thickness. Subtract 0.855 from that reading, then select the nearest single rear shim between 0.40 and 1.10 in 0.10 steps, choosing the thinner at a tie. The [selection table](results.txt) uses µm. No single fixed thickness covers all seats.

The actual difference spans 1.260–1.980 over 3.12–3.64 of grip. With ±0.020 measurement error including display rounding, readings span 1.240–2.000. The shim grid brackets every target to within 0.050. Add ±0.020 shim thickness and ±0.020 additional net change under clamp, heat and service. Total error at the tip is at most 0.110. Penetration therefore stays within **0.745–0.965**, leaving at least **0.315 gap**. With 0.20 maximum tip loss and 0.08 maximum entrance loss, ideal axial overlap is at least 0.465. One pitch is a comparison inherited from U189. It proves no strength or retention. The [integer sweep](screen.rs) checks 945,952 cases. The continuous inequalities cover the intervals between them.

## U500 · Check the shifted solids and service limits

The [OpenCascade replay](witness.cpp) reads the same DXF and PCB pattern as U213. It builds four panel, slab and fastener examples with ten maximum Ø8.5 pockets. All twelve screw axes clear the shifted tab by 0.025. All contact faces meet without modeled overlap. The adverse fourth example uses a 5.095 screw and 3.370 grip. A reading of 1.705 selects 0.80. Two adverse 0.020 shifts leave an effective 0.76 shim and reproduce the [0.315 clearance](witness.txt). The bore is an envelope cylinder. Individual helical threads, relief and chamfers require a real section and gauges.

The trial assumes Ø2.65 minimum holes, Ø2.50 maximum shafts and 0.050 maximum combined lateral mismatch, including placement, expansion and reassembly. H3 and its hardware have only 0.025 shaft clearance at that limit. At 0.076 mismatch there is interference. For Ø5 maximum insulating spacers and shims with Ø2.8 model bores, cap their radial movement at 0.20 and the pattern error at 0.05. H3 retains 0.25 to R25 and 3.00 to the nearest maximum pocket before pocket location error. Recheck registration of all three supports and tool clearance. Maximum rear reach from the sheet rear rises from 4.94 to 5.955.

**Bridge compliance remains open.** Nominal Ø2.7 against M2.5 only provides 0.10 radially. The trial fails a radial interpretation of the knob contract P04 clearance of 0.20. It also misses a 0.20 diametral allowance at the assumed smallest hole. Tight flat-bottom tolerances, shallow usable threads and eight shim grades need shop and P01–P05 disposition. Check support parallelism, minimum bearing, electrical isolation, actual hot and cold dimensions, preload, relaxation, slot access, cable path and field response. Keep each shim with its measured screw and seat, or repeat matching on service.

## U501 · Put a smaller washer inside the H5 keepout

The [original Ø7 option](../fasteners/README.md) exceeds the actual rule polygon even when centred. [Bürklin BYB-3-16H914](https://www.buerklin.com/en/p/by-b/nuts-washers-rings/byb-3-16h914/16H914/) lists Ø6 × Ø3.2 × 0.5 galvanised steel for M3. This is a UI-only dimensional candidate. Never use it on the sensor tab.

Screen for a washer outer radius 2.95–3.05, inner radius 1.575–1.625, thickness 0.45–0.55 and assembly offset from the screw axis ≤0.15. Assume a flat boss radius ≥2.95 with ≤0.05 offset, head bearing radius ≥2.65 and no inner relief extending past radius 1.80. Assume slot radius 1.70 ±0.05, edge distance 2.00 ±0.05 and ≤0.12 registration between fastener and board. This leaves 0.030 minimum shaft clearance at Ø3 and 0.179530 inside the keepout for the washer. The open slot cannot enforce this alignment. Verify the entire mount pattern.

In the screw frame, enlarge the open slot to radius 1.87 and move the board edge inward to 1.83. This bounds all radial errors in the preceding model. The conservative footprint at radius 2.65 covers 7.554345 mm² directly under the head. The washer extends the guaranteed projected radius to 2.80 over the boss and covers 9.440483 mm², 24.97% more in this comparison. Integration along both axes and a solid intersection agree. The extra projection requires load spreading through the washer. No increase in load capacity is inferred.

For a sensitivity of 1.44–1.76 PCB thickness, ±0.10 screw length and the above washer, the BOM M3 × 6 projects 3.59–4.21. The STEP 6.60 alternative projects 4.19–4.81. At a hypothetical 5.00 usable depth they leave 0.79 and 0.19 minimum, respectively. The 8 mm boss envelope does not specify its internal bore. Inspect the actual thread, washer flatness, insulation, burrs, clamp print on both shoulders, edge damage and retention under cycling. The [OLED carrier study](../mechanics/README.md) remains separate.

## Replay

Run `sh docs/rfq03/mountfit/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The runner verifies the five earlier study manifests and original input hashes. It reruns the U164 bearing and U213 donor checks, tests adverse dimensions and altered catalogue inputs, then compares both numerical records. Use Rust 2021, pdftotext, C++17 and OpenCascade as in U213. No model is exported.
