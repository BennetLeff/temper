# R43 fit and low-B PWM placement · U825–U831

20 December 2026 · Offline geometry study. Keep stage15b and R8-VIA disconnected. Hold orders, fabrication and powered testing.

| Identity | PCB SHA-256 |
| --- | --- |
| Root hardware/CURRENT.tsv · native-21 stage15b | `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` |
| [RFQ 03 R8-VIA](../interface/inputs.sha256) | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| [U824 archive](../unified/copper.sha256) at 9e9db875fe396fd2782bc7f766ff93f509410141 | `7f9425add3b6c6b1dba2b584e21715c262d763a94fbb18f88547e2258090e9a2` |
| [Bench placement trial](trial.sha256) | `7e75d01cecca753234d775d1d081569c81ecbbbffb6d475588a94baccc117a60` |

**Reject the filled cutout for the R43 assembly.** Keep the [KiCad trial](Temper-PWM-Placement-Study.zip) separate for bench development. A specific bench chassis and harness envelope have yet to be verified. The original stage15b J4.1 supplies 15 V to a position where R8-VIA expects logic. The original quote, study archive, baseline and their DRC records are unchanged.

![Mechanical interference and before and after PWM routing](bay.svg)

## U825 · Identify what occupies the cutout

[Inputs](inputs.sha256) pin the historical R43 catalog, J13 barrier, blower and RFQ model reader. The [registration check](fit.rs) places **fresh U824 and R8-VIA exports** using R43's seven power standoffs and six controller supports. The historical power and controller solids are excluded. From KiCad XY in mm, power maps to (x − 141, 236 − y) at Z 26, controller to (x − 58, 110 − y) at Z 23. The exported PCB substrate thicknesses are 1.493 and 1.510 mm. Copper, solder and hardware would change the stack.

The recovered area at board X 91–290, Y 140–190 maps to world X −50–149, Y 46–96. It overlaps the controller's rectangular projection by **187 × 44 mm**. [OpenCascade intersections](fit.tsv) distinguish these XY overlaps from physical collisions. All 343 placed controller models enter the bounding-box filter. The table reports exact solid checks for the surviving pairs, including simplified component envelopes.

| Test | Original mounts | Controller 2.5 mm forward |
| --- | ---: | ---: |
| Controller component models intersecting the power substrate | 54 | 53 |
| Of these, connector models | 11 | 11 |
| Controller J13 intersecting the power substrate | 103.372 mm³ | 103.372 mm³ |
| R43 barrier intersecting the power substrate | 150.494 mm³ | 150.494 mm³ |
| U70 against controller substrate | 0.286 mm³ overlap | 0.119 mm gap |
| U70 against controller R36 | 0.122 mm³ overlap | 1.409 mm gap |

U70's [vertical module](https://www.murata.com/-/media/webrenewal/products/power/datasheet/oki-78sr.ashx?cvid=20200224052008000000&la=en-us) is nominally 16.5 mm high. Its installed library model spans Z 24.301–44.133 mm. Its leads intrude below the power board. Shortening the module alone cannot clear the barrier or the controller headers. The barrier is fixed to the floor. As a negative control, shifting only the barrier by +60 mm in Z gives 37.507 mm of separation. The blower body is 64 mm from the board. Ducting, harnesses, tool access, airflow, flex, tolerance and hot fit remain open.

**For the product, reserve the former cutout again** unless the controller, barrier and harness mounts are redesigned together. The [footprint census](screen.txt) counts 81 boxes wholly in the added area plus four crossing the edge, including a small PS1 courtyard incursion. Evaluate relocating the field and observation circuitry as an isolated assembly before committing product copper. A physical split would require a new isolation and fault-path review. The PWM moves below are outside this cutout.

## U826 · Reserve physical connectors before routing

