# Detector failures in the C1 loop · U432–U434

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold.

**U432 · Reproduce a loss during an active request.** The [U413 comparison](../panfault/README.md) used the legacy control loop. This [driver](driver.inc) compiles the C1 state machine and pan controller with the existing host sensor and stage fixtures. It enters PREHEAT or HEATING directly, waits for a simulated command of at least 20%, and injects one, ten or eleven failed updates at two conversion phases. The measured starting command in each HEATING case was 20%. The forced state and simulated positive readings isolate the software response. They provide no evidence of physical heating.

Each variant runs in 48 fresh processes. The actual detector wrapper encounters a missing timer, missing capture setup or a refused pulse. The pulse stub always refuses. A separate valid-negative control preserves the previous debounce policy. The controller updates every 10 ms, with simulated temperature readings every 20 ms.

**U433 · Count held requests as well as calls.** A test that only counts new commands misses a request still in effect from an earlier update. Here are the [results](results.tsv) for HEATING alone.

| Observation across 18 interrupted cases | U394 logic | U431 logic |
|---|---:|---:|
| First failed update withdraws request | 0 | 18 |
| New nonzero software commands while input fails | 12 | 0 |
| End-of-update observations still requesting nonzero power | 126 | 0 |
| Cases never reaching zero during loss | 12 | 0 |

The previous handler withdrew on miss 11 in the remaining six HEATING cases. In all 18 PREHEAT cases both handlers withdrew immediately, but a matching positive mock restored PREHEAT in the earlier variant. The updated handler stopped the C1 loop on the first failure in all 36 cases and kept the request at zero through the 2,000 ms message interval into COOLDOWN. The previous variant is observed through the first matching mock after the loss.

**U434 · Preserve the negative controls.** The [runner](replay.sh) compares every field except variant for all twelve valid-negative controls. Both versions retain automatic return after a matching reading. The separate [replacement trial](../panreturn/README.md) addresses that behavior.

Run `sh docs/rfq03/panloop/check.sh /Users/bennet/Desktop/temper`. The runner verifies the R8 sources and uses the same [four application source hashes](../panbuild/applied.sha256) as the target trial. It replaces the C1 test driver in the temporary copy and omits the unrelated prototype PWM test executable, whose sources are outside the host sandbox. The full standard tests run separately in [panbuild](../panbuild/README.md). The transcript records ticks from one at the first failed update. A zero event tick denotes no observed event.
