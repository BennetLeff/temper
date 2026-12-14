# E6b carrier and E6c corner foot trials

Root hardware/CURRENT.tsv identifies stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This study uses only the separate [RFQ 03 UI-K3 trial](../README.md) and [R43 geometry donors](../inputs.sha256). No fabrication or assembly approval.

**Trial one continuous pocket before making a carrier.** Sliding the nominal glass envelope 0.8 mm down in v creates a 7.52 mm³ intersection in the earlier carrier. At the same offset, E6b clears by 1.00 mm. The trial cuts a 94 × 48 mm rounded rectangle, R3, centered at (−35, 64) on the rear face, to w −4.5. This removes the old OLED bosses, leaves a nominal 1.5 mm web where plate stock remains and increases local compliance. Confirm the remaining web stiffness, M3 boss fillets, insulation, lens retention and glass position. A machined part has not been tested.

The [OpenCascade measurements](measurements.txt) report minimum separation in mm and overlap in mm³ after the first line, which gives carrier validity, solid count and volume. Each trial uses the same display position and challenge envelopes. The following are assumed budgets, without supplier tolerance or reliability claims.

| Simultaneous envelope relative to the plate | Earlier carrier | E6b |
|---|---:|---:|
| Glass at (−35, 63.4), enlarged 1 mm on each side to 91 × 31.6, w −8.5…−4.9 | Interference | 0.400 |
| J3 trimmed field 53 × 5 at (−35, 83.5), w −8.5…−6.1 | 1.005 | 1.600 |
| Four head guards Ø5.8 at U34 axes, same w range as J3 | 1.105 | 1.600 |

The front limits combine U34's maximum glass height or the previous 7.7 mm trimmed stack, 0.1 mm plate approach and 0.1 mm shallow pocket. A 0.1 mm film would leave 1.5 at J3 if smooth and correctly placed. Inspect wrinkles and edges. These axis-aligned guards only cover shifts, tilt and growth that stay inside the stated volumes. The glass donor is a simplified envelope.

**J4 remains the tighter check.** At 0.5 mm additional loom approach toward the flange, the previous 20.2 × 20.2 × 1.7 flange guard still clears the historical loom by 0.366 mm. At 1 mm approach even the exact nominal foot intersects by 0.378 mm³. Measure and restrain the actual harness through flex and servicing before accepting that foot. This result tests the local interface alone and cannot validate the full moved route. E6b leaves the foot and the 22 × 12 opening unchanged.

## E6c needs positive orientation control

The J4 cable here is the **UI harness in the old enclosure model**. The [incompatible power-to-controller J4](../../interface/README.md) is a different interface.

A second trial cuts a flat-bottom channel along u through the underside of the Ø19 flange. The nominal width is 10.2 mm and the depth is 0.6 mm. The two support regions on either side stay at their original height. The reimported STEP is a single valid solid. The screw pilot remains simplified. A plain screw does not guarantee orientation.

| Test against the R43 cable | Minimum gap, mm | Intersection, mm³ |
|---|---:|---:|
| Original corner, 1 mm approach | 0 | 0.378268 |
| E6c centered, 1 mm approach | 0.465970 | 0 |
| E6c rotated 45°, 1 mm approach | 0 | 0.378268 |
| E6c centered, 1.6 mm approach | 0 | 0.378268 |
| E6c swept negative-v support guard | 4.192184 | 0 |
| E6c swept positive-v support guard | 0.931444 | 0 |
| E6c swept web guard | 0.365970 | 0 |

For the sweep, allow each channel edge to lie 5.0–5.2 mm from the axis, depth 0.5–0.7, flange thickness 1.5–1.7, radius 9.4–9.6, combined XY error ±0.5 per axis, angular error ±2° and total axial approach 0–1 mm. At radius 9.6 the angular error moves any point by less than 0.336 mm. The three boxes in [guard.py](guard.py) enclose all material in this range relative to the cable. They extend ±10.1 around the axis in plan and up to 5.1 axially. The full-height supports begin outside ±4.16 in v and extend down to −1. The web extends down to −0.5. This covers continuous translation within the budget. It excludes tilt and cable deformation outside that envelope.

The remaining web is at least 0.8 mm. The two earlier 0.49 mm bearing disks stay under the supports because 6.3 − 0.49 − 0.336 exceeds 5.2. The earlier registration allowance still applies to the board window. This only checks geometry. Verify angular retention, thread engagement, web deflection and load distribution on a disconnected dummy. Reject this option if the orientation cannot be maintained. No production part changed.

Run `sh replay.sh /Users/bennet/Desktop/temper` here. The script rechecks root identity and old CAD, builds and reopens the new STEP, compares all three studies, checks the collision controls and rejects four deliberately corrupted clearances. To keep the STEP, run the [earlier generator](../candidate.py) then [guard.py](guard.py) with the same interpreter, root argument and empty working directory.
