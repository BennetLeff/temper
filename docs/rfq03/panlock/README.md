# Block a probe request when the pulse service is disabled · U444–U446

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. Manufacturing and mains operation remain on hold.

**U444 · Check support before the 5% request.** In [U437](../panready/README.md), a timer and initialized capture let six software requests through even though every pulse would be refused. The [overlay](apply.sh) keeps U431's per-read veto and U436's entry checks. The [service patch](service.patch) makes both the support query and the pulse call depend on a single immutable, absent provider. There is no runtime setter. Even with both handles, Start clears the profile, countdown, confidence and impedance reference, then displays `PAN SENSOR` for two seconds before returning to IDLE.

**U445 · Exercise both Start paths.** The [host harness](bridge.c) calls the UI button path and the simmer profile API in separate processes. The next control update follows after 10, 20 or 100 simulated milliseconds. The native column uses the actual service query. All rows except the unbound startup test simulate successful self-test so the state machine can attempt Start. The real unbound power service stays unarmed with a zero watt request in every process.

| Cases per build | Native software requests | Separate control software requests |
|---|---:|---:|
| 6 unbound self-tests | 0 | 0 |
| 12 missing timer or capture | 0 | 0 |
| 6 dummy timer and capture handles | 0 | 6 |
| 6 dummy handles and mock positive reads | 0 | 6 |

Only the [separate control build](prepare.sh) simulates support at the detector's call site. The real service still refuses pulses. Its first 30 corresponding rows reproduce U437's trial exactly after relabeling the variant. Only three consecutive mock positives reach PREHEAT. The ordinary state-machine test stub that simulates readiness is renamed out of the way in both builds.

**U446 · Preserve faults and per-read refusal.** Six additional native cases inject a latched open-probe fault while the return to IDLE is pending. FAULT cancels that transition and persists past its deadline. All 36 native processes finish without a nonzero request, detector read, pulse call or PREHEAT entry. In 12 additional control cases, losing simulated support immediately before Start prevents the request in six. Losing it just after admission leaves a request until the first actual read reports unavailable in the other six. Withdrawal takes 10, 20 or 100 simulated milliseconds. A future live provider would need independent protection against that interval.

Run `sh docs/rfq03/panlock/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The replay verifies the [applied sources](applied.sha256), builds with AddressSanitizer and UndefinedBehaviorSanitizer, and compares all 78 processes against the [transcript](results.tsv). Event columns record simulated ticks in milliseconds, with zero for no event. Read, warning and refusal columns are counts.

This only closes the premature application request in the isolated overlay. No hardware was powered or flashed. A working detector still requires a qualified sensing path, an independently bounded probe mechanism and measured classification and fault behavior. The old open-loop pulse remains unavailable.
