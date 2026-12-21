# Temper Bench 1 · U888 full assembly candidate · HOLD

**21 December 2026 · Internal review only.** No upload, order, fabrication, assembly, wiring or energization authorized. This package revises U876 for the rectangular U858 bench board only. Do not use earlier assembly lists, apply further rotation offsets or build a stock-only subset. Keep stage15b and R8-VIA disconnected.

## What changed

The proposed parts in [Engineering.md](Engineering.md) and [Full-BOM.csv](assembly/Full-BOM.csv) override archived CAD labels at C12/C13/C19/C20, C126–C129 and R175/R182/R187. Keep MIC5233-5.0YM5-TR at U3/U37–U39. C42/C43 remain 100 nF. Use all 461 placements, with U88 fitted, R204 at 0 Ω and C208 omitted. The approved-for-review panel inputs are unchanged. J1 rotation is a mechanical study only.

## Conditions before any release

1. Resolve the eight rows in [Sourcing-8.csv](assembly/Sourcing-8.csv) and refresh availability for all 89 lines including attrition. Confirm genuine RECOM R24C2T25/R-R, Coilcraft CST3015-100ED and TI UCC21550BDWKR with the actual supplier library. Obtain technical sign-off on every change. No substitutions, partial builds or manual completion of missing SMT.
2. After authorization, obtain the supplier preview of all 461 placements using the assigned order codes. Compare pin 1, orientation, package, centroid, side, polarity and joints with [the local review sheet](assembly/Review.svg) and board pads. Start with the 22 [flagged rows](assembly/Manual.tsv). Confirm the four capacitor negative bands face right in the board top view. Check R5 by physical Kelvin function, T1 by body center and both RECOM 36-pin packages for solder-mask webs and joint fit. Return all proposed changes for approval.
3. Request removable [JLC rails, tooling holes and fiducials](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order), supported routing and a panel drawing. Keep the finished outline and origins. Check overhang, separation, nearby contacts and J1 wiring with rails removed. Confirm capped filled vias and four 2 oz layers together. Follow [Fabrication.md](Fabrication.md) including the restricted J11 option. No other CAM changes without approval.
4. Assign controlled preheat and joint-fill inspection for 38 THT items and two 01250003H clips. Keep the fuse out. Assign eight [74650074 studs](https://www.we-online.com/components/products/datasheet/74650074.pdf) to through-hole reflow. Verify 1.60–2.00 mm locally, paste volume, thermal profile and joint quality. No wave solder on the studs or silent substitution of 74650074R.
5. Resolve PS2's fifth feature, J1 fit and line assignment, fuse and holder coordination, thermal limits, split-rail faults, pulse ratings and regulator behavior. Confirm assembly ownership and first-article checks separately. No current or power rating is released here.
