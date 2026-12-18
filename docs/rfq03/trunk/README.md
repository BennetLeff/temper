# R8 sensor cable trial · 15 December 2026

**Carry the straight-jacket layout into a disconnected fit study. Keep manufacture on hold.** This is the [U61](../integration/README.md) and R8-VIA study in the R43 enclosure. The selected stage15b board still puts 15 V on the R8 logic feedback contact at J4.1. Keep that pair disconnected. The original order, boards, cartridge CAD and enclosure remain unchanged.

![Plan and header measurements](route.svg)

## U83 · Move the inline connector

Sensor-r3 CAD I5 reserves 11 × 10 × 10 mm at (135, 285, 62). Even that envelope leaves only 6 mm to the inlet EMI module. The [Molex 43025 drawing](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/430/43025/430250600_sd.pdf) shows a 24.77 mm mated length. The [43020-0600 plug](https://www.molex.com/content/dam/molex/molex-dot-com/products/automated/en-us/salesdrawingpdf/430/43020/430200600_sd.pdf) also has panel features. At the old center a 28 × 18 × 14 mm trial box reaches the second post and leaves 2 mm to the EMI module.

Turn the connector along Y and test it at (173, 225, 67). Its 18 × 28 × 14 mm reservation leaves 1.73 mm to the wrapper and 17.36 mm to the nearest power-class object. The bed stands on the Y235 bracket. Keep a 12 mm transition at the pigtail end and a 20 mm transition at the jacket end. Verify the latch, strain relief, full widths, fastening and access with real mates. This moves the connector away from the former temperature assumption. The old intake-air estimate cannot establish temperature here.

| Path | Diameter in mm | Length in mm | Minimum centerline radius in mm | Closest power-class object in mm |
|---|---:|---:|---:|---:|
| Pigtail from the relief outlet | 4.5 | 403.56 | 14 | 12.75 to inlet module |
| Straight jacket at X173 and Z67 | 5.969 | 67.00 | Straight | 23.02 to power components |
| J3 branch | 3.6 | 49.50 | 11 | 10.72 to PCB |
| J12 branch with separate drain | 3.2 | 95.42 | 11 | 10.55 to PCB |

[Alpha Wire 55493](https://www.alphawire.com/products/cable/xtra-guard-performance-cable/xtra-guard-5/55493) lists 0.235 inch maximum OD and 10 diameters for bends. Keep the intact jacket straight from Y191 to Y124 above the old notches. The 24 mm breakout ends at Y100, leaving the two branch axes 6 mm apart. The closest branch surfaces are 2.6 mm apart. Preserve the [six cavities and drain](../harness/contacts.tsv). No drain through the inline. Protect the drain separately at J12.3. Validate actual conductor spacing, twisting and the unshielded lengths at the transitions. The listed 150 °C AWM rating still needs reconciliation with R7.1. The transition envelopes and branch sizes are assumptions. These lengths exclude terminations and are unsuitable for cutting wire.

## U84 · Provide slack and replace the guides

- The [direct route](layout.json) between the same endpoints uses 231.21 mm. The return loop adds 172.35 mm against the approximately 150 mm requested in CAD I5. The first straight segment starts at the downward-facing Z68 relief outlet. The old straight stub ending at Z62.3 would occupy the first bend.
- Reuse the two post axes at (60, 281) and (120, 281). Reserve new split blocks with 5.2 mm bores at Z67 and a 6.8 mm saddle at Y165.5. Radial space is 0.35 mm and 0.416 mm respectively. The existing PE route and all three lane brackets remain in the collision checks. The revised blocks use the former fan space because R43 routes the blower lead on the left.
- The first keeper slot at the loop gave 0.436 mm clearance. Moving its front wall from Y356 to Y354 leaves 1.75 mm. Reserve the new foot at (2, 357) on the chassis. The model contains support volumes and through-bores. Splits, fasteners, web strength, base attachment, cable abrasion, conductive hardware and restraint forces remain open.
- At 13 positions from 0 to 12 mm of assumed plug travel, the pigtail end moves toward positive Y and the apex translates half as far. Both straight legs lengthen, preserving the analytic length to within 0.000001 mm. The last position leaves just 4 mm straight beyond the tail transition. Swept boxes around the moving inline, tail and loop apex stay at least 11.91 mm from power-class bodies. The plug halves are represented by a common envelope. The calculation assumes sliding through the guides. It cannot show latch release, friction, bend life, cover removal or that the whole loop can be paid out through the installed restraints.

[NASA](https://nepp.nasa.gov/npsl/wire/22759/22759_12.htm) and [the wire catalog](https://media.iewc.com/PublicAssets/SpecificationSheets/M22759-Catalog-Pages.pdf) give a maximum finished single-wire OD of 0.040 inch for M22759/12-26. A hexagon of six parallel 1.016 mm wires occupies 3.048 mm. Reserving a rotating circle around each pair and packing three such circles gives 4.378 mm. These are alternative idealizations. Pitch, lay, sleeve and assembly affect fit. **Confirm the actual bundle through the 3.4 mm relief.** The larger envelope starts outside the cartridge. Verify bend behavior at the bonded outlet and recalculate that interface if it changes.

## U85 · Check the longer lead against the R8 circuit

The sensor-r3 quote list allows about 180 mm of pigtail and its PCB calculation uses 150 mm. Both are shorter than even the direct path above. A 450 mm pigtail and 200 mm controller lead are illustrative J3 sensitivity inputs. They allow extra length over the 404 mm path and approximately 161 mm from inline to J3 including the transitions. Reusing the old 600 mm controller assumption gives a longer stress case.

[Thirty ngspice cases](leads.tsv) reuse the [R8 circuit](../signals/oracle.cir) at six ideal Pt100 temperatures from 0 to 250 °C with all four lead resistances equal. The sensor model supplies the 20 mm manganin section, 20 mΩ contact term and 20 °C copper assumptions. The last case substitutes 42.2 and 26 Ω per 1,000 ft from the wire catalog and Alpha respectively. The reference uses 1.8 Ω per conductor.

| Case | Ω per lead | Largest absolute shift in ideal ADC counts | Largest change in nominal U10 differential |
|---|---:|---:|---:|
| 450 + 200 mm | 1.80806 | 0.0162 | 7.78 µV |
| 450 + 600 mm with catalog DCR | 1.84440 | 0.0892 | 42.85 µV |

A small DC change does not qualify the length. Recheck induced noise, loop area, shield coverage, unequal leads, temperature gradients, connector leakage, contact aging and dynamic behavior. The [prior fault study](../signals/README.md) still applies. No firmware threshold or part changed.

## U86 · Separate header fit from copper spacing

The [3D results](trial.tsv) reproduce the original connector-box concerns. The two provisional plug boxes have only 7.125 mm to the power PCB. Actual fixed header STEP bodies give 7.076 mm at J3, J10, J12 and J15, 7.174 mm at J9 and 7.955 mm at J14. **All six are short of the project's 8 mm whole-board screen.** These are physical body distances. The board slab includes dielectric and internal low-voltage regions.

The [copper comparison](projection.tsv) projects the two KiCad boards into common XY. World coordinates are (x − 58, 110 − y) for R8 and (x − 141, 236 − y) for U61. The scope is the header side at X ≥ 0. Both features are clipped to that side. Do not extend the result to the left side or the rest of the assembly.

| Compared features | Minimum plan distance in mm |
|---|---:|
| R8 ground pour to the U61 internal v3v3 and selv_gnd planes | 7.1005 |
| Outer copper on both boards, R8 ground to J6.1 PE | 10.7005 |
| R8 copper to line_zc_raw | 18.1755 |
| R8 copper to J11 blw_lr and n_filt pads | 19.9005 |
| J3 and J12 pad outlines to U61 copper, nearest FID2 | 22.5284 and 21.5827 |

KiCad 10.0.4 rebuilt 15 R8 and 48 U61 zone layers from empty. Polygon XOR found no change. Both boards had zero opens. The [export](copper.py) includes pads, vias, tracks, fiducials and filled pours. It skips unplated holes with no annulus. It uses outer polygon approximations with a 1 µm error setting and ignores holes within pours. The [distance calculation](projection.rs) uses line segments. It reports pairs under 20 mm, extended to 30 mm for J3, J12 and J15 pads. The Y limits follow from the R8 edge at 90 and U61 edge at 96. Outer copper may be masked. The calculation omits Z, solder, pins, components, hardware, creepage paths and motion. Keep the slab screen and all [previous holds](../coverage/README.md).

## U87 · Distinguish plugs from fixed headers

The conservative full-height J3 box came within 0.875 mm of C43. The [separate fit test](plugs.tsv) uses [JST XH](https://www.jst-mfg.com/product/pdf/eng/eXH.pdf) widths 9.8, 12.3 and 14.8 mm, 5.7 mm depth, a 7.75 mm height allowance including the 0.25 mm detail and 9.8 mm mated height. Center the box on the fixed header in plan and use the actual R8 slab thickness of 1.51 mm. Sweep vertically 30 mm against the other 342 R8 component boxes. This local test excludes the harness, access tools, enclosure and the mating header itself.

| R8 fit | Nominal gap in mm | Gap after increasing the plug envelope by 0.5 mm per face | Extra envelope per face before crossing 1 mm |
|---|---:|---:|---:|
| J3 plug to C43 and C44 | 1.503 | 0.802 | 0.358 mm |
| J12 plug to U36 | 1.641 | 0.934 | 0.447 mm |

The expansion is a sensitivity test. The fixed J3 body already leaves just 0.924 mm to both capacitors. Inspect the true mated datum, placement variation, solder and removal access. The 1 mm screen flags a review item. No collision or electrical short was demonstrated.

## Replay

In the integration checkout with the original Mac inputs and [CAD environment](../connectors/README.md), run the following commands.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/trunk/check.sh "$root"
sh docs/rfq03/trunk/check.sh "$root" --full
```

Both runs regenerate copper, the DC sweep, local header fit and the drawing. The first checks saved 3D results. The second rebuilds the [harness assembly](../harness/README.md) and all 146 measurements in a temporary directory. The [CAD adapter](measure.py) replaces the old pan lead, four-wire stub and two-post group, leaving 553 surrounding objects including all 33 power-class objects. It uses exact lines and circular arcs with cable radii subtracted from solid distances. The three previous J9, J14 and J15 paths use their recorded polylines. The 207 pair checks include 14 intended joins and three bores. Nothing is installed. External drawings were reviewed on 15 December 2026 and are linked above. The replay pins local inputs only.
