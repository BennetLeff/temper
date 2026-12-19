# Two-channel withdrawal in the owner firmware

**Host only. Keep the boards disconnected.** Run `bash replay.sh /path/to/fw-unified/firmware` from this folder. The script verifies [31 owner inputs](../../j4i/firmware/inputs.sha256), applies [J11](../../j4i/firmware/j11.patch), [timestamp](../../j4i/firmware/timestamp.patch) and [readback](../../j4j/readback.patch) patches to disposable copies and checks each resulting hash set. It compiles the actual binding, acquisition, power service and P03 adapter with Clang, ASan and UBSan, then rechecks owner hashes. No target settings are changed.

[The fixture](withdraw.c) assumes both local permissions follow RUN, a healthy latch and their respective sustained ARMED inputs. U70 feeds their ARMED conjunction to U53 and U8 P03. U69 reads both local permits. An independent downstream rejection can lower J4.1 without changing either local observation. This models the interface contract only. No KiCad model, driver behavior, transient response or hardware timing is inferred.

## Results

Each mode tests three losses at ten boundaries under all four combinations of normal and forced-high J4.1 and U69. Losses persist. The boundaries include five U8 transfers, a pre-release status check, entry to and completion of the pad write, the post-write grant check and the instant after the final status sample. The [measured counts](results.txt) match in both modes.

| Loss per mode | No pad request | Requested then revoked in same tick | Requested until next tick | Still requested after next tick |
| --- | ---: | ---: | ---: | ---: |
| ARMED A or B, 80 trials | 42 | 18 | 20 | 0 |
| Downstream only, 40 trials | 12 | 6 | 2 | 20 |

The 20 downstream escapes all require falsely high J4.1. U69 and P03 can remain high because they observe the controller side. Each mode also includes two controls where a false P03 masks a receiver loss together with both falsely high readbacks. Both keep requesting PWM. The fixture models local power rejection separately from firmware pad requests.

Control ticks occur on 10 ms boundaries. The start tick includes a 625 µs pre-gate U8 transaction, the grant wait and another 625 µs poll. Strict release therefore occurs 3,250 µs into that tick. Timestamped mode observes grant at +625 µs from RUN and wakes 1 ms late, releasing at 4,250 µs. The next tick completes its read at 10,625 µs relative to the start tick, **7,375 or 6,375 µs after release**. The earlier isolated K fixture scheduled its next transaction 10 ms after release. This difference follows from the owner scheduler. No physical pulse-width bound follows from these simulated times.

## L disable events

[Eight rows](../returns.tsv) come from the [export-based Rust model](../guard.rs). Columns are cause index, ARMED bit mask, DIS bit mask and J4.1 report. Both ARMED observations fall and both disables rise in each settled stop. Unlike the downstream-only control, the firmware can therefore see a later P03 low even if the grant and local readback appear high. Each timing mode runs 8 causes × 10 injection points × 4 return combinations. The 320 cases gave 168 refusals, 72 same-tick revocations and 80 next-tick revocations. These rows exercise the same observable levels for each cause. Neither the schematic delay nor the physical edge order is simulated.

The 40 downstream-only cases remain a control for loss that never reaches the ARMED signals. The binding kept requesting in 20 of them per mode. Both triple false-high controls per mode also escaped. The local hardware still needs to cut off independently.