J1 in the archive is [Phoenix 1711725](https://www.phoenixcontact.com/en-ca/products/printed-circuit-board-terminal-mkds-3-2-508-1711725), MKDS 3/2, 5.08 mm pitch, 24 A nominal. [1714971](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-5-2-95-1714971?type=pdf) is a different 32 A nominal part. Revisit the entry separately against the actual duty and fuse coordination. The [Würth 74650074](https://www.we-online.com/components/products/datasheet/74650074.pdf) is a four-pin M4 threaded terminal. Its 50 A figure at 20 °C depends on PCB, cable and lug. The drawing gives 1.2 N·m. Verify the resulting joint, heat rise, lug swing, ring insulation, strain relief, board support under tightening and fault rating.

**The proposed terminals cannot replace TP38–47 in place.** Centering J7's 10.13 mm box on TP38 overlaps BR1's box by 1.190 mm. The following [independent footprint trial](lands.txt) removes the ten reservation boxes only in memory. Coordinates are footprint origins, zero rotation, in mm. Positive box clearance only establishes a site to investigate.

| Function | KiCad pattern | Trial X, Y | Closest box | Remaining board edge |
| --- | --- | --- | --- | ---: |
| K2.2 to BR1.2 | 74650074 | 91.7, 15 | BR1, 2.810 | 9.935 |
| L_FILT to K1.1 | 74650074 | 106, 18 | J7, 2.870 | 12.935 |
| Field and mirrors | JST B8B-XH-A | 154, 185 | D18, 0.850 | 1.075 |
| Sequencer space only | [Molex 43045-1212](https://www.molex.com/en-us/products/part-detail/0430451212) | 97, 181.5 | R178, 2.390 | 1.665 |

With the old fills fixed, six of eight projected Ø3.2 mm AC lands overlap other-net copper. The other two approach RECT_P at 0.730 mm. Recut pours and retest both bridge polarities, the neutral corridor, high-current necks and isolation after refill. This is an obstruction test before repour. No pad, schematic, BOM or routing in the trial substitutes these connectors. The two header sites lie inside the failed R43 bay.

Preserve [the harness topology](../unified/harness.tsv) with K1.2–K2.1 external. Keep field and logic returns separate. Verify polarization against every adjacent mate, latch access, wire exit and misplug consequences. The logic reservation has no released pinout. WINDOW, HOLD_A/B and FIRE_A/B lack drivers. Define defaults, observation buffers, cable-open response, power-loss lockout, unpowered backfeed and independent stop proof before combining commands with status. [Schneider](https://www.se.com/au/en/faqs/FA108258/) calls for TeSys D derating above 3,000 m. A 5,000 m supply cannot qualify both contactors or the assembly.

## U827–U829 · Measure and shorten the PWM paths

[U824 added lengths](../unified/added.tsv) count branches and omit the inherited run from the 140 mm seam to the driver. The [path check](paths.rs) follows both outer layers, including inherited copper, from J4 to the qualifier input and then its output to the actual U1/U2 input. It uses segment endpoints, exact T junctions and a 0.070711 mm snap allowance for the router's 0.1 mm grid. These are centerline estimates. They exclude the IC internals, barrel lengths and propagation delay. No dead-time or noise margin follows.

| Channel | U824 mm / vias | [Trial mm / vias](paths.tsv) |
| --- | ---: | ---: |
| J4.5 → U62 → U1.1 | 161.54 / 3 | 161.97 / 3 |
| J4.6 → U63 → U1.2 | 147.43 / 5 | 146.04 / 7 |
| J4.7 → U64 → U2.1 | 164.89 / 10 | 164.89 / 10 |
| J4.8 → U65 → U2.2 | 351.70 / 26 | 147.82 / 7 |

The [placement patch](placement.patch) moves U65 to (39, 147.5), C175 to (39.25, 144.4) and R158 to (51, 163.5). The router and electrical sources stay unchanged. An earlier test at U65 (46, 146) gave zero opens while its V3V3 pad overlapped LINE_ZC_RAW. The planar check rejected it. Do not select a run by ratsnest count alone.

The retained [added routes](added.tsv) reduce PWM_LB plus G_LB from 281.42 mm / 28 vias to 80.39 mm / 9 vias. ALLOW falls to 88.56 mm. DIS A/B still use 141.07 and 169.72 mm of added copper, and DIS B rises from 9 to 11 vias. START_OK grows from 149.93 to 163.87 mm. Review the new routes together before adopting any.

[Ground projection](return.tsv) clips all PWM centerlines, including branches, against saved In2 SELV_GND. Low-B length outside the ground fill falls from 32.034 to 12.740 mm. Low-A increases from 17.069 to 19.115 mm. This includes via antipads. In1 carries V3V3 next to F.Cu. Review reference transitions and nearby return paths, gate logic delay and startup over operating corners. The [switching-loop method](https://ocw.mit.edu/courses/6-622-power-electronics-spring-2023/mit6_622_s23_lec382.pdf) motivates checking trace and return together.

[Replay results](results.txt) show zero reload opens, unchanged 1,426 circuit terminals, 1,461 rejected pin mutations, 11,010 screened polygons and zero flags under the limited unified screen. The separate PS2 screen still has 16 review rows. The 4.20 / 2.40 mm sampled HV_RET / N_FILT widths do not establish ampacity. **Native DRC remains unverified on the trial.** KiCad CLI 10.0.4 with all track errors and schematic parity crashed with a Swift array index error. A single-thread retry on a fresh archive extraction reached the 360 s limit. The pcbnew WriteDRCReport attempt reached its 240 s limit. None produced a report. U824's 12 warnings and zero errors belong to its original hash only. The first reported dangling track is 1.025 mm. See the separate endpoint test below.

## U830 · Keep the tank exception open

The [local screen](../unified/ps2-gaps.tsv) contains four pad-to-pad, eight pad-to-trace and four trace-to-trace pairs. All are between adjacent nodes of the 4 × 470 kΩ chain. The [board-wide planar comparison](screen.txt) finds the closest RES_A to SW_B on **B.Cu at 5.0005 mm**, between zones. The other three layers give 25.100 mm. That bottom gap is effectively at the 5 mm project target given the polygon approximation. The R22.1–R25.2 spacing alone would miss it.

The [135 historical simulations](../shutdown/pans.tsv) reach 449.5 V peak. As a resistive sensitivity with one +1% and three −1% parts, the highest share is 114.07 V peak, or 80.66 V RMS and 13.71 mW for a sine. With one shorted, the corresponding peak is 151.84 V. An open can put the bank voltage across the interruption. [Yageo RC1206FR-07470KL](https://yageogroup.com/component-documentation/download/specsheet/RC1206FR-07470KL) specifies 200 V maximum continuous DC at rated power and 0.25 W at 70 °C. These comparisons cannot establish repetitive AC or impulse suitability. Bound actual sharing including parasitics, no-pan and detuned faults, thermal derating, contamination and discharge failure before accepting a local exception. Retain PS2's unassigned position until [Mean Well](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF#page=4) clarifies the lead.

## U831 · Check the warning cleanup in memory

KiCad 10.0.4 found the same 11 dangling tracks on this trial as the U824 desktop report. [Endpoint trace](ends.txt) records the net, layer, both endpoints and the end KiCad flagged. Removing those 11 in memory left zero open pads and exposed a twelfth dangling segment on V15_LS, from (82.220, 42.450) to (82.420, 42.650) mm on B.Cu. A one-pass control still showed it after refill. Removing that additional segment before refill gave zero dangling tracks and zero opens both before and after refill. The [test](ends.py) uses KiCad's connectivity engine, ignores tracks inside pads and never saves a board. The ZIP remains the three-part placement experiment. Keep the trim as a separate proposal pending full DRC, review of the affected nets and Q2 silk correction.

## Replay

From the J4-F checkout on the original Mac, use KiCad 10.0.4, its pcbnew Python and libraries, the OCP 7.9.3.1 environment, Rust 2021, jq and Bash.

```sh
bash docs/rfq03/unified/check.sh --archive
bash docs/rfq03/unified/drc.sh --saved
bash docs/rfq03/bayfit/ends.sh
bash docs/rfq03/bayfit/check.sh /Users/bennet/Desktop/temper
```

An optional second argument to the last command retains outputs in a new directory. [Parent pins](parents.sha256) and [input hashes](inputs.sha256) are checked before and after. The placement trial reuses the verified archived compiler netlist, regenerates the study rules, routes, refills, reloads, checks the saved hashes and compares the new archive contents. Successful replay reproduces the mechanical rejection. It does not run native board DRC or authorize construction.
