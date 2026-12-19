# J4-G4 · Feedback and shutdown study · 19 December 2026

**Schematic only. Keep the original boards disconnected. Hold fabrication, assembly and powered testing.** The selected stage15b PCB puts 15 V at J4.1. R8-VIA expects logic there. Opening the wire removes the feedback. The separate [J4-F board](../j4f/README.md) and this schematic address that assignment in experimental copies only. Their circuits differ. Never pair the F board with this schematic.

## What the circuit does

The [source patch](source.patch) applies after [F](../j4fowner/source.patch). The [eight moved endpoints](moves.tsv) and [75 additions](parts.tsv) describe the change from F. The final schematic has 473 components including six virtual ports. No external supervisor, cable or matching controller changes exist for these ports. No spare contact on J4 has been assumed.

| Circuit | Behavior and limit |
|---|---|
| U70–U73 | A second pair of flip-flops counts falling edges after request. Both branches still depend on the same clock, request conductor and final U65 grant. |
| TP101 and TP102 | Two hypothetical active-high external permissions feed separate buffer pairs U74/U75 and U94/U95. Both branches require both permissions. The wires upstream of the buffers remain shared. |
| TP103 and U76 | A rising external arm edge samples the common ready signal. The three external inputs have 10 kΩ pulldowns. With no supervisor they do not authorize operation. |
| U87–U93 | Readiness requires low J4.9, low U65 grant, all four incoming PWM signals low, both sensed driver DIS pins high and CLEAN high. This requires an idle interval before PWM is released. The current software does not implement this handshake. |
| U96/U97 and U77/U78 | Both memories clear asynchronously when either OK, POR, CLEAN or U58 CLRN is low. U58 incorporates watchdog and filtered mismatch status. Clearing a fault alone does not produce an arm edge. |
| U79 and U81/U82 | The inverted memory output forces both DIS pins high through added OR gates after U22/U23. The existing bias veto feeds those gates. Their additional delay and new failure modes need assessment. |
| U80 and U83–U86 | The other memory gates all four PWM paths. This logic shares the 3.3 V rail, ground and arm source with the DIS path. |
| U90/U91 and TP104–106 | The buffers observe the two driver DIS nets. Series resistors lead to two virtual observation points. TP106 is SELV ground. These taps cannot confirm gate voltage, switch state or residual energy. |
| U98/U99 and U56 | The return requires both DIS taps low, the inhibit released, the PWM pass signal, CLEAN and the U65 grant. U66 compares that drive with the grant upstream of the return resistors. It cannot observe an open or falsely driven cable. |

## What the tests establish

KiCad 10.0.4 [ERC](erc.json) has zero errors and 83 warnings. The 9 ground-pin and 62 isolated-label warnings from F remain, with 12 additional isolated unused logic pins. The replay checks identities and positions, including the existing ignored checks. No G4 PCB exists, so no G4 board DRC or schematic parity result exists.

The [export comparison](verify.rs) checks the frozen board source plus explicit deltas against Atopile 0.2.69 and KiCad XML. It checks 273 nets and 1,438 endpoints and reconciles MPNs and footprints. Atopile reuses a library part per footprint, yielding 255 misleading aliases. Component selection uses resolved attributes. Twenty-nine altered KiCad pins, five netlist mutations and one substituted MPN are rejected. A separate double bypass of CLEAN must also fail the gate simulation.

[Results](guard.txt) compare the [fault model](guard.rs) to a [second evaluation](schematic_logic.rs) driven by the actual XML connectivity and part identities. They use the same fault vocabulary and ideal device assumptions. The XML evaluation covers U22/U23, U56 and U74–U99. U51, U57, U58 and U65 outputs are independent stimuli. The two existing MOSFET inverters are idealized. The word “admitted” means at least one high driver input with DIS low on its leg.

- The 13,500,416 single-step cases cover 131,072 combinations of inputs and prior state under a control and both stuck levels at 51 sites. Some combinations are physically inconsistent or unreachable. Counts are neither probabilities nor a hardware failure rate.
- Of 13,078,528 demanded trips, 13,058,048 reached the guard and admitted zero inputs. The corresponding 26,116,096 immediate recovery steps also admitted zero with unchanged ARM and high commands. All 3,375,104 cases with both OK signals low blocked admission.
- In 20,480 cases a shared signal hid the sole trip. **750 admitted an input**, 150 each for OK_A, OK_B, POR, CLEAN and CLRN stuck high. Forcing both clears together can also defeat the design.
- In the control set a grant-only indication was high in 65,376 states with a missing memory or asserted DIS. The revised indication was high in zero such states and high in 160 valid states. A forced U79 complementary output, U98, U99 or U56 can still falsify the indication. A high indication does not authenticate the original command.

The [seven session tests](session.rs) use an explicit watchdog level and ordered threshold crossings. G3 allowed reuse of the arm after timeout. G4 consumes it when CLRN goes low. A delayed DIS observation can leave inputs admitted while the return is low. A mismatch crossing first withdraws the grant. A sense transition first can cancel that mismatch. Neither ordering establishes real shutdown latency. Normal request withdrawal alone still leaves the guard armed. Another request can reuse it. A late arm edge in a recovered idle state can also rearm.

## Before layout

Define the independent supervisor, its source of truth and physical interface. Specify when a fresh arm is mandatory and how a delayed edge is rejected. Check the two external permissions against common supply, common command and missing or stuck signals. The [host experiment](host/README.md) is a failure-handling trial on temporary firmware copies. It does not implement the supervisor.

Resolve the mismatch delay against the added DIS feedback path and the controller deadline. U733 already found late samples for the extra clock qualification. Check loaded U65 edges, startup and partial supply, asynchronous clear pulse width and recovery, skew, interlock timing, resistor and cable dynamics, and actual shutdown independently. No electrical margin or manufacturing approval follows from these tests.

## Replay on the pinned Mac checkout

Run in docs/rfq03 of the review branch. The original root supplies the 69 selected baseline files, the controller and the ps-integrate worktree. Use stable KiCad 10.0.4, its bundled pcbnew Python, Rust, jq, Python 3, uv with a populated offline Atopile 0.2.69 cache and the KiCad library tables. Select the existing cache with UV_CACHE_DIR. The scripts copy that cache to scratch. Use new build paths.

```sh
root=/Users/bennet/Desktop/temper
work=$(mktemp -d)
unset KICAD_DEV_CLI
sh j4fowner/check.sh "$root"
sh j4f/check.sh "$root" "$work/f"
sh j4g/check.sh "$root" "$work/f" "$work/g"
bash j4g/host/replay.sh "$root/worktrees/fw-unified/firmware" >"$work/host.txt"
cmp "$work/host.txt" j4g/host/results.txt
```

For a source-only logic replay run the following from this folder. The full export comparison above also runs the gate evaluation with `--xml` in the directory containing the two exported tables.

```sh
work=$(mktemp -d)
rustc --edition 2021 -O -Dwarnings guard.rs -o "$work/guard"
"$work/guard" >"$work/guard.txt"
cmp "$work/guard.txt" guard.txt
sh session.sh
```
