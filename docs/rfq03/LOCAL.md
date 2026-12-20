# RFQ 03 local review · through U831

**Keep the quote unchanged and the boards disconnected.** Stage15b is the selected power board. Its J4 pin 1 supplies 15 V. R8-VIA expects BIAS_GOOD logic there. A straight cable is incompatible and opening that wire removes required feedback. The matching s57/U61 pin table belongs to a different power revision. The [decision log](README.md) records the distinction.

**20 December 2026 · [R43 interference and low-B PWM trial](bayfit/README.md) · U825–U831.** The filled outline intersects 54 R8-VIA parts and the J13 barrier. Moving the controller 2.5 mm forward leaves 53 conflicts. The separate [bench placement](bayfit/Temper-PWM-Placement-Study.zip) shortens the J4.8 to U2.2 path from 351.70 to 147.82 mm. [Drawing](bayfit/bay.svg) and [measurements](bayfit/fit.tsv). Keep the product cutout reserved. Native DRC, actual terminals, field and sequencer design, and tank exceptions remain open. No order or powered test.

**20 December 2026 · [Unified interlock and MPM-30-24](unified/README.md) · U815–U824.** The [483-part study](unified/Temper-Unified-Study.zip) has one routed board and two external contactors. [Desktop KiCad](unified/final.rpt) reports zero errors, opens or parity issues and 12 warnings. The headless CLI still crashes. [Placement](unified/layout.svg) adds 22% board area by filling the cutout. PS2 has 1.325 mm to the edge and 1.420 mm to R22–R25. Resolve enclosure fit, long control paths, 16 stricter tank-spacing findings, external wiring and shutdown sequencing. [DigiKey listed both supplies](unified/sourcing.md). Controller U21 remains three short. Keep the original J4 disconnected and purchasing, fabrication and powered tests on hold.

**20 December 2026 · [PS2 placement and signed current](recovery/README.md) · U807–U814.** The [MPM-30-24 placement](recovery/location.svg) preserves the sampled 4.3 mm return and 2.4 mm neutral paths. The [351-part layout study](recovery/Temper-PS2-Fit-Study.zip) has zero opens and matches 1,011 terminals. It omits the U806 interlocks. Native DRC crashed on both the control and trial. Resolve the fifth supply position, thermal limits, link fit and clearance findings before integration. Signed current caught 52/54 drive faults and also tripped on passive recovery. Keep it diagnostic only. Hold powered tests, orders and fabrication.

**20 December 2026 · [Bias power and shutdown timing](shutdown/README.md) · U799–U806.** The [483-part study](shutdown/Temper-Shutdown-Study.zip) changes five resistors. At 60 kHz, PS2 sizing needs 8.78 W against 7.26 W available at 76 °C local air and 3,000 m with reserve. The larger body overlaps J3 and L1 near PS2. In 122,400 all-off model starts, the latest 2.91 A crossing was 99.27 µs. A 1 ms delay hid 24 of 24 short fault packets. Leave U88 unblanked pending fault discrimination. No validated extinction bound or routed board. Hold powered tests and manufacturing.

