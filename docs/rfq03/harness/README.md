# R8 harness review · 15 December 2026

**Keep manufacture and connection on hold.** The original hardware manifest selects stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The 69 baseline inputs matched. Its J4 pin 1 supplies 15 V where the R8-VIA controller expects logic feedback. Keep them disconnected. The following assembly uses the separate [U61 study](../integration/README.md) and [U69–U74 cable and guide changes](../connectors/README.md). The original boards, RFQ 03, R43 and released drawings are unchanged.

![Plan view of the four cable studies](routes.svg)

## U79 · Trace contacts by function

The [25 contact rows](contacts.tsv) use KiCad pad positions in the R43 world frame. In plan view X increases to the right. J9 pin 1 is at X 47.25 mm and pin 4 at X 39.75 mm. That is the opposite physical order to J3. The R8 quote sheet covers 23 of these contacts. The two J14 pads come directly from the R8 board.

The later sensor-r3 D8 decision and change request §4 override the earlier handoff pairing. They agree on a separate sense pair, force pair and NTC pair. The [reader](contacts.py) extracts the cavity assignments from the request. The [independent comparison](verify.rs) checks them against board nets.

| Inline cavity | Pair | R8 destination | Role |
|---|---|---|---|
| 1 | B | J3.1 | Pan force + |
| 2 | A | J3.2 | Pan sense + |
| 3 | C | J12.1 | Rim sensor |
| 4 | B | J3.4 | Pan force − |
| 5 | A | J3.3 | Pan sense − |
| 6 | C | J12.2 | Rim return |
| No cavity | Separate drain | J12.3 | Foil drain at controller only |

Three pairs share header part numbers. J1 and J2 serve coil and sink, J3 and J9 serve pan and food, and J10 and J12 serve blower and rim sensor. Require separate lead identification at both ends. A net-only check cannot distinguish J12.2 from J12.3 or J15.1 from J15.5. The two J15 ground pads do not establish how the fan end terminates. The word “open” in the cavity column means no far-end assignment in this study.

The regression rejects all 178 nonidentity permutations within individual rows of contacts, 719 nonidentity orders at the six-way inline connector, three complete plug exchanges, omissions, duplicate records and six geometry changes. A deliberate permutation of a recorded map can be detected. Actual assembly still needs a separate continuity record with conductor identification before common returns are bonded.

## U80 · Food probe and wall port

