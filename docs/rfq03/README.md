# Temper RFQ 03 decision log · U27–U68

**Updated 15 December 2026 UTC · Low-voltage feasibility only.** The original root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks passed against all 69 inputs. The 120 V candidate and historical s57 work are outside this quote. No conclusion transfers between them.

**Keep stage15b and R8-VIA disconnected.** J4 pin 1 is a 15 V supply on stage15b and a BIAS_GOOD logic input on R8-VIA. A straight-through cable is incompatible. Leaving the contact open loses the required feedback. The [J4 comparison](interface/README.md) is a separate cross-board check. RFQ 03 includes only the controller, UI and tab.

**Keep RFQ 03 unchanged. Hold payment, allocation, substitutions and manufacture.** The last recorded JLC check showed zero stock for controller U14 and U21. The display still needs a physical fit check. The new diagnostic remains INHIBITED. No order, supplier message, device installation, physical test or release occurred.

**Use s57/U61 for further R8 evaluation.** The [source rebuild and revised-board check](integration/README.md) reproduced the corrected board and all 16 expected J4 assignments. Stage15b remains selected. Before integration, explicitly select the intended pair and review its own electrical, mechanical and protection evidence. The [fault-path replay](protection/README.md) found a gap in the reset timing evidence. The [reset history test](history/README.md) and [F2 study](coordination/README.md) explain why reset qualification and S33 remain open. The [two R130 route trials](routing/README.md) apply only to s57.

**Fresh KiCad checks.** All three RFQ units passed six checks each. The [warning review](native/README.md) separates the selected stage15b board, the archived s57 artwork, old panel results and current assembly flags. It includes [539 s57 silkscreen conflicts](native/s57-warnings.tsv) and two isolated power-board studies. Neither study is a manufacturing revision.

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
```

For the additional sanitized host run, prefix the first check script with `RFQ03_SANITIZE=1`. For the two target builds, activate ESP-IDF 5.3.6 and append `--images`. See the [UI environment](UI.md), [KiCad and ngspice requirements](signals/README.md) and [CAD environment](mechanics/README.md). The supply check replays recorded observations. It does not reserve stock or refresh availability.

The original decision log is at `$order/ORDER-DECISIONS.md`. The earlier reviews are in `$order/review-rfq03` and `$order/next-rfq03`. For a future feasibility request, keep the prior `$order/review-rfq03/JLC-ADDENDUM.md` with the unchanged archive and the [new supply questions](parts/JLC-SUPPLY.md). Ask for tooling and panel disposition before committing to components. Reconcile the actual supplier previews, measured stack and instrumented diagnostic evidence against the same revision.
