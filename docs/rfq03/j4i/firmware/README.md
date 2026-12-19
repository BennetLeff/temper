# J11 firmware integration trial

**Keep the boards disconnected. No target enable or image.** The [patch](j11.patch) changes the actual power service, native-21 binding and their headers on disposable source copies. It does not depend on the earlier G4 patch or the separate hypothetical request-ID experiment. The selected hardware lacks an independent ARMED input at the controller. J11 is a local contact. No firmware output drives it.

## Contract

- The default remains INHIBITED. Setting `require_j11` in a commissioned fixture requires both a new `read_j11_armed` callback and the existing J4.1 reader. Missing readers, a different startup delay or BENCH mode with this option fail initialization. No ESP32 callback or configuration change enables this path.
- The new callback must complete a successful independent read with a hardware observation timestamp in the binding clock domain. A failed transaction, a prior timestamp, a future timestamp, a duplicate or a read exceeding the configured sample age fails closed. Re-labeling a cached value with the current time would defeat this contract. The existing GPIO35 feedback and GPIO36 local permit cannot substitute for ARMED.
- Idle PWM qualification requires both returns low. A positive drive request forces PWM low with RUN_EN off. On the next 10 ms control tick the first independent sample must still be low. A later high must arrive strictly before five seconds elapse. The five seconds are a trial policy for a human press. There is no busy wait for the press. Acquisition, line updates and interlock checks continue. Cancellation while waiting latches off, including withdrawal followed by reassertion during a poll.
- Pending startup invalidates live capture qualification. The adapter cannot validate live waveforms with pads forced low. The service temporarily skips the live apply step and clears its capture and armed flags. It requires a new live capture on the tick **after** release. It cannot certify the PWM waveform before that first release.
- Before RUN_EN, the controller rechecks the independent observation age, interlock and sampled inputs. After RUN_EN, it checks J4.1 when the 2 ms wait returns, reads ARMED, verifies the interlock and checks J4.1 again before requesting PWM release. Waiting for the bus first had allowed J4.1 to rise 1 µs late in the fixture. Scheduler wakeup latency still matters. ARMED and J4.1 must remain high on subsequent running ticks. Normal withdrawal ends the request. A subsequent start requires a new low and high. Repeated positive demand during one run does not rearm.

## Replay

Run from this folder against the pinned Mac firmware checkout. The script copies only [31 inputs](inputs.sha256), verifies four [patched files](patched.sha256), runs original and patched suites with assertions, ASan and UBSan, then checks the owner hashes again. Use the replay script for the zero-context patch. Only the host fixtures opt in.

```sh
set -eu
log=$(mktemp)
bash replay.sh /Users/bennet/Desktop/temper/worktrees/fw-unified/firmware >"$log"
cmp "$log" results.txt
```

[Recorded results](results.txt) include the unchanged 39 binding tests, 11 adapter groups, 5 mode/initialization checks and 19 refusal scenarios. The host includes two successful starts, 20 repeated live demands, a 1.8 s wait and the last tick before expiry. Gate-on calls count writes in the fixture.

## Still open

A delayed high arriving during the valid window after a genuine low is indistinguishable from a new press. If a physical controller input is added, its wire, electrical defaults, read latency and fault behavior need review. An unrouted expander pin cannot supply it today. A stale hardware latch or falsely timestamped cache can appear fresh. The separate adapter tests emulate the expander. Platform scheduling and task concurrency remain open. Interlock and cutoff must work when firmware stalls, during the 2 ms check and between subsequent polls. The release-to-first-capture interval, first low before a quick press, contact qualification, 5 s timeout and cancellation policy require review against actual hardware timing. No physical shutdown claim follows.

## Offline U8 input adapter

The [P03 adapter](p03.c) implements the ARMED callback against a [synchronous bus interface](p03.h) limited to host builds. The controller study proposes J16 pin 1 through a noninverting buffer to U8 P03, physical pin 7. This would sense the supervisor output. It is distinct from the passive J11 contact on the power board. P03 has no such route on the owner controller. A disconnected high is a hazard.

The fixture uses the owner's controller pin definitions, `ctrl_exp_init_writes` and `ctrl_exp_config0`. It models the existing 7-bit 0x20 address, 400 kHz bus and register-pointer write followed by a repeated START and two received bytes. The [TI TCA9555 datasheet](https://www.ti.com/lit/ds/symlink/tca9555.pdf#page=21) describes the paired reads. The order is CONFIG0/1, POLARITY0/1, INPUT0/1, POLARITY0/1 and CONFIG0/1. The active-high signal is INPUT0 bit 3. Both banks must have normal polarity and the L3 direction plan. P06 can be selected or deselected but its configuration must stay unchanged throughout. A reset that leaves P15 configured as an input fails the check. No register writes or fallback to the cached board snapshot are permitted.

The bus must grant exclusive access across the five reads. The callback rejects a busy bus, incomplete transfer, failed poll, nonadvancing clock, duplicate observation, configuration mismatch or a total interval greater than 900 µs. It timestamps conservatively just before the input transaction. An invalid transfer triggers the fixture's keeper error path. This cannot detect hardware changing and reverting between reads. The fixture does not implement ESP-IDF locking or timeouts. The current expander path permits a 2 ms timeout per transaction, so the 900 µs budget cannot be presumed enforceable. At 400 kHz, five reads of 45 SCL periods cost 562.5 µs before overhead. The 1 ms capture budget also includes status, lock and PWM capture work.

[Port tests](test_p03.c) exhaust all 65,536 possible input words and reject 85 injected poll problems. The binding test simulates 125 µs per transaction with acquisition at 625 µs intervals. This exposed an issue when a new ADC sample arrived during a transaction. The binding now samples its freshness clock inside the lock and charges the full delay to the capture deadline. A healthy press started the host once. Loss during operation inhibited the host, and a failure in any read or inversion after the INPUT pair prevented a gate rise. No physical pin, wire, bus schedule or release timing has been verified.