[Binder 76 4332 0011 00004-0500](https://www.binder-usa.com/us-en/products/automation-technology/m12-a/76-4332-0011-00004-0500-m12-female-panel-mount-connector-contacts-4-unshielded-single-wires-ip67-ul-m16x15) specifies four 0.5 m white, PVC-insulated AWG 24 leads, each 1.5 mm in diameter. The R43 harness list describes a 2.3 mm PUR cable. Even a tightly packed square of four undeformed wires needs a circular bore of 1.5 × (1 + √2) = 3.621 mm, before sleeving or tolerance. The model's two 2.9 mm bores fail.

- With a 4.0 mm trial bundle the direct extension overlaps the sink-sensor lead by 1.732 mm in the swept model. The detour is 291.35 mm long. Its gap to that lead is 1.448 mm, and the gap to the supply case is 1.709 mm. The last segment enters the receptacle allocation. The actual exit direction and strain relief remain unknown.
- At X −75 and −135 the proposed clip uses a 4.6 mm bore on the original axis and a 1 mm taller block. The radial allowance is 0.30 mm. Both blocks stay 1.952 mm from the nearest modeled object. The original clips each overlap the trial by 0.55 mm. Verify actual bundle diameter, sleeve, restraint, insertion and cover travel. These are trial envelopes only.
- Binder lists a PA housing and unshielded construction. The C51 statement about a chassis bond at the wall needs an independently defined conductive path. Verify the physical receptacle, sealing and probe contact assignment. Do not assign the four white leads by color.

## U81 · Reject the historical sensor cable reservation

The sensor-r3 request specifies [Alpha Wire 55493](https://www.alphawire.com/products/cable/xtra-guard-performance-cable/xtra-guard-5/55493). The maker lists a 0.222 inch nominal jacket, 0.235 inch maximum and a bend radius of ten cable diameters. The listed operating range reaches 200 °C. The separate UL AWM 20229 rating is 150 °C. Resolve the R7.1 requirement with the actual installation temperature and applicable rating. Manufacturer pages reviewed 15 December 2026.

| Fixed R43 path | Nominal jacket | Maximum jacket |
|---|---:|---:|
| Outside diameter | 5.6388 mm | 5.9690 mm |
| Required radius at that diameter | 56.388 mm | 59.690 mm |
| Smallest achieved radius with unchanged waypoints | 7.355 mm | 7.355 mm |
| Radial interference at each of three lane brackets | 1.369 mm | 1.535 mm |
| Radial interference in the two-post group | 1.469 mm | 1.635 mm |

At the last crossing post the block ends at X 125. A planar quarter-circle starting there and turning into the X 172 lane has only 47 mm of radius available. Keeping that lane would require the straight exit no farther right than X 112.31 at maximum diameter, before allowance. A change to the holes alone cannot make this turn fit. The straight lead-ins, vertical change, fan, protective earth, coax and crossing must be checked again with a new trunk route and support locations.

The proposed three-conductor J12 breakout is 39.42 mm to a sampled point on the old J3 trunk. It includes space for the separate drain and clears the blower lead by 2.245 mm under a 3 mm bundle assumption. The branch point must move with the redesigned trunk. The old 450 mm cut and the modeled branch length are unsuitable as order dimensions.

## U82 · Bay sensor, fan exit and ties

| Trial | Result | What could change it |
|---|---|---|
| J14, 3 mm bundle | 339.07 mm to the provisional bead at (−95, 200, 55). Nearest classified clearance 8.923 mm. | At Z54 the modeled gap falls to 7.980 mm. At Z60 the entire path has 9.729 mm. Confirm bead size, thermal location, mounting and deflection. The higher point has no thermal validation. |
| J15, 3 mm bundle | 32.60 mm of vertical exit up to Z67. Nearest classified gap 10.653 mm. | No fan selection, placement, wire profile, harness length or downstream clearance follows. |
| Local restraint | A trial tie 1.8 mm above each plug exit leaves 8.853 mm at J14 and 9.959 mm at J15 after subtracting free length and 1.5 mm cable radius. | An extra 2 mm of free conductor reduces those bounds to 6.853 and 7.959 mm. Confirm the released terminal length, tie head, actual anchor position, slack and retention. |

The barrier trial checks four additional 1.6 × 3.2 mm slots in a disposable solid. The minimum J14 edge web is 1.8 mm. J13's two slots are still open. The reach screen credits no barrier material. New openings may affect the earlier J13 path-around-barrier calculation. That result must be re-established before adopting the slots. The original barrier is unchanged.

## What the checks cover

The [measurements](measurements.tsv) preserve the endpoints, scope and limiting object names. [Paths](paths.json) holds the four sets of waypoints and sampled centerlines. The [overlay](scene.py) rebuilds the [registered geometry](../coverage/README.md), removes two obsolete leads and retains 344 R8 shapes and 212 donor objects. The [survey](survey.py) measures the sampled polylines against STEP solids after bounding-box pruning. It subtracts the trial radii, checks all six new lead pairs, and uses the R43 rule of three diameters for provisional bends. A negative distance means a swept envelope reaches into the allocation. The M12 exit and J12 branch intentionally join their parent objects. Fit at those interfaces remains open.

The 8 mm project screen uses the 33 objects classified HOT by the revised PS3 study, including the entire power PCB slab. The supply case is checked separately for physical fit. The provisional plug bodies come within 7.125 mm of that slab at J9, J12 and J15 and 7.750 mm at J14. These distances are to a board edge and housing bounds. Actual conductive surfaces, insulation, keying, thermal expansion, sag, service motion and electrical qualification remain open. Keep all four original [coverage holds](../coverage/coverage.html).

### Reproduce locally

Run from the integration worktree with the original Mac inputs and the [CAD environment](../connectors/README.md). The quick check re-reads KiCad and sensor sources and tests the saved geometry. The full check rebuilds the assembly, R8 export and all 79 measurements on disposable copies.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/harness/check.sh "$root"
sh docs/rfq03/harness/check.sh "$root" --full
```

[Input hashes](inputs.sha256) identify the additional local documents. [Result hashes](results.sha256) pin code and measured data. External product pages are documented above and are not fetched by the replay.
