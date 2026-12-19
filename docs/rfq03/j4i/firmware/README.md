# J11 firmware integration trial

**Keep the boards disconnected. No target enable or image.** The [patch](j11.patch) changes the actual power service, native-21 binding and their headers on disposable source copies. It does not depend on the earlier G4 patch or the separate hypothetical request-ID experiment. The selected hardware lacks an independent ARMED input at the controller. J11 is a local contact. No firmware output drives it.

The [timestamp trial](timestamp.md) is optional. A third argument to the replay script adds the [J4-J tests](../../j4j/README.md) after the synchronous I replay.

## Contract

- The default remains INHIBITED. Setting `require_j11` in a commissioned fixture requires both a new `read_j11_armed` callback and the existing J4.1 reader. Missing readers, a different startup delay or BENCH mode with this option fail initialization. No ESP32 callback or configuration change enables this path.
- The new callback must complete a successful independent read with a hardware observation timestamp in the binding clock domain. A failed transaction, a prior timestamp, a future timestamp, a duplicate or a read exceeding the configured sample age fails closed. Re-labeling a cached value with the current time would defeat this contract. The existing GPIO35 feedback and GPIO36 local permit cannot substitute for ARMED.
- Idle PWM qualification requires both returns low. A positive drive request forces PWM low with RUN_EN off. On the next 10 ms control tick the first independent sample must still be low. A later high must arrive strictly before five seconds elapse. The five seconds are a trial policy for a human press. There is no busy wait for the press. Acquisition, line updates and interlock checks continue. Cancellation while waiting latches off, including withdrawal followed by reassertion during a poll.
- Pending startup invalidates live capture qualification. The adapter cannot validate live waveforms with pads forced low. The service temporarily skips the live apply step and clears its capture and armed flags. It requires a new live capture on the tick **after** release. It cannot certify the PWM waveform before that first release.
- Before RUN_EN, the controller rechecks the independent observation age, interlock and sampled inputs. After RUN_EN, the first J4.1 high observation must begin and end exactly 2,000 µs after the recorded gate write. Late wakeup or a late read latches off. The binding then reads ARMED, verifies the interlock and checks J4.1 again before requesting PWM release. ARMED and J4.1 must remain high on subsequent running ticks. Normal withdrawal ends the request. A subsequent start requires a new low and high. Repeated positive demand during one run does not rearm.

## Replay

Run from this folder against the pinned Mac firmware checkout. The script copies only [31 inputs](inputs.sha256), verifies four [patched files](patched.sha256), runs original and patched suites with assertions, ASan and UBSan, then checks the owner hashes again. Use the replay script for the zero-context patch. Only the host fixtures opt in.

```sh
set -eu
log=$(mktemp)
bash replay.sh /Users/bennet/Desktop/temper/worktrees/fw-unified/firmware >"$log"
cmp "$log" results.txt
```

[Recorded results](results.txt) include the unchanged 39 binding tests, 11 adapter groups, 5 mode/initialization checks and 22 refusal scenarios. The host includes two successful starts, 20 repeated live demands, a 1.8 s wait and the last tick before expiry. Gate-on calls count writes in the fixture.

## Startup timing regression

The prior host check treated 2 ms as a minimum delay. A simulated 125 µs oversleep let a J4.1 rise at +2,001 µs pass, even with a check before the U8 poll. This revision accepts a high at exactly +2,000 µs and refuses a wake or first GPIO read finishing at +2,001 µs. A late sample is refused even if the input was already high. The strict rule concerns the first observation. The second GPIO read after the ARMED poll is deliberately later.

This is a fail-closed host policy. The clock starts at the existing software timestamp after the gate write. It cannot measure the physical edge. The ESP32 implementation uses a task delay rounded up to ticks plus one tick. That delay and an ordinary GPIO read cannot guarantee both sampled timestamps in a single microsecond. A target needs a reviewed hardware-timed capture or timestamped edge path and a verified time reference before this mode can be enabled.

## Still open

