# Bracketing the expander check · U364–U366

**An extra GPIO read catches both sets of challenged button changes. Start remains vulnerable between snapshots and after the last read.** This is a host timing study on disposable copies. Keep the diagnostic INHIBITED, J4 disconnected and manufacturing on hold. The original root selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U364 · Reorder the last three transfers

The [control](../startconfirm/README.md) reads GPIO, direction and polarity after a demanded Hall observation. The [order trial](order.patch) puts GPIO last. In the [two-thread replay](results.tsv) both versions reject a held Stop, Back or release beginning during Hall. Only the order trial catches a change that begins during the confirmation direction read and persists. The order trial misses all three one-transfer pulses that the control observes immediately after Hall. Retain the early observation.

## U365 · Read GPIO on both sides of the configuration check

The [final candidate](final.patch) starts directly from U363. It reads GPIO, direction, polarity and GPIO. Either post-Hall Stop observation latches Stop. A later high reading cannot erase that latch. Either Back or Start release vetoes the request. No extra sample earns debounce credit or extends the 100 µs Hall deadline.

| Injected change at tick 340 | U363 admitted | GPIO last admitted | Both reads admitted |
|---|---:|---:|---:|
| Held from the original Hall transaction | 0/3 | 0/3 | 0/3 |
| Held from confirmation direction read | 3/3 | 0/3 | 0/3 |
| Pulse over first post-Hall transfer | 0/3 | 3/3 | 0/3 |
| Pulse over second post-Hall transfer | 3/3 | 3/3 | 3/3 |
| Held after all confirmation transfers | 3/3 | 3/3 | 3/3 |

Each three-case challenge sets Stop, Back or released Start separately. The [fault probe](audit.inc) rejects one failure of each of four reads and two corrupt configuration readbacks on the final candidate. Each also registers Stop. A separate counterexample inverts the Stop bit immediately after polarity readback as Stop goes low. The final pin reading looks unchanged and Start is admitted. Stop is then visible on the next poll. Lifting the simulated knob after Hall also still permits Start.

## U366 · Measure timing cost

Each of 37 demanded samples in an unread 86-tick press uses one more 24-bit transfer. The mock charges 10 µs per transfer. Post-Hall traffic rises from 111 to 148 transfers, adding 370 µs over the press. Modeled publication moves from 508 to 518 µs. At a 113 µs consumer offset the last successful tested wake delay moves from 69 to 59 µs, with 190/190 presses captured. A 60 µs delay misses all 190 on the final candidate. The longest tested successful pause is 464 µs, with the failed expiry case reaching 465 µs.

All three configurations capture 190/190 Starts at each of 113, 479 and 577 µs with 1 µs wake delay when waiting. They miss every Start at 578 and 999 µs. Each captures 950 separate Stop pulses with no waiting. The study uses modeled transfers and scheduled thread handoffs. It does not establish target deadlines, physical protection or a power transition.

Run `sh docs/rfq03/lastread/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [replay](cases.sh) uses the unchanged transport test and a separate semaphore-enabled interleaving probe under AddressSanitizer and UndefinedBehaviorSanitizer. The control reproduces all prior U362 rows before adding fresh challenges.
