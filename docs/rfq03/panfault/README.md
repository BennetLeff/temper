# Detector loss during a simulated request · U411–U413

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. This host experiment keeps the power service unbound. Keep J4 disconnected and manufacturing on hold.

**U411 · A failed observation looks like a missing pan.** Starting from the [U404 host changes](../requestguard/README.md), the [detector fixture](inject.inc) uses the actual wrapper for a missing timer, uninitialized capture and a refused pulse request. All three failures return PAN_ABSENT. The stored impedance survives the failed call. The wrapper cannot report that its detector is unavailable.

**U412 · A delayed withdrawal can be followed by automatic recovery.** The [host driver](bridge.c) supplies simulated successful startup and positive pan inputs around each interruption. It uses one Start press. The first request is at tick 340. The control update runs every 10 ms. Each row below covers three causes and durations of 1, 10 and 11 update intervals. In each case the old handler eventually reaches PREHEAT or HEATING without a second Start.

| First failed observation | Original host behavior | Trial response |
|---|---|---|
| PAN_DET, first or third reading | Keeps the 5% request through the gap. Requires three fresh positive mocks after recovery in all 18 cases. | Withdraws on that update and returns to IDLE. |
| PREHEAT | Enters NO_PAN. One matching positive mock restores PREHEAT in all nine cases. | Withdraws on that update and goes to COOLDOWN. |
| HEATING | Issues a nonzero application command before each failed observation. Ten misses leave HEATING active. Miss 11 withdraws after the command, then one matching positive restores PREHEAT. | Withdraws before issuing a new nonzero command and goes to COOLDOWN. |
| NO_PAN, entered after a valid negative mock | Remains at zero until one matching positive mock restores PREHEAT in all nine cases. | Stays at zero and goes to COOLDOWN. |

**U413 · Separate the unavailable result.** The [trial](unavailable.patch) gives the detector and handlers a shared status definition. Only an explicit positive or negative result permits the handler to continue. An unavailable reading clears confidence, initial impedance and profile state. The existing display helper withdraws immediately and completes the transition after 2,000 ms. Across the nine HEATING cases, nonzero application commands during the failure window fall from 66 to zero. Across the 45 transient failures, PREHEAT or HEATING at the end of the observation falls from 45 to zero.

The [transcript](results.tsv) includes 62 cases per variant. A continuous missing timer withdraws at tick 350 instead of 5,350. All 15 valid-negative controls retain the original response, including debounce and automatic replacement. Those behaviors still need review. The unbound self-test control remains in FAULT without a request or detector read. Zero in an event-time column means no event. The span counts scheduled updates, even if the trial stops reading on the first failure.

Only the failed observations use native detection. Positive and ordinary negative inputs are simulated directly at the handler boundary. A valid-looking stale positive remains indistinguishable from fresh data. The [inhibited image](../panpath/README.md) has no demonstrated positive path. No pulse was generated. No device was flashed. The harness checks simulated gate and outputs and uses the host state-test configuration, which omits the target C1 loop. The command counts measure software calls only.

## Replay

From the integration checkout run `sh docs/rfq03/panfault/check.sh /Users/bennet/Desktop/temper`. The runner checks the original inputs, rebuilds the two variants in separate temporary CMake directories with AddressSanitizer and UndefinedBehaviorSanitizer, runs each case in a fresh process and compares the complete transcript.