A delayed high arriving during the valid window after a genuine low is indistinguishable from a new press. If a physical controller input is added, its wire, electrical defaults, read latency and fault behavior need review. An unrouted expander pin cannot supply it today. A stale hardware latch or falsely timestamped cache can appear fresh. The separate adapter tests emulate the expander. Platform scheduling and task concurrency remain open. Interlock and cutoff must work when firmware stalls, during the 2 ms check and between subsequent polls. The release-to-first-capture interval, first low before a quick press, contact qualification, 5 s timeout and cancellation policy require review against actual hardware timing. No physical shutdown claim follows.

## Offline U8 input adapter

The [P03 adapter](p03.c) implements the ARMED callback against a [synchronous bus interface](p03.h) limited to host builds. The controller study proposes J16 pin 1 through a noninverting buffer to U8 P03, physical pin 7. This would sense the supervisor output. It is distinct from the passive J11 contact on the power board. P03 has no such route on the owner controller. A disconnected high is a hazard.

The fixture uses the owner's controller pin definitions, `ctrl_exp_init_writes` and `ctrl_exp_config0`. It models the existing 7-bit 0x20 address, 400 kHz bus and register-pointer write followed by a repeated START and two received bytes. The [TI TCA9555 datasheet](https://www.ti.com/lit/ds/symlink/tca9555.pdf#page=21) describes the paired reads. The order is CONFIG0/1, POLARITY0/1, INPUT0/1, POLARITY0/1 and CONFIG0/1. The active-high signal is INPUT0 bit 3. Both banks must have normal polarity and the L3 direction plan. P06 can be selected or deselected but its configuration must stay unchanged throughout. A reset that leaves P15 configured as an input fails the check. No register writes or fallback to the cached board snapshot are permitted.

The bus must grant exclusive access across the five reads. The callback rejects a busy bus, incomplete transfer, failed poll, nonadvancing clock, duplicate observation, configuration mismatch or a total interval greater than 900 µs. It timestamps conservatively just before the input transaction. An invalid transfer triggers the fixture's keeper error path. This cannot detect hardware changing and reverting between reads. The fixture does not implement ESP-IDF locking or timeouts. The current expander path permits a 2 ms timeout per transaction, so the 900 µs budget cannot be presumed enforceable. At 400 kHz, five reads of 45 SCL periods cost 562.5 µs before overhead. The 1 ms capture budget also includes status, lock and PWM capture work.

[Port tests](test_p03.c) exhaust all 65,536 possible input words and reject 85 injected poll problems. The binding test simulates 125 µs per transaction with acquisition at 625 µs intervals. This exposed an issue when a new ADC sample arrived during a transaction. The binding now samples its freshness clock inside the lock and charges the full delay to the capture deadline. A healthy press started the host once. Loss during operation inhibited the host, and a failure in any read or inversion after the INPUT pair prevented a gate rise. No physical pin, wire, bus schedule or release timing has been verified.

### Withdrawal after the input read

The post-gate U8 test withdraws ARMED on transfer four, after the input bytes have been read. If J4.1 follows the withdrawal, its final low blocks release. A separate stuck-high fault on J4.1 lets the simulated controller release PWM once while ARMED is already low. The next tick detects the low and inhibits. This counterexample is retained as a negative control. Another software poll cannot make a sampled observation simultaneous with physical release. The supervisor must remove power-stage permission independently. The fixture observes controller outputs only and does not establish actual driver or gate activity.

## Coupled replay

The power check passes a second argument to the replay script, the directory containing the KiCad XML tables. This builds [the C fixture](loop.c) with sanitizers and launches it from [the Rust supervisor test](loop.rs). The fixture sends gate and PWM states to the supervisor. It reads ARMED through the U8 register model and obtains the grant indication from the guard. The power supply grant itself is a stimulus. The local contacts, oscillator ticks and trip events are explicitly scheduled. The controller input buffer and wiring are idealized.

[All 18 trials](linked.txt) use the actual patched host callbacks. Twelve cover one source at a time with either receiver blind. Two cover key release and watchdog loss. Two drop the contact during the post-grant register checks with J4.1 healthy or falsely high. One expires a window while U132 is stuck high. One ends normally. The false-high case deliberately reproduces live controller pads with no local driver admission until the next control tick. No timing or voltage guarantee follows from that result.