**19 December 2026 · [Field loss and post-inhibit current](field/README.md) · U791–U798.** The [483-part study](field/Temper-Field-Study.zip) uses MPM supplies, revised coil protection and a separate CT pickup. Detected field loss clears stored commands. A masked dip can retain them. Ring-down can trip the latch, and a short on the pickup can hide current. No independent shutdown proof or start sequencer exists. [Verification and limits](field/README.md#replay) apply only to this schematic. Hold powered tests and manufacturing.

**19 December 2026 · [Two series contactors](series/README.md) added to the offline study.** The new [circuit sketch](series/sketch.svg) keeps PS2 on its thermal loop. A hidden K2 weld can energize BR1 on the first K1 closure. A field supply interruption alone can leave the latches set. PS1 and PS2 also need an altitude review. The [new archive](series/Temper-Series-Study.zip) has no start controller or routed board. Hold powered testing and manufacturing.

**19 December 2026 · [Channel B bus observer](channelb/README.md) added to the offline study.** PS1 now powers an isolated voltage monitor. The [fault screen](channelb/sense/README.md) found six divider faults that hide 170 V. A live zero crossing can also read low. Both outputs remain advisory. The [timing comparison](channelb/timing/README.md) shows why commanding both feeds open together cannot guarantee that bias outlasts the bridge feed. No interrupter is selected. Hold powered tests and manufacturing.

[KiCad and Atopile archive](channelb/Temper-Observer-Study.zip) · [Cache-free replay](channelb/README.md#reproduce) · [Stop and restart policy](channelb/policy/README.md). KiCad and Atopile matched 423 parts, 236 nets and 1,239 pins. KiCad 10.0.4 returned 72 warnings and zero ERC errors. No PCB was made. A weld hidden by false feedback can still permit a PS2 request in the model. Neither this study nor the earlier one replaces the quoted originals.

**19 December 2026 · [Discrete shutdown study](pivot/README.md) selected for offline development.** Freeze J4-L as a regression reference. The new power schematic adds local DIS control and PWM masking. Two supply branches are open. Independent source switches and the J11 sequencer exist only in models. A stuck authorization wire, a hidden trip or a late PWM high can still leave driver inputs exposed. Keep manufacturing and powered testing on hold.

[Open the source and KiCad study](pivot/Temper-Discrete-Study.zip) or [run the checks](pivot/README.md#reproduce). Two fresh builds matched 397 parts, 221 nets and 1,169 pins. KiCad 10.0.4 reported 69 warnings and no ERC errors. No PCB was produced. The part count excludes the independent cutoff circuit and external sensing.

With WINDOW withdrawn at the circuit, none of 672 gate-force cases exposed PWM at enabled driver inputs. Two faults produced 32 false reports. All 15 late forced-high patterns still reached enabled inputs during RUN. [The supply model](pivot/cut/README.md) and [bleeder checks](pivot/energy/README.md) give no safe shutdown or restart time. The matching controller, timing and off-state evidence remain outstanding.

**19 December 2026 · [J4-L](j4l/README.md) adds a hardware disable path to the recovered K schematics.** A persistent PWM high at the release sample blocked both legs. A high that begins after that sample can still pass. No driver output, shutdown time or energy isolation is proven. Keep the original boards disconnected and manufacturing on hold.

**19 December 2026 · [J4-J](j4j/README.md) adds a controller veto.** Both fourth-transfer withdrawals stopped before pad release. A later loss still permitted one release before same-tick inhibition. Keep manufacturing on hold.

**19 December 2026 · [J4-I](j4i/README.md) now checks six receiver pairs and both start windows.** The [coupled host test](j4i/firmware/linked.txt) exposed a late release that fooled the firmware for one poll while the local guard blocked the driver inputs. A shared sensor fault can still defeat both receivers. Neither PCB has been revised. Keep the original boards disconnected and manufacturing on hold.

**19 December 2026 · [J4-H](j4h/README.md) adds a local hardware supervisor.** J11 represents a two-pole held control. Each request consumes its authorization, including an aborted start. The new [event tests](j4h/replay.txt) found no stale reuse across 27,930 transitions. J4-H requires different hardware and a new startup handshake. It shares sensors and ground and has no routed board. Do not connect the original boards or release manufacturing.

The H exports matched at 1,947 pins. [ERC](j4h/erc.json) had no errors and 82 warnings. The [guard stress test](j4h/guard.txt) still found 375 admissions when shared inputs masked a trip. [Two short pulses](j4h/arm.txt) accumulated enough charge to cross the modeled arm threshold. The [host ID fixture](j4h/host/README.md) has no physical transport. It cannot stand in for the local supervisor. No powered tests or changes to owner firmware, original quote or baseline.

## Earlier trials

**19 December 2026 · [J4-G4](j4g/README.md) is a schematic experiment.** It checks both driver disable signals before reporting a grant and clears both guard memories on a watchdog trip. The [earlier J4-F layout](j4f/README.md) passed KiCad 10.0.4 DRC and parity. There is no G4 layout. External permissions and the arm source remain hypothetical. Shared false inputs can defeat the guard. Keep the actual boards disconnected and manufacturing on hold.

The [Mac replay](j4g/replay.txt) matched 473 components, 273 nets and 1,438 pins. The XML circuit evaluation agreed in 13,500,416 cases. Of 20,480 simulated trip demands hidden by a shared input fault, 750 admitted a driver input. The [firmware checks](j4g/host/README.md) used temporary host copies. The earlier 97-suite review was not rerun.

## 18 December 2026 · Earlier local result

**J4-B is a separate power-board trial.** It preserves the unmodified R8-VIA controller. [The proposed interface](j4single/README.md) replaces the 15 V export with supervised feedback and requires two local clock edges before a fresh request. A stopped clock can still leave a window after the second edge. The local clock cannot expose an upstream monitor stuck healthy. The original stage15b pairing remains blocked.

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both identity checks verified all 69 inputs. The [original source list](originals.sha256) also matched. The controller study starts from the unchanged RFQ 03 R8-VIA. All modifications and image builds use disposable copies.

**All 97 suites passed in batches on 18 December.** The [joint record](receipts/README.md) verifies 429 expected observations and all 80 shared logs. The [controller replay](replayids/README.md) resumed after U199 and finished all 123 controller checkpoints. U217 and U225 matched byte for byte. All 17 INHIBITED image pairs matched. These results include deliberate failure cases. The release hold remains in force.

**Twenty-one additional groups cover U634–U721.** Run `sh docs/rfq03/directguard/review.sh` from the integration checkout. These [offline simulations and checks](directguard/README.md) are separate from the earlier 97 suites. To verify the board paths and resolved filter values, also run `sh docs/rfq03/biasmemory/native.sh /Users/bennet/Desktop/temper`. Neither replay builds a board or a target image.

**A recovered bias flag can release both local inhibits.** With PERMIT forced high, the [stage15b model](biasmemory/README.md) returns to a permissive state after a 25 µs fault. The [two-path trial](dualveto/README.md) retains the fault. It rejects the 60 µs mismatch when the timer works, but can admit matching false approvals or a late withdrawal. No physical restart or shutdown timing was measured.

**A guard can arrive early and still leave a pulse.** With loss 500 ns before the measured healthy grant, a 497 ns delay admits [4.5 ns of modeled permission](grantrace/README.md). The [direct guard trial](directguard/README.md) reduces that to 2.5 ns. No gate switching or current decay was measured. Treat the [clock window](pulsemerge/README.md) as a separate startup study.

**The 2 ms feedback decision remains unresolved.** In the [switched return model](gatecheck/README.md), a switched end resistor rejects both low paths failing open when the end control is independent. A common command to all three paths still reproduces the healthy readings. A withdrawal 0.5 µs before grant also escapes the scheduled samples. No qualified source, receiver or independent shutdown is available.

**Check J3 at one position.** The [combined fit test](fitjoint/README.md) shows why insertion at one displacement and adequate rear clearance at another can give a misleading result. The [translation search](fittravel/README.md) brackets a transition between +38 and +39 µm for one synthetic bore shift. Actual bore, post, solder and seating data are still needed.

### Latest controller trial

**J4.1 is isolated on the trial only.** The [new circuit and layout](j4split/README.md) route the input separately to J16. The old cable still fits and could energize the isolated pad. The existing boards remain incompatible. Require a keyed cable revision with empty cavity 1 at both ends, no bridge to J16 and a supervised source. The [return tests](j16return/README.md) also establish that the feedback pair cannot prove the integrity of the three main grounds.

| Review copy | What was checked |
|---|---|
| [U505 and U510](j4split/README.md) | Nine DRC and parity runs per copy. The second copy includes the J3 and U4 changes. Six copper layers per copy retain the isolated J4.1. |
| [U522](j16regen/README.md) | The synthetic sheet matches 345 symbols, 241 nets and 1,063 endpoints. Nine KiCad checks on U505 pass with that sheet. U559 supersedes the synthetic source check with Atopile 0.2.69. |
| [U528](j16parts/README.md) | Nine further KiCad checks pass after correcting 25 part numbers on both files. J16 is the 344th fitted part. The original front-only placement file is unsuitable. |
| [U531](j16gap/README.md) | Moving a rear bend removes the nominal gap beside a 3.3 V via. Nine KiCad checks pass. Terminal and expanded projection gaps remain. The final copy passes native DFM and all 22 layout checks. Its placements and IPC-D-356 match U528 byte for byte. |
| [U546](biasroute/README.md) | The revised trace removes the last nominal gap away from a readback via. Nine gaps near the vias and wider projection gaps remain. The original 56 clock and analog measurements match. |
| [U555](pinmodel/README.md) | The supply review checks 52 rows and rejects an unfitted C50 that passed the older layout and DFM checks. |
| [U561 and U570](sourceboard/README.md) | Two offline source builds compare 345 instances, 241 populated nets and 1,063 assignments. The second corrects the U22 manufacturer and data sheet with identical normalized CSV and netlist. Nine KiCad DRC and parity runs pass. The [resolved part map](netidentity/README.md) exposes 272 misleading library names. |
| [U573](sourceboard/README.md) through U579 | The local library resolves 345 missing definitions. ERC still reports 28 singletons, 56 warnings with all checks enabled and zero errors. Each of the [12 analog](openanalog/README.md) and [16 digital](opendigital/README.md) labels has a disposition. Passive pin types limit ERC coverage. |
| [U582](railsense/README.md) | The original modeled step to 3.14 V takes 1.743 ms to reach the nominal threshold. A different network reaches its tested thresholds within 671 µs. The full FMEA range and 1 ms shutdown remain unverified. Neither passive alternative is on the board. |
| [U588](fixturemap/README.md) | The J11.4 TX comment patch leaves firmware tokens unchanged. Checking USB polarity individually catches seven incorrect connections accepted by the previous verifier. |
| [U591](railwindow/README.md) | A different regulator divider and two precision channels cover both static bands under the stated assumptions. The worst margin over the 30 mV allocation is only 0.85 mV. |
| [U594](framespan/README.md) | All 499,392 matching startup cases and 840 simulated running faults pass with the revised timing. Withdrawal during a physical fault remains unmeasured. |
| [U595–U597](j3posts/README.md) | The KiCad end posts bend 0.300 mm on all six XH headers. Two possible straightened poses leave only 0.991125 mm to D2 and D4. |
| [U598–U600](tailmove/README.md) | Shifting both diodes 0.080 mm in board Y passes nine DRC and schematic checks, DFM and 22 layout checks. The same 56 clock and analog results and eight feedback projections hold. |
| [U601–U603](j3posts/README.md) | The same two poses give 1.071125 mm. All 32 projected rear pairs clear 1.010766 mm with 0.100 mm additional post error and ±0.500° under the stated model. |
| [U604–U605](reviewpair/README.md) | Two reproducible projects share 47 files and have different PCBs. The shifted review is the preferred fit experiment. Keep both away from manufacturing. |
| [U606–U608](postcheck/README.md) | The 80 µm shift clears 1.010765 mm to all four posts in an independent model. Both 48-file projects passed native identity checks. |
| [U609–U612](phaseorder/README.md) | Both sets of 499,392 simulated starts pass. The last falling edge has 149.2 µs of margin past the decision. Held HIGH still passes startup. |
| [U613–U614](u21reel/README.md) | All three exact DigiKey presentations showed zero units. U21 is still short by three. |
| [U615–U617](railbudget/README.md) | A conditional detector filter reaches 5 mV overdrive within 585 µs. The fitted U3, full temperature range and complete shutdown time remain unresolved. |
| [U618](receipts/README.md) | Both log formats passed and nine incomplete or altered records were rejected. |
| [U619–U621](pulseguard/README.md) | A pulse can replace the last rise in the older host model. U612 rejects the 2 and 22 µs cases. The 40 and 72 µs cases still admit startup at some thresholds. |
| [U622–U624](earlyframe/README.md) | The earlier cutoff allowed 130 µs of recovery. All 770 simulated trips latched within 670 µs. Both timing variants can accept each other's traffic. |
| [U625–U628](pulsetrain/README.md) | The trial rejects the earlier 40 and 72 µs failures. Repeated pulses and a longer disturbance can still allow false startup. The 60% input threshold is hypothetical. |
| [U629–U630](receipts/README.md) | The new joint audit checks host evidence across the two records. On the resumed controller run the U217 and U225 PCBs are byte-identical to the retained files. |
| [U631–U633](receipts/README.md) | Full controller replay complete. The U531 and U546 projects matched the independent copies. All 97 suites passed in batches, including 17 pairs of matching images. |
| [U634–U637](capture/README.md) | All four delayed confirmation options miss the 2 ms deadline. Two longer pulses satisfy even the eighth edge. |
| [U638–U640](xhfit/README.md) | A 0.04950 mm spacing-vector error defeats ideal rigid insertion. Separate templates check bore fit and installed J3 rear clearance. |
| [U641–U643](reelreview/README.md) | U21 still needs three base devices. An expired HIGH on P14 can look like a watchdog fault at 50,001 µs. The proposed commissioning correction requires an independent observation. |
| [U644–U647](capture/results.txt) | The three-pair timing trial accepts 998,784 weighted starts. A separate count catches transitions missed at 10 µs. All 1,195 simulated running faults expire within 700 µs. |
| [U648–U652](risecheck/README.md) | The timing change eliminates the earlier false admissions. Two thresholds also reject the new pulse cases, but all 18 stepped disturbances pass. The falling-edge allowance is only 1.788 µs in the load trial. |
| [U653–U655](wholeframe/README.md) | The fixed-network model carries both capacitor voltages through two cycles. Tighter rise spacing rejects all 202 original step cases, but all 202 retimed cases pass. |
| [U656–U658](fitpose/README.md) | A yaw and translation search covers all 31 posts. The diagonal hole shift defeats every rigid pose across six synthetic rows. |
| [U659–U661](watchtrace/README.md) | An independent U21 record must have one compatible assertion time for both intervals. The evaluator agrees with 13,500 enumerated cases. No physical record is available. |
| [U662–U668](returncheck/README.md) | A modeled current check detects retimed forcing with one failed contact. Both low paths opening together and a loss at 1,999.5 µs still pass. |
| [U669–U670](gatedframe/README.md) | The switched end path preserves timing with up to 1 µs one-sided contact skew. A 10 µs interval can miss the first falling deadline. |
| [U671–U673](gatecheck/README.md) | A 23 µs current interruption rejects shared openings with independent end control. Common commands and late loss remain exposed. |
| [U674–U675](fitjoint/README.md) | With a synthetic +0.050 mm shift, J3 can pass two separate screens at different positions. Every common pose falls short of the 1 mm rear requirement. |
| [U676](gapframe/README.md) | The modulated return adds up to 100.840 mV at the pin when restored. Less than 2.863 mV remains by fall three in 14,745,600 paired comparisons. |
| [U677–U679](biasmemory/README.md) | A fresh export verified the selected paths. The 10 kΩ and 1 nF filter responds to pulse spacing. Model recovery can clear DIS without a new command. |
| [U680–U684](dualveto/README.md) | 101 XSPICE trials at two time steps test retained withdrawal, failed paths and unmatched approvals. The late-loss example still passes when the guard arrives 10 ns after the request. |
| [U685–U686](fittravel/README.md) | 17 synthetic fixtures and 397,800 lattice decisions check a common insertion and clearance position. Exclusion at +39 µm uses a bound independent of yaw. |
| [U687](u21-refresh.tsv) | The 20:21 UTC JLC live model query for TPS3823A-33DBVR with minimum stock zero returned zero for both the exact and G4 variants. Keep the [original demand](lotcheck/balances.tsv) and separate lot review. |
| [U688](dualveto/review.sh) | Two runs of all 15 groups produced identical logs. The original RFQ and the 97-suite record remain unchanged. |
| [U689–U698](pairvote/README.md) | Requiring both approvals at each veto rejects lone commands. All 298 histories agree at both time steps. Delayed withdrawal still permits brief grants. |
| [U699–U705](clockbounds/widths.cjs) | Checking minimum and maximum duration rejects all 125 ns test cases. A 182 ns waveform still passes. |
| [U706–U708](clockbounds/relative.cjs) | In 10,381,770 grant-relative cases, extra sampling cannot cover a loss arriving after the decision. |
| [U709–U711](grantrace/README.md) | Moving the simulated fault with the healthy grant leaves 42 transients across 60 withdrawals. A guard arriving 3 ns early can still allow a 4.5 ns pulse. |
| [U712–U714](levelwindow/README.md) | A missing LOW can merge two HIGHs without tripping 0.90 V. A short LOW can leave enough charge to disguise an invalid HIGH. |
| [U715–U717](pulsemerge/README.md) | A hypothetical 0.54–0.56 V ceiling separates all 6,912 paired histories. The smaller modeled margin is 8.65 ns before comparator or trip delays. |
| [U718–U720](directguard/README.md) | Adding the guards at both contributions shortens full pulses by 2 ns where compared. Six partial transitions remain distinct from full suppression. |
| [U721](u21-2354.tsv) | The JLC model query at 23:54 UTC returned zero for both U21 codes. No order or substitution. |
| [U722–U727](j4receiver/README.md) | The J4-A trial removes the 15 V export. A 47 kΩ bridge can still produce false confirmation. |
| [U728–U731](j4owner/README.md) | J4-B adds two clock stages. The 1,113 pins match. A C173 placement check reproduces and rejects a CT_MON short. |
| [U732–U733](j4single/edges.txt) | Both a stopped-low clock and a lone rising edge fail the settled model. Finite bursts remain unresolved. |
| [U734](j4single/j4-b-drc.json) | J4-B full DRC found zero violations, opens or parity issues under the project rules. ERC has 68 warnings including five new isolated labels. |

The [compiled trial PCB](sourceboard/trial.sha256) has SHA-256 `e9875429f8a6d2eb3fc9143f3aef6f16053d9ba0a726d698dcd44c886a00345e`. Two complete source replays using the retained U546 routing produced identical review directories. Keep these files out of production. Set `RFQ03_CONTROLLER_REVIEW` to a new absolute directory to keep the [intermediate U531 copy](j16parts/README.md). Use a different new absolute `RFQ03_BIAS_REVIEW` during the extended replay for U546 and follow the [separate compiler instructions](sourceboard/README.md) for the compiled board and sheet. Offline package lookup alone did not disable telemetry. The compiler runner verifies opt-out in a private home and blocks Python socket calls.

### What still blocks release

**Do not build or power the current pair.** The next design decision is the supervised feedback interface. Leave stage15b selected while a revised design is evaluated. A matching connector drawing alone cannot close this item.

| Area | What the local checks established | Evidence needed to close |
|---|---|---|
| Selected J4 | [No passive remap](biaspath/README.md) preserves all 16 roles. Inverting TP18 misses PERMIT and supervision. | A revision-specific logic return that rejects missing supervision, loss of bias and unintended coupling, with controller input limits and partial-power behavior verified. |
| U61 alternative | [The U61 rebuild](u61path/README.md) shows that a 47 kΩ bridge can imitate good feedback at 50 µs and 2 ms. A [new return circuit](edgewire/README.md) and [timed observer](edgeframe/README.md) reject the single rise. The [charged-wire trial](wireloss/README.md) exposes a slow transition at both existing NAND inputs. | A keyed two-board revision with a qualified transmitter, independently effective local disable and verified logic thresholds, slew, loading, partial power and fault response. Keep stage15b selected pending a separate decision. |
| Local inhibit | [The original bias path](biasmemory/README.md) can release after a transient. A [latched trial](dualveto/README.md) blocks some failures, including loss of either authorization guard. | Establish independent sources, loss detection, controlled rearm, pulse capture and physical withdrawal limits. Reject common false commands. |
| Feedback handoff | The [startup trial](edgebind/README.md) refuses missing readers and stale observations. A [second check](runproof/README.md) blocks six faults before release. All 855 running faults latched in the host model. The [shorter waveform](framespan/README.md) reduced the longest sampled withdrawal from 1,040 to 700 µs. The [reordered waveform](phaseorder/README.md) reached 690 µs in 800 simulated trips. The [earlier cutoff](earlyframe/README.md) reached 670 µs across 770 simulated trips. A [burst](pulsetrain/README.md) can pass startup, and a fault during release can still expose the outputs. | Implement independent shutdown, capture and freshness checks. Establish a valid fault-latency limit and demonstrate compliance even through loss of control software or a shared clock. |
| Stop | [No spare J7 pin or second Stop contact](stopchannel/README.md) exists. A [separate lower-impedance pair](stopfast/README.md) catches a 4 µs opening at 10 nF per terminal in the model. The 30 nF control misses. | A second contact, keyed wiring, measured cable and comparator limits, independent latch and verified withdrawal. Check common mechanical failures and shorts that mimic release. |
| Rail supervision | The [U3 comparison](railsense/README.md) shows that scaling the existing monitor cannot cover the full fault band while preserving the regulator allowances. | Reconcile thresholds and ripple. Verify biased C19, detection at shallow overdrive and end-to-end withdrawal. |
| Reset and fault clearing | [Two timers](resetproof/README.md) reject observed interruptions. Both clocks running fast with false validity can admit early reset. The [1,100 µs wait trial](resetwait/README.md) removed 35 early requests across 1,000 scheduler phases. Five successful writes still failed to set Q under faults. | Demonstrate continuous health, independent timing, reset feedback and no automatic retries on real hardware. Verify fuse clearing, selectivity and thermal limits. The [fuse analysis](coordination/README.md) concerns archived s57 only. |
| Pan detection | The [U449 diagnostic](lockbuild/README.md) keeps unsupported requests at zero. [Full capture validation](pansense/README.md) rejects isolated and replayed CT edges. Fabricated fresh timestamps still pass. The reviewed coil CSVs contain no measured observations. | Obtain trusted capture timing and measured pan and empty-coil data. Qualify a distinct pre-start detector and its fault behavior. Unbound startup stays in FAULT. No heating was demonstrated. |
| J16 interface | The [J16 body and inward exit](j16fit/README.md) clear a historical enclosure. The [original filter](j16limit/README.md) meets the timing screen at 4 nF feedback and 13 nF tied under the stated load model. [Reducing C97](j16filter/README.md) sacrifices pulse rejection. A shared remote return can mask an open lead. A floating output can still report signal with all three J4 grounds missing. | Establish the actual transmitter, validated receiver bias and timing, independent return and fault protection, mating order and full enclosure and harness fit. |
| Fabrication | [U510](j4split/README.md) retains 166 front mask and 154 front paste contacts across 1,334 vias. [U4](u4print/README.md) has 24.522 µm centre-based registration reserve under the stated local error allowance. Web falls to 311 µm. | Confirm fill and cap, registration, stencil radius, transfer and the full assembly process. Avoid inferring production capability from DRC. |
| XH seating | [Twelve bent post models](j3posts/sections.tsv) cannot fit as rigid solids. The two-axis J3 pose screen clears 1.007017 mm at ±0.500° only if both outer axes stay within 0.100 mm. | Confirm finished holes, insertion, post deflection, registration, solder and plug movement. Apply the [joint insertion and rear check](fitjoint/README.md) to measured envelopes at one pose. The two-axis condition is unmeasured. |
| Fit | [J3](j3gap/README.md) now has 9.507 µm above the 1 mm screen at ±0.250° and 0.100 mm radial variation per object. The [larger tab bores](tabbore/README.md) give 0.250 mm shaft clearance in 36 checks and 0.315 mm minimum tip clearance. Free play cannot ensure registration. | Confirm real J3 placement and cable movement, H3, H5, P04 clearance, service access and fastener retention. The +0.500° J3 example with only pin 1 constrained still fails. |
| Parts | [U21](lotcheck/README.md) is short by three devices before loading losses across 124 setups. The [three DigiKey presentations](u21reel/README.md) each showed zero units. The [supplier draft](parts/JLC-SUPPLY.md) covers the exact parts and all 31 land centers. | Refresh inventory, verify full lots with loading allowances and confirm production overlays. U21 G4 requires approval. No supplier has been contacted by this review. |

### Detailed local evidence

| Check | Earlier result | Latest result and limit |
|---|---|---|
| [Return projections](joined/README.md) | 16 UI, 7 J7 and 38 RTD nominal gaps at their respective controls | Zero on all three through +0.130 mm. All 22 analog projections retained. Maximum RTD distance to a shared ground at a reference change falls to 3.551408 mm in U357. |
| [Rim sensor](dualroute/README.md) | First rear miss at +131 µm on U324 | Clear through +141 µm across 568 comparisons including the empty In3 control. Front and In2 first miss at +142 µm, rear at +146 µm. |
| [U4 stencil](stencilreserve/README.md) | [Earlier shaped openings](scallop/README.md) had 20.497 µm minimum reserve under the board-centre model | At least 29.262 µm before the local allowance, 4.262 µm after 25 µm local error. All nine areas stay at 0.810000 mm². |
| [J3 and adjacent parts](j3limit/README.md) | U193 guarantees 1.000405 mm at ±0.250° and 0.100 mm radial motion each | The revised group clears 44 comparisons with at least 1.006508 mm under the same assumptions. At ±0.320° only 1.000070 mm remains. A 0.327° pose fails. |
| [Historical R43 chassis](j3limit/fit.tsv) | 8 mm project screen | J3 has 7.211875 mm at the original mounts and 9.711875 mm if all six supports move forward 2.5 mm. Applies only to the s57/U61 overlay. |
| [J12 and J7](maskfit/README.md) | Rear mask gaps of 0.096227 and 0.101692 mm | 0.188155 and 0.180562 mm after moving J12 and the J7 supply via. J12 shifts 0.100 mm from the agreed center. [Expanded withdrawal](joinfit/README.md) leaves 1.144049 mm to C75. |
| [Via and paste contacts](dualroute/README.md) | 198 / 186 on U126 and 180 / 168 on U295 | 166 / 154 on U357, all front. Keep all 1,335 vias filled and capped. |
| [UI input recovery](firmware-audit/README.md) | Back asserted for 1,514 stale observations with repeated misses. 30 of 50 stale knob steps accepted. | Zero for both cases with the isolated patch. A fresh press still registered. Require review before changing firmware. |
| [Hardware fit](fasteners/README.md) | Ten missing courtyards resolved on individual board copies | A1-Q1 and the WP2 cap-only coupon differ by 1.50 mm at H3. [Screw tip clearance](stack/README.md) falls to 0.14 mm against 0.30 mm required even if aligned. The R43 H5 model and BOM disagree by 0.6 mm. |
| [Panel separation](joinart/README.md) | 21 or 27 joints after separation | Nine if the supplier can support independent cuts and a 4 mm upper web. No fixture or process approval. |
| [Parts](lotcheck/README.md) | The earlier [record](stockroute/README.md) covered 107 exact codes out of 110 | The 18 December check covers 109 before losses. No lot is reserved. |

**The [revised U4 stencil](stencilreserve/README.md) preserves the area of all nine openings.** With a 25 µm local error allowance, the minimum under the three-mark model rises from 5 to 14 µm. Under the board-centre model the new minimum is at least 4.262 µm. These are geometric bounds. The supplier still needs to confirm registration, cutting and paste transfer.

**The [U431 INHIBITED image](panbuild/README.md) includes the detector-loss change.** In the [C1 host comparison](panloop/README.md) it withdrew the command on the first failed update in all 36 simulations. In HEATING, twelve earlier cases kept a request active through the loss. A separate [entry trial](panready/README.md) prevented a 5% software request in all twelve cases with missing detector inputs. Both handles can still be present when a measurement is impossible.

**The [Stop flag](stopcapture/README.md) and [capture identity](panfresh/README.md) experiments are host-only.** Polling the flag catches 1,000/1,000 modeled 12 µs pulses and 988/1,000 modeled 4 µs pulses. It costs 20 µs of modeled Start timing allowance and cannot detect a stuck-high pin. Checking the identity and timing of a completed observation blocks sixteen false confirmations. A stale count labeled as a new capture still passes.

**Detector failure could leave a request active.** In the [host replay](panfault/README.md), simulated positive pan observations surround a missing timer, missing capture setup or refused pulse. During nine HEATING interruptions the previous code issued 66 nonzero software commands. Treating a detector failure separately from a valid negative reduced that to zero. The power service remained unbound. The [replacement trial](panreturn/README.md) also blocks a return to PREHEAT at or after the three-second limit. Three stale matching observations can still pass.

**A second Stop read catches a single false release.** The [same-pin trial](stopread/README.md) recovered 10/10 short presses when the first read alone was wrong and fixed an unlocked Start timestamp reset. Both reads can still miss a short press or a persistent false release. A failed extra transfer also cancels a request without a press. These changes remain host experiments.

**The earlier U357 stencil left six drills with 5 µm of modeled reserve.** The [inspection list](maskpriority/README.md) includes two secondary pad contacts that a count of unique vias misses. With 50 µm allowed at each front mark and 25 µm local error, as many as 357 front vias can contact mask openings at a single pose and 345 can contact paste openings. Supplier registration and process evidence remain outstanding.

**The [blower retry fix](blowerretry/README.md) prevented PREHEAT after a refused retry.** With simulated successful startup and positive pan inputs, a prior detection left a running timeout and up to two previous positives. If blower permission returned by the next control update, 12 of 21 transient refusals reached PREHEAT. The trial clears those fields and completes the refusal. Zero of 21 reached PREHEAT and a fresh press still worked. All 92 cases reproduced three times with separate build directories.

**The [native detector](panpath/README.md) cannot validate a positive pan on these images.** [U373](panpath/target.tsv), [U394](retrybuild/target.tsv), [U431](panbuild/target.tsv) and [U449](lockbuild/target.tsv) omit the initialization functions and refuse legacy pulse requests. In the simulated successful startup comparison, the native wrapper returned absent 501 times before timeout. The actual unbound startup fails self-test before detection. No test established heating or qualified a pan sensor.

**The [combined host changes](requestguard/README.md) block a Stop already observed during Start handoff.** A reported GPIO failure also withdraws the application request in all ten [one-poll challenges](stopage/README.md). A falsely high Stop bit with clean readbacks still misses all ten. A [button-age check](entryage/README.md) cannot reject unread inputs or preemption after the check. Delaying the control task by 120 ms extends simulated withdrawal to 121–130 ms. U394 includes only the blower change on top of U366.

**The [Start handoff replay](handoff/README.md) found a remaining race.** With a simulated successful startup, a Stop just after the last pin sample can leave a 5% pan detection request outstanding until the next 10 ms control update. Requiring two independent observations moves that race to the second read and loses short presses. Keep those four experiments on the host. With the actual unbound PWM check, all six variants stay in self-test fault even through repeated Back. The simulated outputs remain inhibited. No power was delivered or measured.

**J3 and J12 remain on hold.** The [combined trial](joined/README.md) passed three KiCad runs, DFM and 22 layout checks. The two edits combine without overlapping changes across 8,447 item identities. [J3 routing](relief/README.md) leaves 1.213255 mm at the affected drill pair against 1.200 mm required. Both positive force and external negative sense exposure to digital routing increase. The rim channel is outside the 22-net test. Test sensor noise and confirm actual placement, plug travel and wire exit.

**The [combined controller](dualroute/README.md) now clears the rim projection through +141 µm.** Shifting three rear junctions moves the first rear miss from +131 to +146 µm. Front and In2 first miss at +142 µm. The new path runs 0.133099 mm farther within 1 mm of FAN_TACH. The [R86.1 via move](maskreserve/README.md) improves drill clearance to the mask while adding 0.239200 mm to ct_mon. Three clock and 22 analog results match the previous trial. Check actual noise and timing before adoption.

**The [seven added ground vias](clockstitch/README.md) shorten the distance to a shared ground at clock crossings.** Across the 20 vias changing reference groups, RTD falls from 7.034640 to 3.551408 mm maximum and UI from 5.894065 to 3.172697 mm. The largest distance across all 24 vias is 4.426621 mm at a transition that keeps the same reference. All fourteen 3.3 V erosion comparisons retain their connected pairs. The trial passes three KiCad checks, 22 layout checks and DFM. The [plotted ground paths](stitchpaths/README.md) have room for 0.150 mm wide routes on all 40 approaches. Sixteen paths shorten and 24 retain their lengths. Only 17 reach the nearest shared via directly from the trace. Actual impedance and sensor noise still need measurement.

**All 40 [clock approaches](stitchmargin/README.md) admit 200 µm paths in the tighter model.** This uses 50 µm fill retreat, 24 µm radial drill error and endpoints 275 µm from the stitch centres. Three paths need a different approach angle. At 201 µm two fixed anchors fail. These tests do not establish the impedance of a physical return path.

**Keep the [placement changes](placementdelta/README.md) with the trial.** The original 343 rows reproduce exactly on R8-VIA. The revised board would need twelve updates, including moving C42–C45 and D2–D5 to the back. U325 and U337 give identical placement results. Confirm polarity, underside rotations, connector positions and the assembly sequence before any order change. The [rear polarity check](backpolarity/README.md) verifies all 16 pad identities and four cathode marks locally. The supplier preview remains open.

**Five more via moves improve mask clearance.** The [32-move trial](masktrial/README.md) retains the prior 27 and adds five near openings. All 141 proximity comparisons matched the prediction. The old [22-move control](frontdrill/README.md) passed DRC but reopened an RTD_SCK gap at +125 µm. The latest trial retains three clock and 22 analog projections, including after the separate fan via shift.

**The [U337 controller](dualroute/README.md) preserves 0.81 mm² per opening.** Before the U426 revision, its exported U4 shapes retained 20.497 µm at the land and 20.906 µm at drills under ±0.050° rotation and 0.050 mm radial motion. The earlier [corner model](fillets/README.md) leaves a 28.075 µm minimum flat with 25 µm fillets. An additional 5 µm growth at each facing edge uses the entire 10 µm web reserve. Recalculate fillet limits for the revised geometry and confirm cutting and transfer. Among the 166 original contacts, 154 still touch paste and twelve fall between U4 apertures.

**Rotation materially changes the mask result.** The [combined registration study](maskangle/README.md) on U337 reaches 234 front overlaps at ±0.050° and 50 µm travel, up from 172 for translation alone. At the peak, 70 of 73 new contacts involve locked vias. The rear remains clear. The [seven trial additions](clockstitch/reserve.tsv) remain clear by at least 416.676 µm under that same motion. The resulting board has 1,335 vias. Keep all filled and capped. Obtain actual supplier registration, fill and cap data.

**Measure mask registration across the board.** On U337 a [50 µm limit at each fiducial](maskdatum/README.md) caps the rigid front-mask model at 172 overlaps. Checking only FID1 and FID2 allows 298 because the right side can move much farther. At 60 µm on all three marks the maximum rises to 186. Local distortion, drill wander and rear mask registration still need separate evidence.

**Local mask variation changes the result.** At 50 µm rigid residual per front fiducial, [25 µm extra radial error](maskerror/README.md) raises the maximum from 172 to 357. All 196 vias newly reachable individually are locked. The [U357 replay](stitchedmask/README.md) reproduces those limits with all 1,335 vias. None of the seven added drills contributes. The model counts worst-case geometric overlaps. Production defect rates remain unknown. Obtain local drill, opening and registration data for each face. Keep fill and cap on all vias.

**UI scheduling remains open.** The [compact queue](turntime/README.md) reduced ESP32-S3 UI state from 1,040 to 352 bytes. Its 100 ms lifetime and worst-case lock duration need review. [Staggering Hall polls](readphase/README.md) raises nominal traffic by about 5%. At the [113 µs modeled read offset](drift/README.md) with ±1 tick of adversarial jitter, 480 of 1,200 clean cases per action register on U260 and all 1,200 on U270. Some presses take 84 ticks. At ±2 ticks both versions lose all clean cases there. At 479 µs both capture all 1,200 at each tested jitter setting. All 7,200 Stop cases register in each version. Measure actual bus, publication and control timing before choosing a schedule.

**Keep Start gated through Hall publication.** A [host counterexample](earlyread/README.md) accepted Start in all 20 simultaneous lift and push cases when reading before Hall completion. A separate trial at the original 5 ms cadence drops all 160 tested residual turns after Stop, Back, failed GPIO or a push, while retaining 102 of 102 subsequent fresh turns. Review the intentional loss of push-and-turn input and the 15-poll release requirement. The [combined release trial](turnguard/README.md) also prevents 20 of 20 adjustments still visible at 99 ms after push release. It accepts all 20 genuine reversals. Intentional motion spanning release can be lost. The earlier two-tick timing failure remains.

**Reject both [slower polling schedules](jitterguard/README.md).** Seven ticks captured all clean actions at the 113 µs offset with ±2 ticks of jitter, but the API admitted Start in 60 of 70 pre-sample lift cases, up from 37. The last admission moved from four to six ticks after lift. The [new diagnostic](releasebuild/README.md) retains the existing cadence and cancels unread Start at the first sampled release. This removed 70 of 70 stale reads while preserving 70 fresh presses. It can lose short taps and does not fix pre-sample lift exposure.

**The early Start trial recovers valid presses within a narrow window.** At a 113 µs read offset, [waiting for Hall publication](startwindow/README.md) and [checking the buttons again](startconfirm/README.md) raises capture from 0/190 to 190/190 with 1 µs wake delay. All 950 separate Stop cases pass. The second check blocks three late button changes and five injected faults, adding 30 µs in the model. At 70 µs of wake delay, all 190 Starts are missed again. A lift after Hall or Stop, Back or release after the final snapshot can still allow Start. Keep these INHIBITED diagnostics isolated. Verify scheduling and bus timing on hardware before considering adoption.

**Retain both [post-Hall GPIO reads](lastread/README.md) for evaluation only.** U366 rejects six held changes, three short pulses and six injected faults. A change between observations can still escape. At the same 113 µs offset, 190/190 Starts register with 59 µs wake delay and zero with 60 µs. The [timing search](handoff/counts.tsv) finds no fixed sequence of 2 or 3 ms gaps that covers all 27 three-interval challenges within a 35 ms confirmation window.

**Include U8 in the film clearance check.** A hypothetical [Ø18 mm insulating disk](seat/README.md) at the Hall axis clears U8 by 0.280 mm and C16 by at least 0.455 mm at 0.20 mm installed build under the modeled support displacements. The model assumes an aligned new coupon. Electrical insulation, materials and adhesive remain unverified.

**Check mask and paste independently.** With ±0.050° rotation and 0.050 mm radial translation, [each rear layer](joinart/README.md) retains at least 0.034575 mm. Different-net rear paste clearance at rest drops from 0.345 to 0.330 mm. [Two-point limits](joinart/limits.tsv) assume rigid motion. One upper pattern remains lost relative to U168 across 736 panel combinations. All eight sites in the J10-only sequence remain viable in the model.

**Use a fresh model for H3.** [Relocating the pilot to +28 mm](tapfit/README.md) eliminates screw intrusion into a simplified A1-Q1 slab. The old and new bores overlap. Do not redrill the donor. At nominal sheet and die rise, the [rear shim trial](matching/README.md) covers 1.44–1.62 mm tab thickness with the exact 4 mm screw and the one-pitch assumption. Check all three seats, screw size, axial clearance and retention.

**Avoid regenerating the order from native fields.** The [metadata review](fieldcheck/README.md) found 25 drawing-number differences across 343 fitted controller references. Updating only the copy preserved 240 nets, 1,061 schematic nodes and identical IPC-D-356 data. Eight other display aliases remain separate.

**The selected board pair still fails the J4 test.** The original [feedback leakage model](j4hold/README.md) applies only to archived s57 and RFQ 03 R8-VIA. [U458](u61path/README.md) independently checks the U61 rebuild. In that model a 47 kΩ bridge could mimic the expected feedback at both sample times with U40 low. The host model did not demonstrate gate drive. Keep the hardware inhibit and evaluate any replacement pairing independently.

### Verification record

The current [collector](local.sh) covers 80 host suites plus 17 target configurations. All 78 independent host suites and the fresh power replay passed in batches. The [compiler check](sourceboard/README.md), geometry tests and collector controls also passed. All 17 INHIBITED target configurations reproduced their paired images. The resumed controller replay and [combined audit](receipts/run-20261218.tsv) passed. The [dated digests](receipts/record-20261218.sha256) identify the retained reports. The separate U605, U608, U612, U614, U617, U621, U624 and U628 checks passed outside the 97-suite collector.

#### Previous record through U534

The earlier audit covered 88 suite logs in batches with the image option. This pass ran five new host suites and the new controller checks separately against the verified U357 replay. It checked the prior 83 logs by hash, appended the new controller evidence to a copy and verified the combined record. This preserves earlier measurements without claiming that all suites ran again from scratch. The earlier logs include the combined controller replay, two-thread timing test, state machine handoff and latest INHIBITED builds on pinned inputs. The strict failure counts as a reproduced negative control. The combined record includes 18 RFQ checks, seven stable power-board trials, the extended controller studies and seventeen successful firmware configurations. Each firmware configuration passed 46 host tests normally and with ASan and UBSan. Each pair of ESP32-S3 INHIBITED builds matched byte for byte within the pair. The [original](images.sha256), [freshness](firmware-audit/images.sha256), [publication](samplebuild/images.sha256), [queue](queuebuild/images.sha256), [compact queue](turntime/images.sha256), [staggered polling](phasebuild/images.sha256), [cancellation](cancelbuild/images.sha256), [push release](guardbuild/images.sha256), [raw Start release](releasebuild/images.sha256), [demand sampling](demandbuild/images.sha256), [100 µs expiry](agebuild/images.sha256), [publication wait](wakebuild/images.sha256), [post-Hall GPIO](confirmbuild/images.sha256), [two GPIO reads](lastbuild/images.sha256), [blower refusal](retrybuild/images.sha256), [detector loss](panbuild/images.sha256) and [detector admission](lockbuild/images.sha256) trials have distinct application hashes. The unchanged transport fixture lacks the target semaphore API. A separate sanitized two-thread fixture exercises that path. No device was flashed.

The host-only record passed all 71 suites. The [log audit](receipts/audit.rs) checked the batch logs against the [expected evidence](receipts/markers.tsv). The [collector fixtures](test-collector.sh) also checked serial and parallel ordering, failures in independent groups, reused output directories and altered reports. A pass means the expected result was reproduced, including known failures of fit, feedback or stock. The run did not order parts, install firmware or qualify hardware.

## Earlier controls through U137

The [mount trial](mounts/README.md) cleared all ten missing courtyard warnings and passed 18 checks and 56 artwork comparisons. The [U34.6 drill-to-mask gap](stencil/summary.txt) changed from −0.025 to +0.131215 mm. U135 cleared J7_SCK at the cost of 0.650679 mm of trace and left 38 nominal [RTD_SCK gaps](j7/gaps.tsv). The newer trial above supersedes that layout for review.

## U128–U129 comparison before the follow-up

| Screen | Starting point | U126 disposable controller | What still matters |
|---|---:|---:|---|
| [UI clock projection](returns/clocks.tsv) | 16 nominal gaps on four signal layers | 0 through +0.130 mm | 5.894 mm to the farthest UI return stitch. Measure noise during display activity. |
| [Analog projection](offset/planes.tsv) | 22 nets covered | All 22 retain +0.130 mm on front and In2 | RTD_SCK and J7_SCK remain separate with 38 and 7 nominal gaps. |
| [U50 pad 7](returns/gaps.tsv) | Drill center on land | Drill edge clears by 0.241859 mm | 198 other SMD contacts remain. Verify fill, cap and solder process. |
| [J3 to package](offset/budget.tsv), 0.080 mm each | 0.995875 mm | 1.006125 mm | Only 0.006125 mm above target. Fails at 0.100 mm per side. |
| [Analog drilled edges](offset/vias.tsv) | 1.207218 mm | 1.203102 mm | Reduced margin. The project screen is 1.200 mm. |
| [J3 to power PCB](offset/chassis/fit.tsv) on s57/U61 | 7.115875 mm at original mounts | 9.615875 mm with forward mounts | Original position misses the 8 mm screen. The alternative needs six shifted mounting features. |

The first five comparisons use U114 or its unchanged U100 placement as the starting point. The last row compares two mounting positions of the same shifted controller. Distances are geometric tests on local sources. They do not establish process yield, electrical isolation, operating limits or physical fit.

## Earlier checks exercised through U129

| Suite | Evidence and result |
|---|---|
| [coverage](coverage/README.md) | 18 fresh checks on the three quoted boards passed at project settings. Expanded rules reproduce 20 track warnings and 10 missing courtyards. The centered trial clears the 20. The remaining 10 are non-plated holes on UI and tab. The panel replay reproduced 110 archived stock observations. |
| [power](native/README.md) | Seven fresh stable DRC checks passed on separate trials. One was the s57 legend change, three were the s57 combined trial and three were the stage15b cleanup. The selected source still has its 15 warnings. Keep the 539 s57 legend conflicts and 27 assembly flags separate. |
| [integration](integration/README.md) | Matched 1,046 s57 schematic pins and 1,061 controller pins. All 16 historical J4 names agreed. The synthetic harness rejected 16 opens, 120 swaps, 120 bridges and three malformed records. It also rejected 234 unequal-net swaps applied to board and schematic together, 96 J4 mutations, crossed revisions and matching corruption on both ends. |
| [routing](routing/README.md) | Three refill round trips agreed. The R130 check rejected five altered geometry and plot records. |
| [harness](trunk/README.md) | Reproduced 146 records, 207 pairs and 13 poses. Connector and access holds remain. |
| [front](placement/README.md) and [margins](margins/README.md) | Rebuilt the placement controls, full CAD comparisons, original 0.080 mm failure and both R43 mounting patterns. |
| [controller](offset/README.md) | Rebuilt the route, failed-placement control and final trial. Stable 10.0.4 retained four project ignores. Both 10.99.0 passes had none. The trial matched the 22 layout checks, 5,694 plotted strokes, 1,328 via drills and 60 component holes. All 14 supply checks preserved exact U122 memberships and pair sets. The separate chassis replay measured the revised STEP geometry. |
| [offline](UI.md) | All 46 host tests passed normally and with AddressSanitizer and UndefinedBehaviorSanitizer. The Stop simulation caught 105 of 105 observed pulses across five phases. Historic controls intentionally reproduce earlier failures. The stage15b mismatch check succeeds only when it detects the conflict. |
| [images](images.sha256) | Two isolated INHIBITED ESP32-S3 builds matched each other and all four pinned hashes. The R8 compile guard rejected BENCH and COMMISSIONED. No device was flashed. |

## Run again

Start in the integration checkout on the Mac with the original worktrees. The [KiCad and CAD instructions](coverage/README.md) describe the required executables and inputs. Set `KICAD_DEV_CLI` to the pinned 10.99.0 executable. The coupon replay requires Rust, C++17, pdftotext and OpenCascade (tested with Homebrew 7.9.3). For all seventeen pairs of image builds also activate [ESP-IDF 5.3.6 with Python 3.12](UI.md).

```sh
root=/Users/bennet/Desktop/temper
logs=$(mktemp -d)
RFQ03_PARALLEL=1 sh docs/rfq03/local.sh "$root" "$logs/results" --images
cat "$logs/results/status.tsv"
sh docs/rfq03/receipts/check.sh "$logs/results" --images
```

For the complete [compiled and shifted review pair](reviewpair/README.md), retain U546 using `RFQ03_BIAS_REVIEW` in the command above. The separate offline compiler and fit run requires the dedicated cache and the two KiCad versions. Its result is outside the suite count.

The parallel option runs the power, controller and remaining checks in three groups. Omit `RFQ03_PARALLEL=1` for serial execution. Omit `--images` from both commands to skip the seventeen target suites. The [collector](local.sh) requires a new output directory, checks the hardware baseline at both ends and stores each suite's log separately. A failure remains visible, subsequent independent checks still run and the final exit status is nonzero. A missing baseline stops the run. The [collector test](test-collector.sh) uses disposable stand-ins to exercise failure propagation, reuse, log tampering and a failed baseline.

The [standalone geometry test](test-offset.sh) first reproduces the measured budget and then rejects seven changes to interval coverage, displacement limits and part identity. Run these fast checks without KiCad from the integration checkout.

```sh
sh docs/rfq03/test-offset.sh
sh docs/rfq03/test-collector.sh
```

## Joint review

1. Select a compatible board pair before creating any integration wiring. Keep the [J4 hold](interface/README.md) in force. Resolve [reset timing](history/README.md) and [fault clearing](coordination/README.md) for the selected design.
2. Check actual tolerance data against the J3 and drill margins. Review the forward mounts, cable travel, C53 routing departure, display, coax and two-sided process. Confirm the [remaining connector issues](connectors/README.md).
3. Reconcile the H3 pattern, thread engagement and H5 bearing area against the intended mechanical revision.
4. Recheck [U21 availability](lotcheck/README.md), exact lots, separate loading allowances and factory acceptance. Keep U21’s A suffix. Verify [U21 lead overlap](landrisk/README.md) and [U34 artwork](u34fit/README.md) on the actual process. The [sourcing questions](parts/JLC-SUPPLY.md) remain unsent. No substitution, reservation or purchase occurred.
