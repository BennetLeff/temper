# Power J3 and J11 in the R43 enclosure

15 December 2026 UTC · U69–U74 · Isolated s57/U61 comparison

The root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks covered 69 inputs before and after the replay. **Keep stage15b and R8-VIA disconnected.** J4.1 supplies 15 V on stage15b and receives BIAS_GOOD on R8. RFQ 03 excludes the power board. No hardware, order, baseline, original CAD or release files changed.

**Keep mechanical fit on hold.** The revised guide and cable clear the modeled parts in the wiring checks. The connector bodies still need exact profiles. The full [replay](results.txt) retains five fit findings. Three involve the outer limits of the two plugs. The other two predate this trial.

## U69 · Locate each plug from the contacts

[KiCad](pads.py) reported identical pad data on the s57 archive and U61. The old R41 formula used by R43 added half the 7.92 mm post spacing to the **body center** as if it were pin 1. That placed the J11 mate at X 129.46, **3.96 mm too far right**. The revised center is (125.50, 110.20). The post row lies 0.55 mm away from the body center. [The regression](width.rs) computes the post centers from the board coordinates in the R43 frame (x − 141, 236 − y, 26 + z), in mm.

| Board pad | Outer circuit | Net | PCB X, Y | R43 X, Y |
|---|---|---|---|---|
| J11.1 | 1 | `blw_lr` | 262.54, 125.25 | 121.54, 110.75 |
| J11.2 | 3 | `n_filt` | 270.46, 125.25 | 129.46, 110.75 |
| J3.1 | 1 | `l_filt` | 217.65, 11.81 | 76.65, 224.19 |
| J3.2 | 3 | `tco_l` | 217.65, 3.89 | 76.65, 232.11 |

The middle position is empty. Keep the board's two-pad numbering explicit when comparing drawings. The frozen board says B2P3-VH(LF)(SN). The s57 order BOM specifies the gray B2P3-VH-H(LF)(SN), [C160900](https://www.lcsc.com/product-detail/wire-to-board-connector_jst-b2p3-vh-h-lf-sn_C160900.html). The catalog footprint uses outer labels 1 and 3 and shows 1.80 mm holes. Both boards have 1.70 mm holes. Verify finished holes and the exact post variant before any footprint change. The pinned `PROTOTYPE-LOT.md` names VHR-3M for both. R43's earlier J11 notes say VHR-3N. No substitution is approved.

## U70 · Bound the unknown latch position

![Connector clearances measured from each post row, in mm](fit.svg)

