# Temper RFQ 03 decision log · U27–U248

[Open the local review and replay instructions](LOCAL.md) for the coverage summary, measured limits and items requiring a decision.

**Review started 16 December 2026 Mexico City · Low-voltage feasibility only.** The original root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks passed against all 69 inputs. The 120 V candidate and historical s57 work are outside this quote. No conclusion transfers between them.

**Keep stage15b and R8-VIA disconnected.** J4 pin 1 is a 15 V supply on stage15b and a BIAS_GOOD logic input on R8-VIA. A straight-through cable is incompatible. Leaving the contact open loses the required feedback. The [J4 comparison](interface/README.md) is a separate cross-board check. RFQ 03 includes only the controller, UI and tab.

**Keep RFQ 03 unchanged. Hold payment, allocation, substitutions and manufacture.** The last recorded JLC check showed zero stock for controller U14 and U21. [A new native export](fieldcheck/README.md) would lose 25 reviewed part-number changes. The display still needs a physical fit check. The new diagnostic remains INHIBITED. No order, supplier message, device installation, physical test or release occurred.

**Keep s57/U61 as a separate evaluation.** The [feedback study](j4hold/README.md) concerns the archived s57 design only. U61 needs its own verification. The [source rebuild and revised-board check](integration/README.md) reproduced the corrected board and all 16 expected J4 assignments. Stage15b remains selected. Before integration, explicitly select the intended pair and review its own electrical, mechanical and protection evidence. The [fault-path replay](protection/README.md) found a gap in the reset timing evidence. The [reset history test](history/README.md) and [F2 study](coordination/README.md) explain why reset qualification and S33 remain open. The [two R130 route trials](routing/README.md) apply only to s57.

**Fresh KiCad checks.** All three RFQ units passed six checks each with the original project settings. [Enabling all five ignored checks](coverage/README.md) exposed 20 track warnings and ten missing courtyards. Centering clears the track warnings. The [two-sided mounting trial](mounts/README.md) clears all ten remaining warnings on the UI and tab copies. The [warning review](native/README.md) separates the selected stage15b board, the archived s57 artwork, old panel results and current assembly flags. It includes [539 s57 silkscreen conflicts](native/s57-warnings.tsv) and two isolated power-board studies. Neither study is a manufacturing revision.

**Review the [combined controller trial](joined/README.md).** At 0.100 mm radial motion per body and ±0.250° rotation the [minimum local clearance](j3limit/README.md) rises from 1.000405 to 1.006508 mm. The [rear mask and paste](joinart/README.md) now both clear 0.150 mm of translation. These gains require a 0.100 mm shift to J12 and change two vias near J3. Review [plug withdrawal](joinfit/README.md), drill margins, registration and sensor noise before adoption. All three clock projections retain +0.130 mm coverage.

**Keep the mechanical comparisons revision-specific.** A [fresh WP2 coupon model](tapfit/README.md) resolves the H3 offset with A1-Q1. The old and new pilot bores overlap. Do not rework the donor. [Screw-tip clearance](stack/README.md) can still fall to 0.14 mm against 0.30 mm required. [All three seats](matching/README.md), screw size and retention need confirmation. R43 still misses the original mount gap. The [J10 sequence](webs/README.md) offers fewer late joints subject to fixture approval.

**Rim sensor and stencil trials.** The [first route](rim/README.md) raises the gap to RTD_RAIL_OK from 0.172189 to 0.295820 mm. On a separate [follow-up copy](rimnext/README.md) the rim projection drops from 11 nominal gaps on U217 to five. Four local In4 windows require review. The [U4 stencil trial](windows/README.md) uses U225 and preserves nominal paste area, with just 3.613 µm modeled margin at the land. The [combined copy](union/README.md) checks both changes together. Keep fill and cap on every trial via.

**UI input timing.** During [50 challenged reads](input/README.md) a held Start could still pass while Back or a poll fault was being processed. Waiting for publication blocked those reads but [repeated overlap](phasefit/README.md) can hide valid presses. The [queue trial](expiry/README.md) limits individual adjustments to less than 100 ms. This assumption needs timing and usability review. All firmware trials remain INHIBITED.

## Local verification goal

Before the next joint review, close as many issues as the available files and tools can resolve. Reproduce the original failures, test proposed fixes on disposable copies and record the residuals against the same thresholds. Preserve incompatible revisions as separate evidence. Each accepted change needs a repeatable check and a Git commit. A check that reproduces a known hold keeps the hold open.

The [local collector](local.sh) combines the controller, firmware, quote, fit, harness and power-board replays. [The review summary](LOCAL.md) separates local results from the remaining supplier, physical and revision decisions.

## What the previous work established

This continues the 44 entries in `ORDER-DECISIONS.md`. The original file and its dependencies remain in the three Mac worktrees. All 75 local links in that file resolved. The [source list](originals.sha256) pins the decision log, its companion records, the previous addendum, review, patch and board files. The [other inputs](inputs.sha256) identify the quote and diagnostic preparation. Keep the original log unchanged to preserve this replay.

| Previous record | What carries forward | Evidence and limits |
|---|---|---|
| P01–P08 | Preserve s56/s57 pricing, assembly exceptions and historical power-stage decisions separately. | Earlier power-board and cross-board documents describe other revisions. They do not authorize an order. |
| C01–C10 | Use the 343-placement R8-VIA proposal. R8 changed 17 values including R159 to 5.90 kΩ. The J11 revision moved six vias. The final drill map puts 1,326 vias in one fill-and-cap class. | Keep the R8 BOM, CPL and unit Gerbers together. Retain 55 larger plated holes and all unplated holes open. The 342-placement pilot and R7 diagnostic do not match. |
| U01–U10 | Keep UI-K3 separate from the A1-Q1 tab, preserve the switch, Hall and resistor selections, and use the exact maker and ordering suffix. | The three RFQ jobs specify 3 × 343, 2 × 47 and 4 × 6 placements. Five controllers are fabricated. Only three are assembled. |
| U11–U17 | Keep the UI window. Preserve the 54 rotation corrections, connector orientation sheets and quote data. | The prior replay reproduced the support miss, archived DRC and orientation reports, six CAM faces, and eight negative CAM controls. No new routing or fresh DRC measurement. JLC still needs to resolve 27 edge flags plus C45, D5 and R75, the U4 origin, U34 stencil, via treatment and through-hole operations. |
| U18–U21 | Retain the diagnostic status-age correction, pan-probe history checks and OLED retries. | The first combined trial is historical. Its diagnostic hashes apply only to that trial. |
| U22–U26 | Keep the loose gauge for the disconnected mock-up, paired idle/direction command and startup verification. | The old test reproduced 219 startup and 76 release cases, 132 frame interruptions and 45 host tests. It also identified the residual three-silent-write failure. U26 recorded ten U14 parts. Both of those findings informed the changes below. |

### Recovered files and later conversation

The previous work is identifiable by its contents. The files do not establish which model authored each edit. The original review and subsequent trial both replayed from disk. The saved `temper-tmp122-long-outage.patch` was a separate, unmerged proposal. Its SHA-256 was `9ea61672b029e854ae2b0d255dd502e9d889ce4ed2aa2e1f0b2c91bda10e5252`.

The later conversation described independent button filtering, chip-select masking, 128-byte display writes outside knob polls and a fresh release before Start. I found no separate delivered source tree for that later trial. This branch implements those behaviors with new tests. The earlier report of 800 lost writes is historical. The results below come from this implementation.

## New decisions

U27–U41 are dated 13 December 2026 in Mexico City. They are engineering trials with no release or substitution approval. References such as “controller U14” identify components. U27–U41 identify decisions.

| ID and affected assembly | Previous choice and change | Evidence and remaining check |
|---|---|---|
| U27 · R8-VIA and UI-K3 | U24 relied on three attempts. Mask sensor requests with the two existing chip selects, verify direction and latch, then expose only the intended frame. Require confirmed idle before the next transaction. | [Driver and tests](UI.md) covered 2,400 lost writes in eight bursts, all 132 startup cuts and 30 reported select errors. Verify pin timing, CPU-only reset and OLED behavior with physical captures. |
| U28 · UI-K3 controls | A noisy input could delay another key. Filter each input independently. Require a confirmed release before each Start. Defer display work on both sensor passes and cap payloads at 128 bytes. | All 21 button/noise combinations and 106 injected OLED transfer failures passed. Capture actual Stop latency under load. |
| U29 · R8 diagnostic | Retain full boot times for the TMP122 and UI link. A complete 32-bit interval without service could otherwise make an old reading look fresh. Preserve the existing 3,500 ms temperature limit. | [Clock and recovery checks](UI.md) cover a full missing cycle, re-seat and held Start. Diagnostic age display saturates. Confirm scheduling and actual fault behavior on a separately approved fixture. |
| U30 · R8 diagnostic | Replace U25 hashes for this trial only. Apply the firmware changes once on the verified local R8 preparation. | [46 host targets and two matching builds](u30/build.txt) passed. [Four historical hashes](u30/images.sha256) identify the output. The original patch must not be stacked on this branch. No image was flashed. |
| U31 · Controller J3 | A clear P11 and internally consistent history can admit an incorrect temperature. Add an independent resistance comparison and require a second characterized point for the contact-fault study. | [Pan-probe review](signals/README.md) rejected 28 additional synthetic histories. A constructed contact fault exactly matched the healthy 25 °C code. Test real leads and references with a reviewed uncertainty budget. |
| U32 · UI-K3 and E6 | U22's loose bridge has no retention. Study a round flanged foot fastened to the OLED and reliefs in a copy of the old carrier. Keep all board holes and the cable window. | [Mechanical study](mechanics/README.md) found only 0.60 mm nominal glass clearance. The screws retain the feet on the OLED. Module retention, stiffness, the real harness and J7 extraction remain open. |
| U33 · R8-VIA supply | U26 showed ten U14 and zero U21. The new check shows zero for both. Add an exact-part sourcing inquiry for U14 and retain the separate U21 G4 pricing request. | [Supply review](parts/README.md) covers 119 job rows and 110 codes. Recheck exact lots, allocation and 124 face-specific loss entries before purchase. Manufacturer and order-code changes require explicit approval. |

