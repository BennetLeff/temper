# Check detector inputs before requesting a probe · U435–U437

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold.

**U435 · The first detector read comes after the application request.** In the [U431 handler](../panbuild/README.md), the per-read check withdraws on the first failure. With simulated successful startup a 5% command is issued at entry, before that check runs. The [host replay](bridge.c) uses the UI button path and the simmer profile API independently. Delaying the next control update by 10, 20 or 100 ms leaves the previous request active for that interval. The unbound power service stays unarmed and at zero watts in all cases.

**U436 · Refuse missing prerequisites at entry.** The [isolated patch](ready.patch) checks for both a timer handle and capture initialization. A failed check clears the profile, confidence, impedance reference and countdown, and queues a return to IDLE. It leaves the per-read check in place.

| Start condition | Cases per version | Prior nonzero requests | Trial nonzero requests |
|---|---:|---:|---:|
| Real unbound self-test | 6 | 0 | 0 |
| Missing timer or uninitialized capture, simulated successful self-test | 12 | 12 | 0 |
| Dummy handles, pulse service refuses | 6 | 6 | 6 |
| Dummy handles and positive mock observations | 6 | 6 | 6 |

**U437 · Handles cannot prove that detection works.** In the third row the next control update still withdraws the command. The fourth row exercises a synthetic success path and reaches PREHEAT on the third mock positive. No native positive was observed and no pulse was generated. This trial changes neither the image nor the power service. A production decision still needs a working detector and an independently justified readiness condition.

Run `sh docs/rfq03/panready/check.sh /Users/bennet/Desktop/temper` from the integration checkout. Two separate builds compare 60 sanitized processes to the [transcript](results.tsv). Times are simulated ticks in ms. Zero indicates an event that never occurred. The successful control ends at PREHEAT. Negative cases include the return to IDLE or persistent startup FAULT.