The [JST VH drawing](https://www.jst-mfg.com/product/pdf/eng/eVH.pdf) (pp. 1–3 and 6) and the footprint yield an 11.82 mm span across the header and an 8.50 mm depth split 3.70 and 4.80 mm about the post row. Use the top-entry mated outline of 10.50 mm depth and 16.50 mm height. The exact gray header and VHR-3M mating solids were unavailable. The old J11 box used 8.70 mm depth.

Let **d** be the mated projection toward PS2 on J3 or F2 on J11. If the full header fits inside that outline, d can run from 3.70 to 5.70 mm. The opposite side reaches 10.50 − d. The combined bounds span **12.50 mm** across all offsets. A single plug occupies only part of that space. This screen conservatively extends the outline through the full height and 30 mm of vertical extraction. A latch above a short part may clear even where the boxes intersect. Side motion and latch access still need separate checks.

| Obstruction | Distance from post row | Condition for the project's 1.00 mm mechanical gap |
|---|---:|---|
| J3 toward PS2, [STEP solid](sweep.py) | 4.950 mm | d ≤ 3.950 mm |
| J3 toward PS2, archived bounding box | 4.868 mm | d ≤ 3.868 mm |
| J3 toward reserved F1 space | 6.055 mm | d ≥ 5.445 mm |
| J11 toward F2, centered upper width | 4.950 mm | d ≤ 3.950 mm |
| J11 toward original fin during lift | 5.900 mm | d ≥ 5.600 mm |
| J11 toward revised fin during lift | 8.000 mm | All offsets in the trial range clear the fin |

PS2's STEP face ends at X 71.700. The wider archived bound ends at 71.782. F2 uses the [Schurter UMT-H drawing](https://www.schurter.com/en/datasheet/typ_UMT-H.pdf) (p. 2) for 3403.0279.23, with a 5.40 mm width at the high end of the tolerance and Y 118.40 center. The 15.4 mm length overlaps the post region in X. These checks do not account for placement error.

**What to measure next.** Register the exact seated housing and latch to the post centers. Measure toward the obstruction at each shared height through extraction. Add adverse placement, thermal and fit variation to that projection. The total must stay within 3.950 mm in the two nominal cases above. Use 3.868 mm toward PS2 while its wider bound remains unresolved. That leaves just 0.168 mm beyond the header on J3 and 0.250 mm on J11. These are mechanical limits only.

The old fin and F2 have no common rectangular solution. The revised fin fixes this constraint. The PS2 and F1 bounds also have no common solution. The s57 `ORDER-PACKAGE.md` excludes both clips and the F1 cartridge. Keep the F1 reservation visible in regression results. Any later fitted case needs the actual clip and cartridge profiles and its own protection review.

## U71 · Rebuild the guide against the matching assembly

The [guide change](guide.patch) moves the fin face from Y 104.85 to 102.75 and its tip from X 121.211 to 117.562. Both mounting holes stay fixed. The J11 tie point is (125.192, 108.488, 50.66). Cable to fin is 2.317 mm within the 0.30–3.00 mm project range. The housing bounds clear the guide by 3.231 mm seated and **1.200 mm throughout the lift**.

The [withdrawal check](access.py) tests the swept plug against non-board parts whose boxes come within 2 mm on each axis. It omits each plug's own moving leads and checks the board separately. The J11 guide is the nearest non-board obstacle at 1.200 mm, leaving just 0.200 mm above target for the combined mounting, flex and reassembly error. The protective-earth lead is 4.361 mm from the J11 sweep. J3 has no non-board obstruction inside the 1 mm target. This covers straight travel with the local restraint released. It cannot establish that the latch is reachable or that the harness can follow that motion.

The revised fin intersects an old PS1 solid in R43's stage-13 model. The [assembly adapter](rebase.py) replaces the entire power-board model in a scratch copy using the s57 STEP, the inherited 2.5 mm lead trim and all 14 fallback envelopes. This preserves both 25 mm connector allowances and the F1 reservation. It reimports 412 component solids, 14 envelopes and one slab. Minimum guide distances are 2.655 mm to components and 3.400 mm to the board. PS1 remains part of the selected stage15b design.

The [J3 adapter](assembly.py) uses R43's nominal board top at Z 27.5 and the seated plane at Z 44.0. R43's old J3 box occupied Z 38.6–49.4. Two 3 mm cable ends stopped 6 mm above the new plane. Moving only their endpoint centers from Z 51.5 to 45.5 closes that gap. Both bends retain a 9.60 mm radius. The modeled paths measure 180.116 and 137.204 mm. Crimp details and termination allowances remain open. Do not use the modeled paths as cut lengths.

## U72 · Catch cable contact even when the retention check passes

The prior Z 60 span still received a retention PASS with **−0.01 mm** reported headroom. The [solid comparison](sweep.py) reproduced contact at C152 and a 0.952 mm gap at C151. A negative value would inflate the clearance calculated by subtracting the allowed sag. The [new check](assess.jq) blocks values below the project's 3 mm warning floor before accepting the sag result.

The new route rises through (125.5, 101.75, 66), passes (100, 128, 60) and crosses the capacitors on a short plateau between (52, 128, 65) and (0, 128, 65). C152 now has **4.987 mm** clearance and C151 has **5.389 mm**. The 333.659 mm modeled path has a minimum radius of 12.557 mm against the 11.60 mm rule. The [classification correction](domain.patch) assigns the J3 mate and all three thermal-cutoff leads to the mains side, following the s57 net audit. Other classifications retain the legacy assumptions, including the separate thermal-cutoff device bodies.

| Test on the revised copy | Result |
|---|---|
| Clearance rules | All 11 passed. Seven other rows are informational. The smallest excess was 0.20 mm at the J13 barrier to controller. |
| Four retained ends | Margins of 4.96 mm at J11, 33.12 at PS3 AC, 6.12 at PS3 DC and 9.31 at J13. Without the J13 tie, the check against the full set of mains-side parts fails. |
| Unsupported 317.2 mm span | 159 samples at 2 mm intervals. Minimum 16.54 mm to low-voltage parts, leaving 11.55 mm after subtracting the 4.99 mm allowance. |
| Whole lead including ends | 16.48 mm to the nearest classified low-voltage part and 39.85 mm to the Wi-Fi coax. Applying the same allowance leaves **11.49 mm** against the 8 mm project rule. |
| Negative controls | Reject the contact value, 2.99 mm headroom and 7.99 mm remaining whole-lead clearance even with otherwise passing reports. |

The allowance is a geometric scenario. Real cable stiffness, sag under load, thermal movement, retention strength and the fitted housing profile need independent evidence.

## U73 · Check the evidence beneath each PASS

A changed measurement can escape a checker that trusts a saved minimum. Replacing the 18.50 mm reading at 156 mm with zero left the old result unchanged. The old checker also accepted a renamed J13 clearance rule with the same rule count. Both examples used synthetic edits. A fresh assembly run reproduced all three original reports byte for byte. Their hashes appear in [the replay](results.txt).

The [updated checker](assess.jq) requires each of the 11 named rules and its limit, both cable bend rules, the four expected tie and terminal pairings, numeric gaps and consistent retention margins. The reach and distance reports have 0.1 mm and 0.01 mm resolution respectively. The consistency check allows 0.06 mm for their combined rounding with the reported margin. It still requires nonnegative margins. The checker verifies the 159 sample positions along the route, checks each low-voltage clearance, recomputes the minimum and subtracts the allowance independently. The 8.00 mm boundary passes and 7.99 mm fails.

| Deliberate report changes | Cases | Accepted by b45e2deb7 | Accepted now |
|---|---:|---:|---:|
| One zero low-voltage reading at each position | 159 | 159 | 0 |
| Replace a rule name, zero a limit or zero a measurement | 33 | 21 | 0 |
| Incorrect terminal margins, distances or tie gaps | 12 | 12 | 0 |
| Duplicated rows, invalid fields, inconsistent summaries and DC cable failures | 8 | 8 | 0 |
| Total | 212 | 200 | 0 |

The [cases](mutations.jq) exercise the report validator while keeping the upstream PASS. This is a targeted test of specific defects. It cannot estimate how often mistakes occur or detect every consistent error shared by the geometry and its reports.

## U74 · Include the harness group in the static fit review

The existing board checker skips the harness group. The new [independent screen](harness.py) reads 25 rebuilt harness routes and 427 power-board bodies, including the slab and 14 fallback boxes. It covers all 10,675 route and body combinations. Bounding boxes eliminate distant segments. OpenCascade measures the remaining candidates on the STEP solids. Raising the C152 solid by 5 mm in memory reproduced contact in a separate control.

All six pairs under the 1 mm project fit threshold involve a lead and its own termination. The two J1 leads, both J3 leads and the J11 lead intersect the conservative connector boxes. The earth lead comes within 0.267 mm of J6. The test records all six and rejects a changed set. Resolve the actual contacts, wire exits and strain relief with the mating profiles. A zero minimum can hide a second contact along the same route. The nearest other pair is the J4 lead to the power-board slab at 2.9707 mm. This is distinct from the controller J4 housing finding.

The screen covers the static modeled pose only. The five enclosure findings remain open. A complete fit claim would need validated part and cable shapes, explicit allowed contact regions, actual motion and worst-case variation from mounting, heat, flex and reassembly. A missing or unbounded input keeps that claim open. The 1 mm mechanical screen supplies no electrical insulation qualification.

## Read the regression result

The unmodified fit checker reproduces four historical findings on 427 bodies. The trial removes the old 0.555 mm J11-to-anchor finding. Its combined plug bounds now intersect PS2 and reserved F1 space at J3 and reduce the old F2-to-J11 result from 0.755 mm to zero. T1 to the J2 coil lug stays at 0.50 mm. The board edge to the controller J4 body stays at zero. [The test](probe.sh) requires the checker to return failure and exactly these five findings. A successful replay preserves the hold. No exclusions or original expectations changed.

Run from the integration worktree with the local Mac inputs, KiCad 10.0.4, Rust, jq 1.8.1, build123d and the R43 numerical and VTK environments.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/connectors/check.sh "$root" --full
```

Omit `--full` for the pad, fit, lift and capacitor checks only. The [runner](check.sh) uses the [power inputs](power.sha256), [R43 inputs](enclosure.sha256), 228 hashed STEP files and archived order manifests. It applies the U61 copper and reference patches to an isolated PCB, checks the result and compares courtyards and contacts. The [prior rebuild](../integration/README.md) compared 413 solid bounding boxes. This trial uses the archived STEP for the assembly.

| Input | SHA-256 |
|---|---|
| R43 bundled PCB | `7430159671582725070640393982e4fcc1b24bdb721b83224b4419ad9329fa66` |
| s57 archive PCB | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| s57 archive STEP | `1943f5ebed6ff3c5f2df2d15f8629284181f5133ad2da9d3feae65d9cea74cdf` |
| s57/U61 PCB | `4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b` |
