# UI-K3 corner support and connector access

The root hardware/CURRENT.tsv pins stage15b at `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks passed for 69 inputs. This mechanical study covers the separate RFQ 03 archive `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`, UI and tab identities in [inputs.sha256](inputs.sha256). The R43 enclosure is a geometry donor only. No PCB, quote or enclosure revision changed.

**Update** — the [E6b and E6c trials](envelope/README.md) found glass and cable clashes outside the original nominal check. Evaluate the wider carrier relief first. The relieved foot requires angular retention.

**Try a screw-retained round foot on a disconnected dummy.** The previous loose rectangular gauge could rotate. A circular flange permits fastening the fourth support to the OLED before bringing the module to the PCB. The four screws hold the feet to the module only. J3 still carries separation force once soldered. E6 remains open for carrier retention, stiffness and physical fit.

## Prototype dimensions and checks

All dimensions are mm. Keep the 22 × 12 opening and U34's four OLED axes. Use four insulating posts Ø4.2 ±0.1, 5.0 ±0.1 overall with M2 × 0.4 through threads. At the window corner only, include a concentric Ø19 ±0.2 flange, 1.6 ±0.1 thick **within** the 5.0 height. Put it flat on the UI face with the narrow end at the OLED. The other three posts are straight. Trial material, thread strength, torque, long-term creep, component clearance and electrical insulation need validation. Do not use the trial on a powered unit.

The following are candidate fabrication and alignment budgets, not measured distributions or supplier guarantees. U34 provides the 5 mm stack, worst 2.1 mm module rear clearance, nominal 1 mm module PCB and trim limit. Other dimensions below are trial allocations.

- With a combined ±0.5 mm XY axis error per direction (including cut location, thermal shift and assembly play), two opposite contact disks of radius **0.49** fit under the flange on actual board material. Their centers lie at (+6.3, −6.3) and (−6.3, +6.3) relative to the post in KiCad coordinates. Both are at least 0.5 back from the window. This places the load axis between supported patches. A straight Ø5 spacer fails the test. Bearing pressure and flange bending are unmeasured.
- The maximum flange leaves 0.40 to the U34 worst rear envelope. The expanded squares for all four feet clear all 164 drill locations, 86 mask openings, 469 silkscreen strokes or fills and 14 front bodies in the pinned CAM and STEP screen. This checks surface geometry only. Verify the Ø4.3 posts fit the actual module rear keep-outs, including off-center screws.
- Try front-installed M2 × 4 screws with length 4.0 ±0.1 under the head, head Ø3.8 maximum and height ≤1.5. For 1.0 ±0.1 PCB thickness, minimum penetration is 2.8 and minimum reserve before protrusion is 1.7. Penetration excludes any thread-quality guarantee. Check head and driver against the glass. Keep four posts coplanar under a flat dummy without pulling them into contact by tightening.
- E6 candidate removes R43's four obsolete OLED bosses. Provide relief over J3 and all four heads recessed **1.5 ±0.1** into the 3 mm carrier plate. At 8.0 nominal plate height from the UI face, 0.1 additional approach, 0.1 insulation and ≤1.5 solder/pin or head protrusion, clearance projects to 1.50. Measure the installed gap, film edge coverage and remaining plate stiffness. Keep J3 trimmed per U34. Do not clamp the glass or use pins to level the board.

## Service sequence

Trial-fit all posts to the dummy before placing it over J3. Check contact at all four feet with witness strips and zero visible bow. Confirm insertion without load on the header, inspect the actual J4 harness throughout its sweep, and check front tool access before placing the carrier. A rear driver through this opening fouled the historical J4 route. Install and remove the soldered display and UI as one unit. Leave the J8 to J9 jumper accessible before attaching the fascia and recheck pin mapping.

For UI J7, the pinned header projection expanded by 0.5 clears all 32 other rear component boxes. A grip extending 2.5 beyond the header projects onto C1, C11, C2, R23, U4 and U5. If its nearest surface stays 2 mm aft of STEP Z0, minimum clearance is just **0.365** to U4/U5 during straight rearward removal. Keep the grip raised, support the PCB and disengage the housing along its axis. This is a tool-envelope limit. Verify the actual plug, latch, tool, strain relief, cable bend and enclosure opening before accepting E3.

## Replay

Run `sh check.sh /Users/bennet/Desktop/temper` from this folder in the original Mac layout. The script pins the measured inputs and reuses only the RFQ 03 fit checker’s CAM readers. Compare with [results.txt](results.txt). The geometry assumes an intact rectangular board around the identified window. Before fit approval, record the actual dimensions including hot and reassembled values, compare with the allocations above and prove retention independently of solder-joint strength.

## Regenerate the E6 geometry

Run `sh check.sh /Users/bennet/Desktop/temper --cad` here with the local build123d 0.11.1 and OCP 7.9.3.1 environment. For editable STEPs, run `/Users/bennet/Desktop/temper/output/temper-airflow-r1/.venv/bin/python -IB /absolute/path/to/candidate.py /Users/bennet/Desktop/temper` in an empty output directory after verification. The corner and straight stud models include tap pilots only. The carrier retains the donor's M3 boss envelopes and omits machining detail. It opens each 8 × 11 corner recess and a 56 × 8 J3 recess into the lens aperture.

The [STEP replay](cad.txt) reimports all three solids and uses the donor display translated 1.5 forward. Its nominal glass has only **0.60 mm** to the carrier aperture. Check lateral alignment and glass dimensions before fitting it. A head guard of Ø5 and a 52 × 4 J3 guard up to 7.7 above the board both come within 1.530 of bare metal at a pocket edge. The 1.50 axial estimate above therefore does **not** bound every oblique, insulated path. Inspect edges, pin solder fillets and the installed film. The flange box clears the historical R43 J4 by just 0.866. Verify the actual harness, fasteners and mounting stack before accepting any of these interfaces. No load, fit or production release follows.
