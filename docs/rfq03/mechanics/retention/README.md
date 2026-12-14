# E6d and E6e · Capture the corner support around the second post

Root `hardware/CURRENT.tsv` identifies native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks verified 69 inputs. This separate study uses the [UI-K3 unit and R43 model inputs](../inputs.sha256) and RFQ 03 archive `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c`. The historical cable here is a geometric obstacle. The [stage15b electrical block](../../interface/README.md) is unchanged.

## Preferred fit trial · E6e

[Download the E6e corner STEP](corner-e6e.step) for a disconnected dummy. It is a single insulating support with a pilot hole. The other post is separate. The file has no modeled threads or material qualification. The [clearance checks](wide.txt) use the reopened deliverable. Both solid differences from the regenerated part give zero volume to nine decimal places.

Widen the opening from 4.55 to **4.75 ±0.05 mm** and the outer width to **7.80 ±0.10 mm**. Keep the rounded ends concentric and space their centers 1.60 ±0.10 mm apart. The nominal slot length is 6.35 mm. Use the same position, registration, height, post diameter, pitch and squareness assumptions as E6d below. Keep the flange at the lower hole.

| Modeled constraint | E6d | E6e |
|---|---:|---:|
| Aligned minimum insertion clearance | 0.050 mm | 0.150 mm |
| Upper bound on angular error, rounded up | 2.245° | 2.398° |
| Radius of enclosing eye region including registration | 6.40 mm | 6.50 mm |
| Minimum modeled eye wall with allowance | 1.35 mm | 1.35 mm |
| Nominal eye clearance to post | 0.175 mm | 0.275 mm |
| Cable gap over the 1 mm approach, rounded | 0.366 mm | 0.366 mm |

The tradeoff is more angular play. The [wider trial](wide-results.txt) stays inside the existing ±2.5° and 6.50 mm screens. It uses the full eye envelope. Do not add further size or alignment tolerance without rechecking. With the smallest modeled opening and largest post, both extreme pitch offsets clear by 0.15 mm. A 0.21 mm lateral error at one extreme interferes. With a fixed nominal post, 0.4° of rotation still clears by 0.0097 mm and 0.5° collides. Those last angles keep the two post axes fixed and do not include the frame registration or channel squareness allowances.

Run the same check below for both options. Append `e6e` after the root argument to `key.py` to regenerate the wider model. The disconnected trial should check that both posts seat without binding, measure cable motion and confirm the rib stays engaged under load. The eye controls orientation while engaged. It does not secure the display to the UI board.

## Earlier fit trial · E6d

**Try the captured support on a disconnected display dummy.** The [E6c channel](../envelope/README.md) cleared the cable when aligned, but rotating its single screw mount 45° restored the collision. E6d adds an integral rib with a closed oblong eye to the insulating lower-left foot. The existing upper-left post passes through the eye and limits rotation in either direction. The upper post still rests directly on the UI board. No extra fastener or board change.

### Geometry and assembly

All dimensions are mm. Use the [original 5 mm stack](../README.md). In the local frame the lower-left OLED axis is (0, 0), the upper-left is (0, 38), and positive height points from the UI towards the OLED. In KiCad those axes are (49.4, 71) and (49.4, 33). Keep the flange at the **lower** hole over the cable opening. The reversed assembly would put an unsupported straight foot there.

- Retain the E6c flange, channel, Ø4.2 posts and screw pilots. The eye and 4 mm wide rib sit between 0.6 and 1.6 above the UI surface. Allow ±0.1 per height. The minimum web is 0.8. The 2.1 rear envelope in U34 leaves 0.4 above the rib. Check bow and solder mask relief independently.
- Center the eye 38 from the lower axis. Use concentric rounded slots with 1.70 between arc centers. The outside width is 7.60 and the opening width is 4.55, giving a nominal opening length of 6.25. Allocate ±0.05 opening width, ±0.05 half distance between arc centers, ±0.05 side position, ±0.10 longitudinal position, 3.75–3.85 outer end radius and ≤0.25° channel squareness error relative to the eye axis. Keep rib material inside the swept outline below.
- Slip the independent straight post through the eye first. Check that both shoulders seat flat under the dummy and both pilots align without side load. Retain each post on the dummy using its own screw. Inspect from the side to verify engagement through the eye. If the upper post sits outside the loop the antirotation constraint is lost. Reject binding, bow, post lift or a loose screw. Verify all four feet on the UI template and inspect the moving cable.

The [Newhaven rev. 7 drawing, p. 4](https://newhavendisplay.com/content/specs/NHD-3.12-25664UCW2.pdf#page=4) has a [pinned local copy](drawing.sha256). It gives a 38.00 pitch, Ø2.5 holes and a ±0.3 general linear tolerance. Conservatively applying that tolerance to the hole diameter leaves only 0.20 combined pitch accommodation for two Ø2 shanks at minimum bore. A rigid two-thread part at nominal pitch could bind at 0.30 mismatch. The eye allows the two posts to follow the two holes independently.

### Tested bounds

The following are proposed inspection limits. They include registration, assembly play, temperature and any deformation, all combined. They are unmeasured. Exceeding any limit invalidates the result.

| Rigid-body or envelope test | Result |
|---|---|
| Assembled center distance 37.35–38.65. During insertion align the slot axis to the line between posts. | The maximum longitudinal error including eye location is 0.75 inside a minimum straight half-run of 0.80. A Ø4.30 post in a 4.50 opening with 0.05 lateral error leaves **0.05 side clearance**. |
| Each post registered within ±0.5 per axis to the UI and cable. Both posts parallel and engaged through the eye thickness. | The centerline turns by at most asin(1/37.35). A further asin(0.30/37.35) covers slot play and location. With channel squareness the total is below **2.245°**. |
| Recheck E6c using ±2.5°, with its original axial and flange tolerances. | Rotation moves material by less than 0.419 at radius 9.6. Both 0.49 radius bearing disks remain supported, with 0.191 inward margin to the channel. |
| Entire 0–1 approach towards the historical R43 cable, enclosing all translations and angles above. | Wing guards stop 4.08 from the nominal centerline. Minimum gaps are 0.869 and 4.127 for the wings, 0.427 for the rib and eye, and **0.366 for the web** (rounded). |
| UI-K3 quoted front CAM and bodies | Eye reach including registration ≤6.4. A rectangle expanded 6.5 around the full line between posts clears the nearest NPTH and mask by ≥0.80. The original flange guard also clears. |

The [reopened STEP](key.txt) had one valid solid and retained the complete E6c corner. Nominal post clearance was 0.175 across the pitch range. With the second post fixed at its nominal location, a 0.2° turn left 0.042 mm and a 0.3° turn hit the slot wall. Deliberately offsetting the post 0.40 sideways or 1.25 along the slot gave interference. The old 45° uncaptured error and 1.6 approach each reproduced 0.378 mm³ cable overlap. The [Rust checks](accept.rs) reject a too-narrow slot, too much play or registration error, and four altered CAD measurements in the [replay](check.sh).

Run `sh docs/rfq03/mechanics/retention/check.sh /Users/bennet/Desktop/temper` from the integration checkout. To keep the trial STEP, run [candidate.py](../candidate.py), [guard.py](../envelope/guard.py) and [key.py](key.py) in that order from an empty folder, with the same interpreter and root argument used by the replay. See [results.txt](results.txt).

Physical fit, material choice, screw retention, harness motion and rib stiffness remain open. The model has no threads, stress analysis or creep result. The eye controls orientation only while captured and within the stated limits. It cannot retain the entire display to the UI independently of J3. No manufacturing or powered-use approval.