## Further local tests

| ID and scope | What changed | Evidence and limits |
|---|---|---|
| U34 · Power and controller J4 | Block same-number mating. The other 15 contact names agree. Confirm the intended power revision and matching feedback circuit before any harness decision. | [KiCad audit](interface/README.md) compared 321 records and 27 fitted values and rejected 337 mutations. Reproducing this block counts as a successful regression. No cable or board was changed. |
| U35 · State transitions | Withdraw requests before the NO PAN and COMPLETE delays. Cancel old message transitions on a new transition. Prioritize interlocks and Stop over normal progress in the tested cases. | [Old behavior](u30/expected.txt) included 5% and 20% requests during messages and a queued transition that overrode FAULT. Eight state cases and one C1 case now pass. Commands are host observations. |
| U36 · UI controls and freshness | Latch an observed Stop low immediately. Require confirmed release and a fresh Start. Compute Hall age and link status at read time. | [Driver tests](UI.md) went from 105 missed Stop samples to zero. A 101 ms stall now invalidates the link. Noise can cause extra stops. Measure physical latency separately. |
| U37 · Probe evidence | Reject impossible reference bands and ambiguous numeric formats. Account for compounded measurement error. | [J3 study](signals/README.md) exercised 729 error combinations and 24 wire permutations. Eight permutations and a modeled bridge can look valid. Verify identity and insulation independently. |
| U38 · UI carrier and foot | E6b widens the carrier relief. E6c clears the modeled UI cable with a channel under the corner foot. | [CAD study](mechanics/envelope/README.md) found at least 0.36597 mm clearance in the assumed cable sweep. Rotation by 45° restores the clash. Retention, stiffness and physical fit remain open. |
| U39 · UI logic traces | Reject expander handoffs with no overlap or less than 1 µs of overlap at either end. | The [old screen](UI.md#saved-logic-traces) accepted a missing handoff. Regression cases cover 999 and 1,000 ns and repeated samples. These are synthetic traces. |
| U40 · Timer API | Anchor a new timer to the instant it is set and count through timestamp zero. | [C1 tests](../../firmware/test/test_c1_runtime.c) reproduce 30 ms wrongly charged and 10 ms skipped. No application caller of this setter was identified in the R8 preparation. |
| U41 · R8 diagnostic | Use the new INHIBITED build for this study. Retain the U30 pins and replay the failures with the new tests against that implementation. | [Historical build record](u41/build.txt) and [output hashes](u41/images.sha256) cover 46 host targets, a separate sanitized run and two byte-identical target builds. No installation or hardware release. |

## 14 December 2026 · Offline follow-up

| Decision | Result | Remaining uncertainty |
|---|---|---|
| U42 · Revision pairing | Preserve the stage15b block. The [separate s57 and R8 study](pairing/README.md) matched 16 J4 contacts and 2,107 numbered schematic pins against their respective layouts. | The later feedback design is visible in the archives. Only a deliberate baseline decision can change the current candidate. |
| U43 · Harness and parts | Reconcile both BOMs and placement lists, including [value changes and omissions](pairing/deltas.txt). Require individual same-number continuity in a detached harness record. Synthetic tests rejected 16 opens, 120 pair swaps and 120 bridges. | No cable was measured. Three return-wire swaps are invisible to net names. |
| U44 · Readback margin | Keep the 2 ms firmware wait. In the [48-corner study](margin/README.md) with 500 pF cable loading, a modeled 1 MΩ / 15 pF instrument made the high level unreliable. A 10 MΩ / 15 pF load left 34 mV worst-case margin. | Actual capacitance, source loss, instrument characteristics, heat and leakage remain unmeasured. |
| U45 · Fault timing | Separate judgement periods across intervening gate edges. Use microsecond ticks and check the full sampling gap. The [adapter replay](pairing/README.md#firmware-regression) removed false trips in five test groups and retained detection of sustained faults in the exercised sequences. | Repeated missed control ticks can still interrupt continuous-loss detection. Establish the real cadence. |
| U46 · UI support | Prefer the [E6e prototype](mechanics/retention/corner-e6e.step) for a disconnected dummy. A second post limits rotation. The wider opening increased minimum modeled assembly clearance from 0.05 to 0.15 mm. | The [fit study](mechanics/retention/README.md) retains a 0.366 mm gap in the historical cable sweep. Confirm stiffness, post engagement and retention. |
| U47 · R8 diagnostic | The [current record](build.txt) checks both previous firmware trials, 46 ordinary and 46 sanitized host targets, and two matching [INHIBITED target builds](images.sha256). Use hashes for identity. U41 and U47 share the same UI marker. | No image flashed. No power-mode release. |
| U48 · Fault wiring | [Trace the fault path](protection/README.md) on the two archives. Power U14 shares HOT5. The controller RTD fault reaches P11 active high. | The introductory power note and one controller table row need these corrections when reused. The source archives remain intact. |
| U49 · Interlock | Verify 524,288 settled logic cases and all 65,536 expander input words. The [R8 decoder test](protection/expander.c) confirms the firmware uses the correct RTD polarity. | No propagation, brownout or clear-pulse guarantee follows. |
| U50 · Filter timing | Replace the single 52 ns rejection assumption with a [pulse and loading study](protection/results.txt). Two 40 ns pulses can cross the modeled lower threshold. | Source levels, pulse spacing, retained capacitance and aggregate input current matter. Overall interruption time is unknown. |
| U51 · Reset timing | Keep the [1 ms change](protection/README.md#reset-request) in a separate host test. It rejects immediate requests after a fault when the recheck fails and rejects time reversals. | A 200 µs fault between observations escaped detection. The U47 diagnostic remains INHIBITED and unchanged. |
| U52 · F1 and copper | [Re-extract s57](clearing/README.md) from the archive. The nominal drain result is 1,089.9 A²s. The current matrix already includes the correction with rounding. | F1 is absent from the order BOM. Two paths depend on via sharing. Carry and selectivity remain unresolved. Keep S33 open. |

## 15 December 2026 UTC · Reset history, F2 and R130

| Decision | Local evidence | What stays open |
|---|---|---|
| U53 · Reset observation | The [R8 host test](history/README.md) reproduced a latch grant for every one of 498,501 fault intervals strictly inside the 1 ms gap. Even ideal 200 µs polls missed 99,301 shorter intervals. | Two good readings cannot establish uninterrupted health. A second fault can leave an already-cleared latch unchanged. |
| U54 · Receiving edge | The [conditional model](history/qualifier.h) rejected all 498,501 grants with complete event coverage. Omitting the 400–600 µs pulse restored the false grant. | This requires independent coverage, fault priority and an established timebase through the receiving edge. The board cannot supply this evidence through the existing polls. Keep the candidate off target. |
| U55 · Correct F2 basis | The [s57 path and order check](coordination/README.md) confirms Schurter 3403.0279.23. The old 67 A²s estimate replays for Littelfuse 02153.15MXP. | Retire 67 A²s as a limit. The 39 A²s typical melting value for the specified F2 leaves arc energy unknown. |
| U56 · Coordination | The [RL sweep](coordination/results.txt) gives 56.02 and 72.58 A²s for two 200 V scenarios. G5 then requires 112.04 and 145.16 A²s of upstream melting respectively. A 175 V stress example requires 222.26 A²s. | No F1 or F2 substitution. Obtain applicable clearing and melting limits, verify R130 pulse capability and retain the separate carry and copper checks. |
| U57 · R130 route | On disposable s57 copies, [two routes](routing/README.md) increase the closest 0.235 mm gap to 1.536 mm or 2.000 mm. Prefer the latter for review. It adds 0.469 mm and preserves the nearest neutral spacing. | Both remain proposals. Zone refill and bottom plots agree with the intended changes. Full DRC and parity were open at U57. See U61 for the follow-up on the combined trial. |
| U58 · Reproduction | The [offline replay](history/replay.txt) passed all 46 ordinary and 46 sanitized host targets. Two independent ESP-IDF builds reproduced U47 byte for byte. The [separate route replay](routing/results.txt) rejected five altered records. | The U47 image, quote, original decision log and selected power board remain unchanged. No hardware was exercised or released. |

## 15 December 2026 UTC · Native DRC and warning disposition

| Decision | Evidence | Limit |
|---|---|---|
| U59 · Quoted units | [18 full KiCad 10.0.4 checks](native/reports.sha256) returned zero findings with schematic parity enabled. Saved and refilled copper matched on 19 zone layers. | The 24 controller, two UI and one tab assembly flags still need supplier disposition. Keep RFQ 03 as issued. |
| U60 · s57 print | The [desktop check](native/s57-refilled-all.rpt) stopped at 199 in two categories. Three independent groupings yielded [539 pairs](native/s57-warnings.tsv) affecting 226 labels. Pilot R5 cleared the warnings and changed only [two legend files](native/s57-plots.txt) among 16 outputs. | Review reference readability and part association before adoption. The original ZIP retains these problems. |
| U61 · s57 combined | The [wider R130 route](routing/wider.patch), R5 labels and [local U26 table](native/u26.patch) together passed three fresh full KiCad 10.0.4 runs, including parity. | Applies only to the combined trial. Retain the electrical, protection and revision holds. |
| U62 · Stage15b | [Eleven dangling segments](native/stage15b-stubs.txt) masked one more v15_ls end. The [study](native/stage15b-study.patch) removes 12 segments and corrects four silk conflicts. All 52 zone layers matched on refill. Three full 10.0.4 DRC and parity runs passed. | Reproduce in the source owner before adoption. The original stage15b remains selected and incompatible with R8 at J4. |

## 15 December 2026 UTC · Assembly sequence and inventory

| Decision | Evidence | Limit |
|---|---|---|
| U63 · Separation | [Opposing solid webs](panel/separation.svg) fit the modeled UI and sensor units. On R8, [fit J3 and J15 after separation](panel/README.md) or price J3 and J12 with the alternative support location. | This protects proposed cut locations only. The 27 finished-edge flags and R75, C45 and D5 remain open. Obtain the supplier drawing and process review. [Additional questions](panel/JLC-PANEL.md) remain unsent. |
| U64 · Inventory | The [110-code refresh](panel/availability.tsv) again found zero at JLC for U14 and U21. Both need three plus process losses. The other 108 codes covered fitted demand when observed. | No source or substitution approved. Keep the [sourcing request](parts/JLC-SUPPLY.md) with RFQ 03. |

## 15 December 2026 UTC · R8 power-board comparison

| Decision | Evidence | Limit |
|---|---|---|
| U65 · Source rebuild | The [producer patch](integration/producer.patch) and reviewed positions resolve 31 stale names, support 47 back-side labels, repair seven degenerate model scales and implement the wider path in the copper source. | Applied only to an isolated copy of the frozen s57 inputs. |
| U66 · Copper | [All 5,767 unfilled records matched](integration/identity.rs) before ID and order restoration. All 48 zones regenerated to the exact U61 hash. [Only bottom copper and both legends changed](integration/plots.sh) across 16 fabrication files. | Existing U61 and U62 DRC reports verified. No release artifacts replaced. |
| U67 · STEP | The [replay](integration/results.txt) matched 413 solid bounding boxes. | Power connectors J3 and J11 still lack exact bodies. The existing 25 mm height allowances cannot establish installed fit. |
| U68 · Revision | Use [s57/U61](integration/README.md) for further R8 evaluation. All 16 J4 contact roles agree. Both revised boards preserve every pad assignment and position. | Keep stage15b and R8 disconnected. No baseline selection, order change, harness approval or power test. |

## Power connectors and cable routing · 15 December 2026 UTC

The [s57/U61 fit study](connectors/README.md) uses a temporary R43 assembly. Keep fit on hold pending the actual connector profiles and the two older T1 and J4 findings. The selected board, original CAD and RFQ remain unchanged.

| Decision | Change | Evidence and remaining issue |
|---|---|---|
| U69 · Power J11 and J3 | Locate the posts from [KiCad pad coordinates](connectors/pads.py). Correct a 3.96 mm J11 displacement and close two nominal 6 mm gaps at J3 wire ends. | Both board files agree. Reconcile the VHR-3M and VHR-3N records and confirm the gray header and holes. |
| U70 · Plug fit | [Bound the latch position](connectors/fit.svg) through a 30 mm lift. A 1 mm mechanical gap permits at most 3.950 mm toward PS2 and F2 in the nominal screen. | Use 3.868 mm toward PS2 until its wider bound is resolved. Confirm variation, actual profiles and the separate F1 fitted case. |
| U71 · J11 anchor | [Move the fin](connectors/guide.patch) by 2.10 mm while keeping the base holes fixed. Use the matching s57 board solids in the isolated assembly. | The guide clears the lift by 1.20 mm. Three potential plug overlaps and two older findings remain in the [fit result](connectors/results.txt). |
| U72 · PS3 cable | Raise the route over C151 and C152. [Reject inadequate span clearance](connectors/assess.jq) even if retention passes. | C152 changes from contact to 4.987 mm. All 11 clearance rules and four tied ends pass in the model. The full lead retains 11.49 mm after the modeled allowance. Physical retention and sag remain unverified. |
| U73 · Report validation | Check each sample, named rule and terminal margin against the underlying measurements. | [212 synthetic changes](connectors/mutations.jq) exposed 200 missed rejections. The revised checker rejected all 212. The original three reports reproduced byte for byte. |
| U74 · Static harness fit | [Check all 25 routes against 427 board bodies](connectors/harness.py) in the s57/U61 assembly. | Six pairs fall below 1 mm, all at the corresponding terminations. The closest other pair measures 2.9707 mm. Actual fit, movement and electrical qualification remain open. |

## Verification coverage · 15 December 2026 UTC

Open the [offline report](coverage/coverage.html) or [searchable table](coverage/coverage.tsv). Reproducing the report preserves the current holds.

| Decision | Evidence | Remaining check |
|---|---|---|
| U75 · Five ignored rules | The [expanded DRC](coverage/expanded.json) on KiCad 10.99.0 reported 16 warnings on R8, 11 on UI and three on the tab. Saved and refilled runs agree. | These warnings were absent from the original settings. Keep the 30 markers separate from the panel review. |
| U76 · Track trial | [Center 11 junctions at nine vias](coverage/centers.py). All 20 track warnings clear on disposable copies. Both 10.99.0 and 10.0.4 confirmed the via result. | Ten unplated mounting holes still lack courtyards. The closest nominal rim to component bound is 3.65 mm. Review hardware, tools and changed copper before adoption. |
| U77 · R8 harness | [Register the actual R8 export](coverage/geometry.py) to the six R43 supports. Eight pairs are below 1 mm. The straight J9, J14 and J15 access checks clear with 1 mm added on each side. | R43 still has the old J9 and J12 assignments and lacks J14 and J15 leads. Reconcile the coil sensor end, which differs by 13.02 mm from the archived list. |
| U78 · Evidence audit | The [verification report](coverage/README.md) accounts for 1,254 footprints across five designs, 54 pin comparisons, 50 harness ends and all 211 historical ledger gaps. | Preserve the selected stage15b block and the five U61 fit findings. Resolve the documented tolerance, instrumentation and manufacturing gaps on the intended revision. |

## Controller harness studies · 15 December 2026 UTC

The [route drawing](harness/routes.svg) and [harness review](harness/README.md) cover the four R8 discrepancies in U77. Keep the original RFQ and all four holds. The sensor lead needs a different route or cable specification.

| Decision | Evidence | Remaining check |
|---|---|---|
| U79 · Pin identity | The [25 contacts](harness/contacts.tsv) include the two J14 pins omitted from the quote sheet. The cartridge has six inline contacts and the drain terminates only at J12.3. | J1/J2, J3/J9 and J10/J12 share header types. Confirm lead identity independently of plug fit. |
| U80 · J9 food probe | A direct extension overlaps the sink-sensor lead. A 291.35 mm detour with two 4.6 mm clip bores leaves 1.448 mm to that lead. | Confirm actual bundle size, port entry, cavity assignment, retention and the assumed chassis bond. |
| U81 · J3/J12 sensor | The 55493 jacket conflicts at the crossing posts and all three lane brackets. The 7.355 mm bend is below the 56.388 mm nominal requirement. | Retire the 2.3 mm cable assumption. Revise trunk, supports and temperature evidence before fixing the breakout. |
| U82 · J14/J15 | [79 measurements](harness/measurements.tsv) include the bay route and fan exit. A 1 mm lower bead position fails the project screen. Two extra mm of free wire fail both tie studies. | Resolve sensor placement, face fan, wire exits and real retention. Recheck J13 if the barrier changes. |

## Sensor cable and header clearance · 15 December 2026 UTC

The [right-wall layout](trunk/route.svg) supersedes the U81 breakout for this fit study. The original hardware, RFQ 03, electrical limits and all holds remain unchanged.

| Decision | Local evidence | Remaining check |
|---|---|---|
| U83 · J3/J12 cable | The original inline position leaves only 6 mm to the EMI module. A larger connector on the right wall allows 67 mm of straight 55493 jacket. The [route](trunk/README.md) separates the two branches by 2.6 mm. | Confirm the mated latch, transition dimensions, routing, thermal rating and shield coverage. |
| U84 · Working slack | A return loop stores 172.35 mm. The keeper leaves 1.75 mm across 13 modeled positions with 12 mm plug travel. [146 measurements](trunk/trial.tsv) include the rejected keeper and original supports. | Measure twisted-pair OD at the 3.4 mm bore. Test guide friction, mounting, access and actual service motion. |
| U85 · Sensor lead length | The loop requires 403.56 mm outside the relief. The prior quote allowed about 180 mm. [30 ngspice cases](trunk/leads.tsv) shift the ideal reading by less than 0.09 ADC count under equal DC lead resistance. | Retest noise pickup, unequal leads and thermal gradients before setting wire lengths. |
| U86 · Copper and body spacing | The six fixed header bodies remain under 8 mm from the U61 slab. [KiCad projections](trunk/projection.tsv) on the right side show 7.1005 mm to internal planes and 10.7005 mm between outer layers. All 63 zone layers regenerated without geometric change. | Include solder, hardware, terminals, electrical domains and movement in the isolation review. |
| U87 · JST removal | The fixed J3 header leaves 0.924 mm to C43 and C44. [Separate plug sweeps](trunk/plugs.tsv) clear nominally. Adding 0.5 mm per face brings J3 and J12 below the 1 mm screen. | Check component placement tolerances, latch access and an actual disconnected assembly. |

## Controller placement and J3 protection

| Decision | Evidence | Disposition |
|---|---|---|
| U88 · Front-side control | Moving C43, C44 and U36 without routing gives 14 findings. The [rerouted trial](placement/drc.tsv) passes stable and expanded DRC, with all 1,326 vias retained. | Use as a comparison. Keep the original RFQ placements and the U36 rotation correction. |
| U89 · Sensor entry | [Rounded pad edges](placement/edges.tsv) confirm seven of eight protection parts exceed 3 mm on both the original and the front-side trial. The project checker reports those distances but only gates the presence of parts. | Reject the capacitor moves for adoption. With the expanded XH box and present packages, both inner pins fail the combined distance and service screens anywhere on the top face under the stated assumptions. |
| U90 · Mounts | A 2.5 mm forward shift puts all six headers at least 9.576 mm from the U61 slab. The [replacement chassis](placement/fit.tsv) fits six moved posts. Each shifted post intersects the old plate. | Use only for disconnected evaluation. Requires a new hole pattern and retention review. |
| U91 · Service | The [centered sweeps](placement/neighborhood.tsv) clear 1 mm. The [legacy J3 envelope](placement/leads.tsv) still leaves 0.995 mm to D2. A 0.049 mm datum change flips the result. | Verify the real plug, cable guides, J13 termination and coax. No harness release. |
| U92 · Two-sided trial | [Eight J3 branches](placement/reverse.tsv) measure 1.727–2.600 mm. Stable and expanded DRC, side-aware project checks and local DFM pass. The [In4 projection](placement/plane.tsv) still has uncovered copper beyond the 0.20 mm terminal allowance. | Review C53 analog layer use, return geometry, backside clearance, the 1,329-via process and two-sided assembly before any revision. |
| U93 · Ground coverage | [Six controls and trials](underside/projection.tsv) isolate the 0.190 mm In4 pour and placement changes. Together they clear the 0.125 mm margin on all eight branches. | Review the C53 layer departure and [remote fill change](underside/changes.tsv). The 0.175 mm case still misses four. |
| U94 · Sensor entry | [Eight revised sites](underside/positions.tsv) pass three DRC runs, 22 layout checks and local DFM. A small D4 offset passes expanded DRC but fails the projection. | Keep both checks. Validate noise and return paths before merging. |
| U95 · Rear clearance | [STEP distances](underside/fit.tsv) give 7.668 mm to power at the original mount and 10.006 mm forward. The nearest fixed header gap is 1.005 mm. | Retain the revised mount study. Verify real solder, supports, J12 and service access. |
| U96 · Drill and mask | [200 of 1,329 via drills](underside/drills.tsv) touch SMD copper, five on the back. All 1,389 exported holes match. The [smallest J3 mask gap](underside/solder.tsv) is 0.304 mm. | Keep all vias filled and capped on this option. Confirm the two-sided process, through-hole solder access and vendor CAM before release. |
| U97 · Placement | [Paired STEP offsets](margins/witness.tsv) leave 1.006 mm at C43/J3 for 0.075 mm per side. The [edge bound](margins/budget.tsv) reaches 1 mm at the same allowance. | Confirm combined body, hole, lead and edge variation. The 2.5 mm forward study still requires a new floor. |
| U98 · Return planes | All eight [In4 branches](margins/projection.tsv) clear 0.175 mm growth. The [In1 window](margins/inner.tsv) clears 0.125 mm growth at the 0.205 mm terminal allowance. | Keep the strict 0.200 mm residuals visible. Check clock coupling, analog performance and [refill differences](margins/fields.tsv). |
| U99 · Controls | [Three DRC runs](margins/README.md) and 22 layout checks pass. An alternate clock route passes expanded DRC but misses In1 coverage. | Retain both a failing DRC control and a clean DRC control that fails the plane check. |
| U100 · Assembly | [All 1,388 holes](margins/drills.tsv) matched. Five backside drill contacts remain. The [minimum mask gap](margins/solder.tsv) is now 0.426 mm. | Keep all 1,328 controller vias filled and capped in this study. Confirm CAM, solder access and two-sided handling before any change to RFQ 03. |
| U101 · In1 coverage | [Full-route projections](terminals/coverage.tsv) on U100 reveal 43 nominal residual regions and 61 at 0.125 mm growth. | Check every J3 front and inner segment and nine surface lands. Fix the own-terminal allowance at 0.200 mm. |
| U102 · Routing | [Four short detours](terminals/minimal.tsv) plus local ground edits clear nominal coverage but leave 22 grown residuals. The [wider reroute](terminals/routes.tsv) clears both screens. | Use the wider option for review and keep the smaller one as a sensitivity control. Review the two local ground clearances and analog coupling. |
| U103 · Copper | [Gerber strokes](terminals/lengths.tsv) agree with saved tracks. The wider option loses 2.874 mm² of In2 supply fill. [Via comparisons](terminals/supply.tsv) preserve all 7,069 nominal pairs and lose none against U100 at 13 erosion radii. | Keep the unchanged lower copper and drilling. Check 3.3 V performance and return impedance separately. |
| U104 · Repeatability | [Both variants](terminals/README.md) pass saved 10.0.4 and expanded 10.99.0 DRC on saved and refilled copper after merging two overlapping zone outlines. | Keep zone-intersection checking enabled. Require all six reports, including parity and opens, and repeat the artwork comparison before any adoption. |
| U105 · Drill spacing | Six via pairs fell below the router’s 1.2 mm target. [Five via moves](clock/holes.tsv) raise the minimum from 0.909 to 1.207 mm. | Check all 63 analog vias against every other via and keep a through ground return within 2.5 mm. |
| U106 · Digital neighbors | The [positive sense trace](clock/exposure.tsv) gains 0.101 mm of clearance to UI_DC. The parallel length within 0.5 mm drops from 6.81 to 1.92 mm. | Review clock and data coupling electrically. Include the longer p1 exposure to the converter bus on the extended trial. |
| U107 · D4 return | [Drill clearance](clock/solder.tsv) to D4.2 is 1.265 mm. Four backside drill contacts remain. | Keep filled and capped vias. Check the longer D4 ground link and retain both rejected [controls](clock/returns.tsv). |
| U108 · Readback | [Gerber and drill checks](clock/README.md) match every routed segment and via center. The [supply sweep](clock/supply.tsv) preserves the original 7,069 nominal pairs. | Preserve independent checks on artwork, local geometry and both KiCad versions. |
| U109 · Analog coverage | All 22 nets pass the [nominal In1 test](clock/full.tsv). At 0.125 mm growth, 47 regions on nine nets remain, down from 157. | Review the [largest gaps](clock/gaps.tsv) on p1 and the local ground clearances before adoption. Keep RFQ 03 unchanged. |
| U110 · Sensor routes | The [revised controller](corridor/projection.tsv) clears the 47 In1 gaps at +0.125 mm, including 26 on p1. | Keep the [wider sweep](corridor/bands.tsv). The first residual appears at +0.131 mm. |
| U111 · Via openings | The fixed-via control passes DRC but misses C117.2. [Exact distances](corridor/antipads.tsv) pass for all 723,065 pairs after two via moves. | Check both the actual fill and the full 0.500 mm opening radius. Retain the negative control and U50.7 process review. |
| U112 · Clock coupling | [Adjacent-layer overlap](corridor/adjacent.tsv) between the positive external sense path and UI_SCK falls from 10.887 to 0.692 mm. Parallel overlap falls from 8.645 mm to zero. | Assess the longer same-layer proximity to UI_DC, [seven clock gaps](corridor/clock.tsv) and p1 overlap with line. Verify electrically. |
| U113 · Supply and drill checks | All [14 supply comparisons](corridor/supply.tsv) retain the U109 pairs. The [199 contacting drills](corridor/drills.tsv) still touch the same lands. | Keep the filled and capped via requirement. The two drill shifts are confined to trial geometry. |
| U114 · Repeatability | The [controller replay](corridor/README.md) checks all 5,692 tracks, 1,328 via flashes, component holes and layout checks on rebuilt copies. | Retain the J4 incompatibility hold. No supplier or order package changes. |
| U115 · Local review scope | Start from U114, commit ae1f7be8b. Prioritize locally reproducible failures before the next joint review. | Preserve the RFQ 03 files. Record rejected changes and unresolved risks as well as passing checks. |
| U116 · Clock run | The [In4 readback](returns/clock.tsv) reproduces U114 and closes all seven nominal In3 clock gaps and all eleven at +0.125 mm. | Measure all other clock layers and retain the 0.200 mm own-terminal allowance. |
| U117 · Signal and supply controls | All 22 analog nets still pass +0.130 mm. All [14 supply checks](returns/supply.tsv) retain every U114 via pair. | Keep the adjacent-layer 0.692 mm crossing and the increased 0.250 mm exposure band in the noise review. |
| U118 · U50.7 | The [drill inventory](returns/drills.tsv) loses exactly one contact. The moved drill clears U50.7 by 0.242 mm. | Retain filled and capped vias. 198 drill contacts and 223 additional gaps up to 0.100 mm remain. |
| U119 · Rebuild | The [controller replay](returns/README.md) checks each ground plane against the plot, 5,699 strokes, 1,328 drills and 60 component holes. Both KiCad versions pass. | Retain the alternate route as a trial only. Keep RFQ 03 unchanged. |
| U120 · Full UI clock path | The [four-layer check](returns/clocks.tsv) found nine more regions beyond In3. The new path clears all 16 original UI_SCK gaps through +0.130 mm. | Keep the same terminal allowance. Preserve the new 7,070-pair nominal 3.3 V comparison. |
| U121 · Zone intersection | Three overlaps survived expanded 10.99.0 checks on a variant that crashed 10.0.4. Merging the outlines restored a clean stable run. | Reject same-priority overlaps before running either version. Keep zone checks enabled. |
| U122 · Reproduction | The [new replay](returns/README.md) reconciles 5,694 strokes and both exported planes with zero discrepancies. | Check the 5.894 mm UI stitch distance, seven J7_SCK gaps and 38 RTD_SCK gaps separately. |
| U123 · Limit of the original row | [STEP witnesses](offset/cells.tsv) bound C43 clearance over a continuous 8 × 0.94 mm rectangle with J3 fixed. | Translation alone cannot guarantee the 0.080 mm allowance on both sides within this strip. |
| U124 · Placement | [Opposing displacements](offset/bodies.tsv) give 1.006125 mm at D3/J3 after moving the connector and both component rows. | Keep the 0.100 mm failure visible. Require a combined displacement below 0.166125 mm for margin. |
| U125 · Coupled checks | A DRC-clean [control](offset/control.tsv) fails both reference-plane screens. Another alternative broke the 1.2 mm drill gap. | Preserve the 1.203102 mm minimum on the trial. Verify the mask, drill, analog return and body limits together. |
| U126 · Artwork | [Six-layer readback](offset/README.md) checks all strokes, reference copper, component holes and the diagonal RTD clock via move. The 198 pad contacts remain. | Retain the filled and capped process requirement. RTD_SCK uncovered area rose slightly. |
| U127 · Chassis | The [header itself](offset/chassis/fit.tsv) limits the modeled power distance to 7.116 mm at the original holes and 9.616 mm at the forward holes. | Keep the original position on hold. Require the alternate floor pattern for the forward fit study. |
| U128 · Local coverage | [Ten local suites](LOCAL.md) cover both KiCad versions, CAD, protection and wiring controls, firmware, quote evidence and two byte-identical inhibited builds. | Record each result independently. Preserve nonzero exit status after any failure. A reproduced incompatibility, supplier hold or historical failure remains an open issue. |
| U129 · Negative tests | [Direct fit checks](test-offset.sh) rejected seven invalid geometry inputs independently of the hashes. [Collector fixtures](test-collector.sh) caught failed checks, a failed baseline, stale output and a changed log. | Keep the fit and orchestration tests runnable without KiCad. They test the checks themselves and do not replace the board and STEP rebuilds. |
| U130 · Mount hardware | [Two-sided courtyards](mounts/holes.tsv) use existing keep-out radii on ten NPTH footprints. Preserve the H5 notch. | Tab H3's envelope touches the knob exclusion circle. The assumed fastener head leaves 0.5 mm. Check actual hardware and registration. |
| U131 · Fabrication comparison | [All 56 comparisons](mounts/plots.tsv) match apart from creation times when adding only graphics to the original or centered individual boards. | Keep the RFQ and panel unchanged. Require a new panel check before adoption. |
| U132 · Expanded checks | [18 clean runs](mounts/drc.tsv) with zero ignored checks. The development CLI caught eight intentional overlaps. [Twelve other mutations](mounts/negative.sh) failed as intended. | Stable KiCad crashed on deliberately oversized controls. No stable overlap-control result claimed. |
| U133 · Paste and fill | [Six archived files](stencil/plots.tsv) agree with R8. Of 198 U126 via contacts, 186 touch paste and 12 fall between U4 windows. | Keep the fill selector on every 0.300 mm plated via. The quote has 1,326 and the trials have 1,328. |
| U134 · U34.6 | [A shifted RTD_RAIL_OK via](stencil/summary.txt) changes drill-to-mask separation from −0.025 to +0.131215 mm. | Retain the mask geometry. Reject the RIM_SENSE short and narrow copper alternatives. |
| U135 · J7_SCK | [Five ground zones and one via move](j7/j7.tsv) clear the seven gaps and remove one U38.1 paste contact. | Review the longer route, 0.180 mm local clearance and 197 remaining contacts. Preserve the same projection and drill rules. |
| U136 · RTD_SCK | [Thirty of 38 regions](j7/gaps.tsv) are nearest an own-net via. The largest three are nearest other signals. [Longest RTD stitch distance](j7/stitches.tsv) is 7.034640 mm. | Use the map to prioritize review. Establish coupling and return performance with instrumented evidence. |
| U137 · Regression | [Eight altered records](stencil/negative.sh) fail independently of file hashes. The [collector](local.sh) includes the mount and stencil checks. | Preserve each original control, separate controller revision and the J4 hold. |
| U138 · RTD reroute | [Reroute 52 clock strokes](rtd/edits.tsv) and move three neighboring vias. | Keep all 15 RTD clock vias fixed in this trial. Reject the earlier short and clearance failures. |
| U139 · Projection | [Artwork](rtd/planes.diff) shows 38, 52 and 54 RTD_SCK gaps falling to zero at nominal, +0.125 and +0.130 mm. | Keep the supply membership and 22 analog comparisons. Projection alone cannot establish signal integrity. |
| U140 · Stitches | [The nearest shared ground via](j7/stitches.tsv) remains as far as 7.034640 mm from an RTD transition. | Retain this limitation with the [longer route](rtd/README.md) and review coupling. |
| U141 · Placement reserve | [Move seven parts](j3fit/README.md) to clear the 1 mm screen at 0.100 mm per side. | The smallest gap is 1.010 mm. At 0.105 mm per side two limits have no spare margin. |
| U142 · DRC control | A [passing refill control](j3fit/planes.tsv) still leaves two expanded sense gaps. | Retain the extra force via and bend edits. Require the return check in addition to DRC. |
| U143 · Withdrawal | [R43 projection](j3fit/fit.tsv) gives 1.226965 mm to C40 during withdrawal, 7.193875 mm to power at the original mounts and 9.693875 mm forward. | Keep original mounts on hold. The forward study moves six supports. |
| U144 · Feedback leakage | On **archived s57 only**, a [47 kΩ bridge model](j4hold/README.md) can produce a high at GPIO35 with U40 low. | Do not transfer these results to stage15b or U61. Retain independent shutdown. |
| U145 · Sample timing | [Two simulated histories](j4hold/results.txt) share the same 50 µs and 2 ms logic readings. | An earlier digital read cannot prove correct feedback in this case. |
| U146 · Other indications | [Phase controls](j4hold/phase.txt) require edges. The host probe reproduces accepted requests with missing feedback under the bridge model. | No independent evidence of U40 prior to pad release. A simulated request does not establish power delivery. |
| U147 · Fill scope | [IPC and openings](assembly/README.md) distinguish 1,328 U135 vias from 55 component holes and five NPTH. | Keep the filled and capped process for every plated via on this trial. |
| U148 · Registration | At +60/+80 µm the U135 [front paste sweep](assembly/shifts.tsv) adds 197 and loses eight contacts. | Distinguish common shifts from individual worst cases. Do not use the nominal count for process acceptance. |
| U149 · Inspection | [Selected lands and drills](assembly/inspection.tsv) identify U4, U34, U38 and backside locations separately. | Require actual registration and cap quality data. Keep the inspection list tied to the variant. |
| U150 · Image identity | [Separate image builds](firmware-audit/README.md) reproduce both the U47 and freshness trial outputs independently. | Keep the original hashes and an isolated trial manifest. Both diagnostics remain INHIBITED. |
| U151 · Back button | A [stale Back](firmware-audit/results.txt) returned for 14 polls after recovery or 1,514 with intermittent misses. | Require release in the trial. Recognize fresh presses after debounce. No reset was demonstrated. |
| U152 · Knob age | R8 accepted 30 of 50 stale turns at 100–104 ms before task recovery. The [patch](firmware-audit/back.patch) accepted zero. | Check both scheduler orders. Retain valid 99 ms controls, independent Stop handling and the 3,500 ms fascia deadline. |
| U153 · Lot demand | [Reconciliation](availability/balances.tsv) covers 119 rows, 396 references and 1,147 fitted positions. | Aggregate by exact order code across all units. Reject suffix and duplicate errors. |
| U154 · Supply | [20 live and 90 daily checks](availability/README.md) cover fitted demand for 108 codes before loss. | Hold U14 and U21. U34 fell from 115 to 11 for three fitted. Counts do not reserve inventory. |
| U155 · Continuity | [C45783 review](availability/README.md) flags the capacitor family for lifecycle review. | Keep all 16 fitted occurrences in demand. No change to the BOM. |
| U156 · Separation search | [Independent-edge intervals](webs/counts.tsv) cover 736 cases across the quote and three trials. | No fully fitted controller passes this model. Keep both faces and all holes. |
| U157 · J10 | [One late three-pin header](webs/README.md) reduces the modeled lot to nine late joints instead of 21 or 27. | Price only after fixture review. Retain the paired options. |
| U158 · Position errors | [Eight sites per board](webs/sites.tsv) tolerate ±0.075 mm independent X error in addition to 0.20 mm loss. | Require the 4 mm upper web in this pattern. ±0.081 mm fails the upper search. Preserve the 27 finished-edge flags. |
| U159 · Combined controller | [Combine the two edits](combined/README.md) on the same U135 parent. Clock length changes from 258.440 to 259.747 mm. | Use the combined results for review. Do not add independent deltas. |
| U160 · Return and drill | [Combined projections](combined/planes.diff) preserve the analog, UI and J7 checks. The nearest analog drilled edges are 1.207218 mm apart. | Retain the 1.2 mm check. Review changed local ground clearances and vbias proximity. |
| U161 · Same-board fit | [Combined readback](combined/read.sh) reproduces the new J3 STEP and R43 results with 197 via-to-SMD contacts and 185 paste contacts. | Keep the combined geometry separate from the quote, including its shifted U4.20 drill. |
| U162 · H3 registration | The [WP2 cap coupon](fasteners/README.md) and quoted A1-Q1 H3 differ by 1.50 mm. Even free alignment fails. | Do not reuse this pattern. The board-only correction would violate the 2 mm web screen. |
| U163 · H3 correction | A [modeled tap at +28 mm](fasteners/results.txt) clears the magnet pockets but the thick stack leaves only 0.40 pitches after the tip chamfer. | Reconcile M2 versus M2.5 and establish engagement. No drawing changed. |
| U164 · H5 bearing | The [R43 comparison](fasteners/README.md) shows 71.35% of the modeled head annulus over UI-K3 material. The STEP shaft is 6.6 mm against 6 mm in the BOM. | Confirm the actual screw, boss and notch. The wider washer exceeds the keep-out used here. |
| U165 · Combined registration | The [three capacitor overlaps](registration/README.md) fall from 54 to 15 µm. D5.2 remains at 170 µm. | Use the combined inspection list and screen all four rear locations. |
| U166 · Rear drill contacts | [Three lateral capacitor moves and one unlocked ground via move](backvias/README.md) clear all four nominal contacts. | Keep the other three ground vias locked. All 193 remaining contacts are on the front and 181 touch paste. |
| U167 · Diagonal control | At +0.620 mm, [C42 passes the Y-only check but fails diagonally](backvias/diagonal.tsv) at 0.990963 mm. The +0.550 mm trial gives 1.035861 mm in the same case. | Retain +0.550 mm for review. Ground links grow by 1.211220 mm and the smallest J3 mask gap decreases by 0.000200 mm. |
| U168 · Final registration | [Re-exported openings and IPC](rear/README.md) agree with all 1,328 via identities. The nearest rear paste gap is 0.093615 mm at C45.2. | Keep all vias in the filled and capped process. A 100 µm relative shift can reintroduce a rear paste contact. |
| U169 · Shortages | [Captured exact-part listings](shortages/distributors.tsv) show 1,007 U14 on DigiKey cut tape. The two U21 distributor listings show zero. | Treat the U14 listing as a sourcing lead only. Confirm exact lots and assembly allowances before any allocation. |
| U170 · Supervisor suffix | The [native U21 fields](shortages/README.md) drop the A from TPS3823A-33DBVR. The quoted BOM preserves it. | Keep the A variant and exact C702191. Block unintended metadata regeneration. |
| U171 · Land geometry | [Copper, mask and paste](shortages/contacts.tsv) reproduce 25 pin identities. U21 pads end 0.050 mm inward per side relative to the TI example. | Preserve six negative controls. Confirm the land pattern before adoption. |
| U172 · Replay integrity | The [collector](local.sh) now supports three concurrent groups. The [log audit](receipts/audit.rs) checks the recorded J4 hold, seven power runs and separate image results. | Reject missing or duplicated evidence even after the logs have been rehashed. A passing suite can reproduce a hold. |
| U173 · Export identity | [343 fitted controller references](fieldcheck/differences.tsv) cover 93 order codes. Twenty-five drawing numbers differ from native fields. Eight other strings differ only in catalog display. | Preserve exact strings and source-specific codes. A native export loses U21, 20 capacitor and four resistor changes. |
| U174 · Metadata trial | [Re-exported U21 alone, then all 25](fieldcheck/README.md) on copies. Positions agree after the expected text edits, IPC data match byte for byte and the XML keeps 240 nets and 1,061 nodes. | Keep these corrections isolated. The original order remains unchanged. |
| U175 · Field controls | [Eleven altered records](fieldcheck/check.sh) failed, including wrong suffix, changed pin, missing part and duplicate reference. | Keep the native-to-order comparison in the collector. Do not strip leading zeros. |
| U176 · Rotation axes | [Nine actual origins](rotation/pivots.tsv) cover eight rear parts and the J3 pin 1 origin. | Evaluate independent in-plane rotation around these points. Translation alone misses a failure. |
| U177 · Placement envelope | [44 local distances](rotation/coverage.tsv) at each angle support 0.093 mm radial XY error per part at ±0.250°, 0.082 mm at ±0.500° and 0.057 mm at ±1°. | Obtain actual angular and positional tolerances. The bounds exclude package growth and assembly effects. |
| U178 · Angular control | At 0.100 mm per part and opposite 0.250° rotations, [D3/J3 reaches 0.987086 mm](rotation/witnesses.tsv). | Keep J3 on hold. Replay four failures at 0.001 mm above the corresponding sufficient radii. |
| U179 · Two limiting pairs | At 0.100 mm per part and ±0.250°, [U168 fails at C44/J3 as well as D3/J3](anglefit/witnesses.tsv). | Move both sides of J3 in the trial. A diode-only correction leaves the capacitor conflict. |
| U180 · Local clearance | The [continuous bound](anglefit/budget.tsv) is 1.000404611 mm for 44 comparisons. C44/J3 measures 0.999956752 mm in a 0.255° pose. | Keep J3 on hold. A further 0.001 mm of radial movement per part also breaks the 1 mm target at 0.250°. |
| U181 · Assembly | [Historical R43](anglefit/fit.tsv) gives 7.198875 mm from J3 to the power board at original mounts and 9.698875 mm at forward mounts. | Original mounts miss 8 mm. Recheck all six supports, withdrawal and cable access before choosing a mounting position. |
| U182 · Larger move rejected | Moving J3 and D3 by +0.020 and +0.040 mm along Y [loses 0.004227650 mm² of D3 projection](angular/miss.tsv) at +0.175 mm. | Keep this failure as a control. Nominal coverage alone misses it. |
| U183 · Four-part trial | [J3, D3, D4 and C44](angular/README.md) move along with 15 tracks and the four J3 drills. All 1,328 vias and locked copper retain their positions. | Preserve this layout only on a disposable copy. Review the additional 0.004087 mm of positive force trace within 0.5 mm of digital routing. |
| U184 · Routed checks | [Three DRC runs](angular/run.sh), DFM and all 22 layout checks pass. Eight rear branches retain +0.175 mm coverage. All three clocks and 22 analog projections retain +0.130 mm. | Keep stitch distance, coupling and physical qualification open. |
| U185 · Artwork identity | [New exports](angleart/README.md) retain all 193 front via contacts, 181 on paste. No rear contact at nominal registration. IPC still matches every via. | Keep fill and cap. The smallest nominal rear gap is 0.093615 mm at C45.2. |
| U186 · Relative rotation | [C42.2 touches a ground via](angleart/twist.tsv) at +0.076° about board center. Different-net paste contacts appear at −0.246° on the front and −0.382° on the rear. | Obtain actual rotation, translation and hole limits. These pose tests assume zero translation and do not predict solder defects. |
| U187 · Cut options | [All 736 web combinations and 32 sites](angleart/panel.sh) match the prior results with the new fourth layout. | Keep the nine-joint sequence conditional on independent cuts and fixture approval. |
| U188 · Donor G3 | [E5 grip range](stack/README.md) leaves 0.14 mm minimum tip clearance against the WP2 coupon’s 0.30 mm requirement, even with exact screw length. | Keep this axial hold in addition to H3 registration and screw-size conflicts. |
| U189 · Thread constraint | [One pitch after the chamfer](stack/results.txt) would require 1.42 mm full bore across E5 with a selectable exact screw length. The nominal sheet allows 1.02 mm. | Treat one pitch as a sensitivity. Obtain usable thread and retention criteria. |
| U190 · Spacer matching | With that pitch and an exact 4 mm screw, the [grip interval](stack/stack.rs) is 3.28–3.40 mm. Matched E5 spacers cover tab thicknesses only through 1.72 mm. | A 1.76 mm tab is outside the range. Check three-seat coplanarity, Hall position and driver access. |
| U191 · Reject single-axis moves | The [C42 fixed-Y option](register/controls.tsv) exceeds 3 mm of trace. C45 moving only along X reduces the different-net gap, and Y alone misses the J3.4 angle threshold. | Retain all three controls and test coupled X and Y moves. |
| U192 · Rear placement | [C42 crosses its locked via](register/poses.tsv), C45 moves diagonally and D2 shifts 0.020 mm. Six track endpoints follow. | Keep every drill and locked item fixed. Carry the new geometry only in a disposable trial. |
| U193 · Coverage | [Three DRC runs, DFM and 22 layout checks](register/README.md) pass. All eight rear branches retain +0.175 mm coverage. The positive force branches grow by 0.724164 mm total. | Review the extra trace length and sensor noise. The three clock and 22 analog projections still clear +0.130 mm. |
| U194 · C42 alternative | Moving C42 0.054 mm right retains the [angular bound](regfit/limit.tsv) but leaves 0.147725 mm to the via. At 0.059 mm a [tested pose](regfit/right.tsv) fails the body screen. | Retain the leftward candidate for review. Avoid claiming an exact limit from isolated poses. |
| U195 · Local placement | All [44 comparisons](regfit/coverage.tsv) retain at least 1.000404611 mm at ±0.250° and 0.100 mm radial error per part. | C44/J3 still fails at 0.255°. Keep the placement hold. |
| U196 · C42 neighbors | [C42 to J10](regfit/fit.tsv) drops from 2.302830 to 1.732924 mm nominal. Original R43 mounts still miss 8 mm at C42, C43 and J3. | Check J10 separately from the 44 local pairs. Keep R43 findings specific to the historical assembly. |
| U197 · Registration | The [closest rear paste gap](regart/README.md) grows from 0.093615 to 0.155416 mm. Rotation alone first shows a contact at +0.108° in the sampled cases. J12.2 limits rear mask clearance at 0.096227 mm. | Retain fill and cap on all 1,328 vias. Separate mask and paste tolerances. |
| U198 · Panel control | [One combination](regart/counts.diff) loses its upper pattern. Restoring only C42’s earlier body position recovers it. | Keep the J10-only, nine-joint option for review. The 6 mm option with J10 and J15 deferred no longer fits. |
| U199 · Inspection points | With a 0.025 mm reserve, [two-point bounds](regart/limits.tsv) allow 0.126997 mm at C42.2 and C45.2 on paste, and 0.071140 mm at C42.2 and J7.2 on mask. | Apply only to rigid relative motion. Obtain process and measurement limits separately. |
| U200 · Hall datum | [WP2 geometry](matching/README.md) gives 6.30 mm from magnet face to die at nominal rest, 5.20 mm at nominal stop. | Preserve the die datum. Do not treat the donor sensitivity field as an absolute separation requirement. |
| U201 · Three seats | [One constructed stack](matching/results.txt) satisfies each grip and center height while tilting 0.2604°. | Check all three measured seats against one plane. Center height alone cannot establish fit. |
| U202 · Rear compensation | At nominal sheet and die rise a [hypothetical 0.10 mm shim](matching/README.md) plus the no-shim option covers 1.44–1.62 mm tab thickness with an exact 4 mm screw. | Thicker tabs need a different solution. Keep the H3, thread and retention holds. |
| U203 · Necessary moves | At ±0.250° the [fixed-X study](j3limit/required.tsv) requires at least +6, +13 and +19 µm in Y at C44, J3 and D3 for a 1.006505 mm gap. | Use the measured poses to choose a trial. Check the resulting solids independently. |
| U204 · Placement bound | [All 44 comparisons](j3limit/budget.tsv) clear 1 mm through ±0.320° with 0.100 mm radial motion each. A 0.327° pose fails. | C43 and C44 to the edge limit further gain at ±0.250°. Retain the process hold. |
| U205 · J3 withdrawal | In [historical R43](j3limit/README.md) the J3 gap is 7.211875 mm at the original mounts. The expanded housing path leaves 1.211878 mm at C40. | Preserve the separate 8 mm screen and review the forward six-support pattern. |
| U206 · Rear mask | [J12 moves left 0.100 mm and the J7 supply via moves right 0.100 mm](maskfit/README.md). Mask gaps increase to 0.188155 and 0.180562 mm respectively. | Preserve the locked ground via. Require review of the new J12 center at (125.9, 86) mm. |
| U207 · Plane comparison | [The supply pour](maskfit/supply.tsv) gains one center and 117 pairs at nominal geometry. The gain disappears with 0.050 mm erosion. | Do not assume improved electrical performance. Check the rim channel near RTD_RAIL_OK. |
| U208 · Standalone plots | [U208](maskfit/README.md) changes three pin drills and one via. Both rear layers clear 0.150 mm radial displacement. | Keep this as a separate control for checking the combined artwork. |
| U209 · J3 copper | The first clearance attempt left 0.1426 mm from J3.1 to a ground via. [Moving the via](relief/README.md) clears the six-layer conflict. | Move its connected copper too and keep locked routes fixed. |
| U210 · Inner bend | [RTD_SCK moves +0.023 mm and the In2 sense bend moves +0.012 mm](relief/edit.py) in Y. | Check projected returns separately from DRC. The larger clock move missed the front projection. |
| U211 · Drill margin | The [affected separation](relief/holes.diff) drops to 1.213255 mm against 1.200 mm. Positive force exposure grows to 0.608347 mm. | Keep the fabrication and noise checks open despite retained projection coverage. |
| U212 · Donor pilot | [The WP2 pilot](tapfit/README.md) is at +29.5 mm. A 1.50 mm drill depth in a 2.85 mm sheet leaves only 1.35 mm of web. | Confirm the actual web and depth convention before defining the tap. |
| U213 · Replacement coupon | Moving T3 to +28 mm removes 3.348511 mm³ of [modeled screw intrusion](tapfit/results.txt). Old and new pilots overlap by 0.038104 mm³. | Evaluate only a fresh coupon. Do not redrill the donor. |
| U214 · Spacer | [The relocated spacer](tapfit/README.md) has 3.50 mm to P0 nominally but only 0.049597 mm radial allowance inside the H3 rule polygon under assumed play. | Check bearing, seat and tool access. Reconcile M2 versus M2.5. |
| U215 · Merge | [8,447 item identities per board](joined/README.md) show disjoint edits to five footprints, 13 pads, 24 segments and three vias. | Require the exact contribution from each parent and reject overlapping edits. |
| U216 · Joint coverage | [Joined routing](joined/README.md) retains three clocks and 22 analog projections through +0.130 mm and eight rear branches through +0.175 mm. | Review the 0.172189 mm rim-to-rail gap outside those 22 nets. |
| U217 · Joint checks | [Three DRC runs, DFM, 22 layout checks and four comparison tests](joined/run.sh) passed on the trial. | Keep the order unchanged pending enclosure, electrical and assembly checks. |
| U218 · J12 withdrawal | [C75 clearance](joinfit/README.md) is 1.144049 mm with 0.500 mm added per face during a 30 mm lift. Adding 0.610 mm leaves 0.990548 mm. | Check actual latch travel and wire exit. |
| U219 · J12 mounts | On [R43](joinfit/clearance.tsv) the expanded path leaves 6.600875 mm to the power board at the original mounts and 9.100875 mm with forward supports. | Treat the altered mounts as a historical model only. |
| U220 · Joined artwork | [Rear paste and mask](joinart/README.md) both reach a 0.159439 mm minimum. The different-net rear paste gap drops to 0.330000 mm. | Keep all vias filled and capped. Review the 193 front contacts. |
| U221 · Paired motion | At ±0.050° and 0.050 mm translation [both rear layers](joinart/twist.tsv) retain at least 0.034575 mm. | Check registration separately on each layer. Use the rigid-motion assumptions only where justified. |
| U222 · Panel | The [joined panel check](joinart/README.md) reproduces the U198 result across 736 combinations and 32 sites. | Retain the nine-joint J10 option for supplier review. Keep manufacturing on hold. |
| U223 · Rim clearance | [Moving one back-layer bend](rim/README.md) increases RIM_SENSE separation from RTD_RAIL_OK from 0.172189 to 0.295820 mm. | Keep the 0.250 mm comparison and check noise during rail switching. |
| U224 · Rim coverage | [Independent rim projection](rim/rim-planes.tsv) finds 11 nominal gaps before and ten after. The previous 22-net screen excludes this net. | Track it separately. Retain the 0.200 mm terminal allowance for comparisons. |
| U225 · Rebuild | [Two identical builds](rim/README.md) preserve the drill file and five copper layers. The route grows by 0.255992 mm. | Check the affected back fill, additional fan proximity and actual return current. |
| U226 · Film extent | [C16 and U8 courtyard edges](seat/README.md) can reach the same location in separate permitted tab positions. | Include both packages in the E5 height calculation. |
| U227 · Film radius | A hypothetical [Ø18 mm disk](seat/README.md) covers the modeled envelopes with 0.906 mm or more to spare and stays 4 mm from the nearest WP2 pocket. | Keep the film off the seats. Check registration, material and adhesive. |
| U228 · Tilt | At 0.20 mm total film build [displaced supports](seat/README.md) leave at least 0.280 mm to U8 and 0.455 mm to C16. | This assumes the new H3 pilot and nominal M2 shafts. Thread and insulation approval remain open. |
| U229 · Pending Start | [Mid-poll reads](input/results.txt) admitted 40 of 40 challenged Starts on R8 and U152 after Back or a bus or configuration fault. | Keep this separate from a state transition or a power request. |
| U230 · Hall interval | [Presses during the next Hall transfer](input/README.md) still passed 10/10 times after Back on the earlier builds. | Include the interval through publication in the test. |
| U231 · Sampling guard | [The trial](input/sample.patch) blocked all 50 challenged reads while preserving the Stop controls and clean retries. | Check timing for valid inputs before considering adoption. |
| U232 · U4 centering | [Three paste openings](windows/README.md) move right 0.004394 mm. Minimum drill and land clearance becomes 0.100000 mm. | Keep full area as a control. Tangency still occurs at 0.100 mm translation. |
| U233 · Shared motion | [At 0.140 mm translation](windows/bounds.tsv) up to eight thermal vias can touch the original openings and six can touch the centered openings. | Count simultaneous contacts separately from individual possibilities. |
| U234 · Narrow openings | [0.840 mm squares](windows/README.md) clear both screens but reduce area by 12.89%. | Keep all vias filled and capped. Check alternatives that preserve nominal area. |
| U235 · Guarded diagnostic | The [two-patch diagnostic](samplebuild/README.md) passes all 46 host tests twice including sanitizers. Two INHIBITED builds match. | Preserve a distinct image identity for this timing trial. |
| U236 · Missed presses | In the [10 ms reader model](phasefit/README.md), all ten phases miss a 100 ms Start or Back press if outside reads resume at tick 435. | Measure task timing before using the guard. |
| U237 · Deferred knob | A [pending step](phasefit/results.tsv) survives a second of newer Hall samples. Post-publication opportunities every 20 ms recover clean Back and turn reads in all 20 cases each. | Bound pending command age independently. Leave task scheduling unchanged pending target traces. |
| U238 · Second rim route | [Five B.Cu segments](rimnext/README.md) change while the via and component positions remain fixed. Rail gap stays at 0.295820 mm. | Check increased route length and proximity to FAN_TACH. |
| U239 · Independent controls | [Trace-only, plane-only and paired changes](rimnext/cross.tsv) leave five, two and zero nominal rear gaps respectively. | Require review of four In4 windows at 0.195 mm clearance in place of 0.250 mm. |
| U240 · Residuals | [Three front and two In2 gaps](rimnext/rim-planes.tsv) remain at nominal. Rear uncovered area at +0.130 mm drops from 0.314791 to 0.120046 mm². | Keep the expanded comparison and bench review open. |
| U241 · U4 rotation | [Simultaneous rotation and translation](windowfit/limits.tsv) permit contact on the centered 0.900 mm grid. A 0.851 mm square clears the land by just 35 nm. | Check both land and drill limits. |
| U242 · Equal-area search | Only [one of seven rectangles](windowfit/README.md) on the centered grid with integer half-dimensions in nm retains 0.810 mm² and passes the combined motion screen. | Review the 0.960 × 0.843750 mm orientation. Swapping X and Y fails. |
| U243 · Fourth plot | The [exported rectangles](windows/README.md) retain 7.290 mm² total area with 3.613 µm modeled land margin and 4.031 µm to drills. | Review the reduced 0.440 mm stencil web and weaker pure X translation limit. |
| U244 · Age boundary | [Expiry trial](expiry/results.tsv) delivers all 20 steps at 99 ms and none at 100 or 1,000 ms, including across clock rollover. | Treat 100 ms as a trial assumption. |
| U245 · Direction reversal | [Expiring before cancellation](expiry/README.md) restores 20/20 fresh reversals after a stale turn. | Preserve individual timestamps and test mixed ages. |
| U246 · Queue cost | [440 sanitizer scenarios](expiry/README.md) pass across two versions. The host structure grows by 800 bytes. | Check memory and time spent clearing up to 100 entries under the lock. |
| U247 · Target replay | The [three-patch INHIBITED build](queuebuild/README.md) has separate host, source and paired target checks. | Keep the trial isolated. Physical timing, input handling and installation remain on hold. |
| U248 · Combined replay | The [combined board](union/README.md) compares all six copper layers with U240 and both masks, both paste faces and both drill files with U243. | Keep the isolated trials as controls. No transfer to the order or supplier package. |

## Revision identities

| Input | SHA-256 |
|---|---|
| Original order log through U26 | `531b44d5a23d0d22a9655e90b41ff6b672e1bdd15a565bccc62f9926d29ce5c5` |
| Original RFQ 03 quote-only archive | `8e496ef32ef50aff237feb4780daa034602fcaa299b82836aa8c59498809d09c` |
| Controller R8-VIA | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |
| UI-K3 | `6c56d55e49aab57f9a1e442295cd3f46e9f3c895fcc32295e9ea4c0e7dd9fefa` |
| Tab A1-Q1 | `5893738d9b5d4676f3735a627afae4935cf3321f162cc9fbd2f098b3e401e6e7` |
| U30 INHIBITED application | `abb6a135cfa1ef822eeb77fd35a9dd056337c3f2424fbf81d49a7f9beefea5ae` |
| U41 INHIBITED application | `c3929f1c7c0601d6364e42346ab789113c91b33cce5659eacd9afd02a3bcfff7` |
| U47 INHIBITED application | `d55cdbe8897110b0e62db191720e52894033b59836081cfef4a526a9d9336184` |

## Reproduce the review

Start in the integration checkout. The original Mac root must contain the unpushed order and board files. A clean clone alone lacks those inputs. The script checks the identities first, replays the historic controls on disposable copies, then tests the new work. The expected historical failures are confined to their respective controls. A mismatch stops the replay.

```sh
root=/Users/bennet/Desktop/temper
order="$root/worktrees/ps-unified/zapote/power-stage-120v/validation-results/08-manufacturing-package/native-21/owner-items/order"
sh docs/rfq03/check.sh "$root"
sh docs/rfq03/routing/check.sh "$root"
sh docs/rfq03/native/check.sh "$root"
sh docs/rfq03/native/power.sh "$root"
sh docs/rfq03/panel/check.sh "$root"
sh docs/rfq03/integration/check.sh "$root"
sh docs/rfq03/coverage/check.sh "$root"
sh docs/rfq03/trunk/check.sh "$root"
sh docs/rfq03/placement/check.sh "$root"
sh docs/rfq03/margins/check.sh "$root" --full
sh docs/rfq03/corridor/check.sh "$root"
sh docs/rfq03/mounts/check.sh "$root"
sh docs/rfq03/extended.sh "$root"
sh docs/rfq03/fasteners/check.sh "$root"
sh docs/rfq03/availability/check.sh "$root"
sh docs/rfq03/shortages/check.sh "$root"
sh docs/rfq03/fieldcheck/check.sh "$root"
sh docs/rfq03/j4hold/phase.sh "$root"
```

For the front-side control and chassis rebuild, append `--full` to the placement command. For the independent underside trial, run `sh docs/rfq03/placement/reverse.sh "$root"`. Both require the pinned `KICAD_DEV_CLI`. For fresh enclosure, RFQ body and expanded DRC checks, set `KICAD_DEV_CLI` as described in the [coverage replay](coverage/README.md) and append `--full` to the coverage command. The trunk command includes the earlier harness checks. Append `--full` to it to rebuild both sets of CAD measurements. For the additional sanitized host run, prefix the first check script with `RFQ03_SANITIZE=1`. For the two target builds, activate ESP-IDF 5.3.6 and append `--images`. See the [UI environment](UI.md), [KiCad and ngspice requirements](signals/README.md) and [CAD environment](mechanics/README.md). The supply check replays recorded observations. It does not reserve stock or refresh availability.

The original decision log is at `$order/ORDER-DECISIONS.md`. The earlier reviews are in `$order/review-rfq03` and `$order/next-rfq03`. For a future feasibility request, keep the prior `$order/review-rfq03/JLC-ADDENDUM.md` with the unchanged archive and the [new supply questions](parts/JLC-SUPPLY.md). Ask for tooling and panel disposition before committing to components. Reconcile the actual supplier previews, measured stack and instrumented diagnostic evidence against the same revision.
