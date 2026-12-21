# Temper Bench 1 · full assembly review · HOLD

**21 December 2026 · Internal review only.** No upload, purchase, fabrication, assembly, connection or energization authorized. This packet supersedes all previous power-board assembly lists and placement files. Use one complete assembly process. Do not load a stock-only subset or apply more angle corrections to this CPL.

The selected native-21 stage15b reference is 9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94. This job covers **only** the separate 290 × 190 mm U858 rectangular bench PCB e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780. No revisions to copper, mask, profile or drill. The original CAD still carries an obsolete regulator identity. Apply [Electrical.md](Electrical.md) and the enclosed assembly revision together.

## File selection

| File | Scope |
| --- | --- |
| Bench1-Bare-HOLD.zip | Eleven unit fabrication files, SHA-256 40c160b05d8bbdf8ddf2cd31258e8a11ddca73734e16f9ab1a9566b1ce30a652. Follow [Fabrication.md](Fabrication.md) for stack, fill, inspection and the single J11 option. |
| assembly/Full-BOM.csv and Full-CPL.csv | Matched top-side SMT set. 89 lines and 461 placements per unit. Five unassigned codes are deliberate holds. U3, U37, U38, U39 all MIC5233-5.0YM5-TR C219988 at 270°. U88 fitted, R204 zero ohms, C208 absent. |
| assembly/Full-inventory.csv | 511 references with process and fit counts. Includes excluded and external items. Use Other-processes.csv and Extras.csv for work outside the SMT set. |
| assembly/Sourcing-11.csv and Supply.tsv | Five-unit planning minimums before attrition, with 36 affected placements per unit. Timestamped inventory is a snapshot. Recheck availability, maker, package, feeder allowance, MOQ and traceability. |
| assembly/Top-review.gtp | All 1,392 top apertures including 32 for stud reflow. C208 has none. Review only. Separate stencil processes or a qualified combined process require assembler approval. |
| assembly/Placement-review.tsv and Pad-map.csv | Per-reference corrections and pin geometry. Pad map uses positive Y down. CPL uses mm, right positive and down negative. Keep the single-board origin. |
| assembly/Harness.tsv | Connectivity reference only. K1/K2 remain external. Keep F1 out. |
| Drills.csv and Inspection.csv | Bare board measurements. CONTENTS.sha256 verifies all packet files. |

## Required disposition before any order

1. Request **JLC-added removable rails, tooling holes and fiducials** on a supported routed panel. Return panel drawing and machine preview for approval. Keep the finished outline and individual origins fixed. Show separation access around overhangs, nearby parts and exposed contacts. Rails alone cannot settle finished-edge interference. Confirm the capped-via construction with 2 oz on every layer. The previous bare-board estimate excludes this assembly and panel work.
2. Source all eleven exceptions before starting one build. Use genuine [RECOM R24C2T25/R-R](https://recom-power.com/en/products/dc-dc-converters/dc-dc-smd/rec-p-R24C2T25%21sR-R.html) at U41/U42. C9900245652 lacks matching maker evidence. Require the actual 36-pin library, orientation, web and joint review. Confirm exact ordering strings for C12/C13/C19/C20 and R175/R182/R187. No blind substitutions or hand completion of missing SMT. If one line cannot be sourced, hold the entire build.
3. Preview all 461 placements after sourcing. Verify pin 1, polarity, body, centroid, side and orientation against the exact assigned packages. Inspect the 22 rows without a numbered-pad fit first. For R5 independently map force pads 1 leg_ret and 4 hv_ret, sense pads 2 ocp_kelvin_p and 3 ocp_kelvin_n. Do not infer equivalence from numbering. T1 is CST3015-100ED, body origin (135, −110) mm. Its pad-box midpoint is displaced by 1.10 mm. Return every proposed edit for approval.
4. Assign a qualified assembler to the 38 THT items plus two 01250003H fuse clips, with controlled preheat and joint-fill inspection on 2 oz planes. Assign the eight [74650074 studs](https://www.we-online.com/components/products/datasheet/74650074.pdf) to through-hole reflow, separate from ordinary THT. Verify 1.60–2.00 mm at the stud sites, paste volume, process temperatures and joint inspection. No wave solder on studs. Do not silently replace with 74650074R. Confirm clip retention, fault rating, J1 input-path suitability and mechanical supports separately. Leave the cartridge uninstalled.
5. Close regulator qualification, PS2 fifth-feature disposition, all supplier deviations and a first-article review plan before release. Confirm assembly ownership in writing. No automatic substitutions, split builds or automatic CAM approval.

[JLC panel guidance](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) · [Global sourcing](https://jlcpcb.com/features/global-sourcing-parts)
