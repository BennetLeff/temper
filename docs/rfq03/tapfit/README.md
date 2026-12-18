# U212–U214 · H3 in a fresh coupon model

Original root `hardware/CURRENT.tsv` selects native-21 stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Identity only. Keep disconnected.

[Inputs](inputs.sha256) separate RFQ 03 A1-Q1 tab `5893738d9b5d4676f3735a627afae4935cf3321f162cc9fbd2f098b3e401e6e7` from the WP2 r5.4 cap-only donor. **The +28 trial clears the modelled pocket. It cannot be implemented by adding a bore to the +29.5 coupon.** All dimensions in mm. No model or order was changed or exported.

## U212 · Why the donor differs

`output/temper-knob-contract/CAD-WORKFLOW.md` attributes the earlier move from +28 to +29.5 to clearing a pocket in the puck63 design. Its R0.9 pilot belongs to that history. WP1 `pockets.md` records the later ten-pocket pattern with 4.8 to the original spacer. No inference about the earlier collision follows from the current geometry.

The r5.4 cap-only shop DXF, coupon STEP, assembly and PDF T3 callout agree on +29.5. Use the Ø1.6 pilot from the dimension and solids. In `src/drawings.py` the plan symbol adds 0.4 to its radius, and section B–B shows pockets P0 and P5 while omitting the on-axis tap. The section dimensions sheet thickness 3.00 ±0.15. At 2.85 a fixed 1.50 total drill leaves only 1.35 web against a 1.50 minimum. The ±0.05 pocket web callout cannot close this.

## U213 · In-memory replacement

[Rust](trial.rs) reads the three NPTHs, shop circles and board keepout. The [OpenCascade bridge](occt.cpp) rebuilds the original panel with the ten blind pockets and three pointed pilots. Both directional solid differences versus the standalone STEP and the installed panel are below 0.000001 mm³. The donor tab also matches a rectangular proxy with three Ø2.2 holes. A1-Q1 uses Ø2.7. The trial replaces that proxy with a simplified slab using the order's hole centres and sizes and uses H3 as the new T3 parameter. It translates the actual STEP screw and PEEK solids together. H1, H2 and all pockets stay fixed.

| [Solid measurement](results.txt) | Original T3 | Trial T3 |
|---|---:|---:|
| Screw overlap with simplified A1-Q1 slab, mm³ | 3.348511 | 0 |
| Screw overlap with untapped pilot stock, mm³ | 0.583917 | 0.583917 |
| PEEK to P0 magnet | 5.00 | 3.50 |
| Panel volume, mm³ | 25561.616992 | 25561.616992 |

The screw overlap with the pilot reflects the absent thread profile. The moved spacer contacts both faces without volume overlap. P0 projects 0.55 behind the panel and stays 1.23 off the slab nominally. No H3 boss or separate relief is modelled. Equal panel volumes conceal **2.333981 mm³ of material change in each direction**. Straight portions of the old and new Ø1.6 bores overlap by 0.10 in width and 0.038104 mm³ in volume, before thread cutting.

## U214 · Remaining envelope

With Ø8.5 maximum pocket, the nominal pilot and M2 envelope leave 4.95 and 4.75 to P0. The Ø5 spacer with 0.10 radial play leaves 3.15. On the +x line only x = 22.25–25.40 lies between pocket and floating spacer before process allowances. The 0.1 deep rim polarity mark has no located cutting profile here. Confirm its extent and pocket placement.

Allowing another 0.35 of board play, the spacer has 1.05 to the board edge and 0.40 to the R25 exclusion in the panel frame. Staying inside the H3 rule polygon limits a circular footprint with these plays to Ø5.099195, leaving just 0.049597 radially at Ø5. This is a screening boundary for a possible land. The rule alone cannot establish bearing or insulation. Check actual seat, C16, tool and installed clearances. Retain the [M2.5 versus M2 conflict](../fasteners/README.md), [G3 and thread hold](../stack/README.md) and [three-seat conditions](../matching/README.md). No release or rework.

Replay from the integration checkout with `sh docs/rfq03/tapfit/check.sh /Users/bennet/Desktop/temper`. Requires Rust, C++17, pdftotext and OpenCascade (tested 7.9.3, override `OCCT_PREFIX` if needed). The runner checks both hardware identities, file pins, three Rust controls, valid single-solid geometry and the expected measurements.
