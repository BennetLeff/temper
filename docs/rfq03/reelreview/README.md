# U21 watchdog and stock · U641–U643

**A false software reading after 50 ms cannot prove the watchdog asserted RESET.** The [proposed commissioning correction](commissioning.patch) separates cache freshness from the electrical measurement. It applies only to a temporary copy of [the existing procedure](../../../firmware/components/power/COMMISSIONING.md).

Keep J4 disconnected. Selected native-21 stage15b supplies 15 V at J4.1 where R8-VIA expects logic. Manufacturing and powered tests remain on hold. These checks use published data and host mocks. No firmware, quotation, hardware or purchasing changes follow.

## U641 · Keep the carrier codes separate

The [fitted requirement](../lotcheck/balances.tsv), [JLCPCB lookup](../lotcheck/live.tsv) and [distributor records](../lotcheck/distributors.tsv) preserve the 18 December 2026 observations at 14:40–14:42 UTC. These are archived counts. This replay makes no new stock request.

| TI order number | JLCPCB code and stock | Mouser SKU and stock | Fitted credit |
|---|---|---|---:|
| TPS3823A-33DBVR | C702191, 0 | 595-TPS3823A-33DBVR, 0 | 0 of 3 |
| TPS3823A-33DBVRG4 | C43695307, 0 | 595-PS3823A-33DBVRG4, 1,140 cut tape | 0 |

The G4 line is a pricing lead. Its JLC record lacks a package. Require the exact source and label, authorized lot traceability, process and feeder acceptance, [loading allowance](../lotcheck/README.md), placement and written revision-specific approval before granting stock credit. U21 remains three short before losses. Retain the A suffix. [TI SLVS165O §7.3.4](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=15) describes the difference when WDI remains active during reset and the role of the 1 kΩ pull-down when the input would otherwise float.

## U642 · Use the applicable timing envelope

The procedure uses 1.6 s as a ceiling. [TI §§6.6–6.8](https://www.ti.com/lit/ds/symlink/tps3823.pdf#page=7) specify a watchdog timeout of 0.9–2.5 s with 1.6 s nominal and a reset interval of 120–300 ms under the stated conditions. The switching table uses 25 °C, 1 MΩ and 50 pF. It requires local VDD at least 0.20 V above the falling threshold. A maximum threshold of 3.00 V therefore gives a 3.20 V screen.

The [owner model](../railwindow/results.tsv) gives 3.2385403 V at the low extreme, leaving 38.540 mV before local losses. The 3.135 V system floor falls 65 mV below that screen. Timing at the floor remains unqualified. Actual rail, temperature, loading, reset pulse, downstream latch response and system deadlines require separate evidence.

## U643 · Reproduce the stale HIGH result

The [control task](../../../firmware/main/main.c) polls the expander before [the state-machine update](../../../firmware/main/state_machine.c) feeds WDI. Halting that task removes regular polling as well as the feed. Without a fresh read, the [accessor](../../../firmware/components/safety/safety.c) checks the cached sample age before decoding P14. An independent reader calling it with HIGH still cached gets true at 50,000 µs and false at 50,001 µs. A fresh LOW and an invalid HIGH also return false. This conditional result neither requires nor establishes a physical change at U21. A halted task does not itself produce any further readings.

The [host test](readback.c) links the actual [decoder and freshness check](../../../firmware/components/hal/controller_board.c) and extracts the two production functions using [pinned source hashes](results.sha256). The snapshot, time and GPIO writes are simulated. In [six writes](readback.tsv) falling edges occur on calls 2, 4 and 6. TI §7.3.4 specifies a negative transition while §8.2.1 mentions both directions. Counting only falling edges conservatively gives 20 ms between them at a 10 ms call interval. At 400 ms per call the 800 ms spacing leaves 100 ms before the earliest specified timeout. At 450 ms it leaves none. These are ideal timing calculations. Actual execution jitter, electrical behavior and an independent capture of the last valid WDI edge, RESET and VDD remain outstanding.

Run `sh docs/rfq03/reelreview/check.sh` from the integration checkout. The replay requires a C11 compiler, Python 3, patch and sha256sum or shasum. It verifies seven cache cases, six output writes and [nine altered input controls](review.py). It leaves the published inputs intact.
