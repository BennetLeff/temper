# Feedback at output release and during operation · U484–U486

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep stage15b and R8-VIA disconnected.** J4.1 carries 15 V on stage15b. This study concerns a proposed change to both ends of the [separate U61 and R8-VIA interface](../u61path/README.md). No selection, hardware, firmware or order change follows. Manufacturing and powered tests remain on hold.

## U484 · Move the fault to the handoff

The [race fixture](late.c) compares the [frame trial](../edgebind/frame.patch) with a second [disposable patch](withhold.patch). Both use a known good frame. Before the simulated capture callback returns, inject a bus fault, invalid rail, loss of PERMIT, unreadable status, a previously latched CT fault or a 10 µs delay. The frame trial alone allows the simulated outputs to be released under request in all six cases.

## U485 · Recheck before and after release

The revised binding reads the interlock again on both sides of the output call. It requires an active gate, no latched fault and an elapsed interval from 2,000 through 2,009 µs. In [all six cases](outcomes.tsv) above, the gate goes low before the pads are turned off, with zero output releases under request. The previous CT fault is preserved. The healthy control and the 9 µs delay pass.

A bus fault during the output call still allows one release. The second check shuts down before returning. A fault immediately after return leaves the simulated gate asserted at that instant. Software checks cannot eliminate that interval. The test does not bound the physical duration, show an actual switching pulse or exercise asynchronous hardware shutdown.

## U486 · Expire a running observation

The host repeats the nominal [sampled waveform](../edgewire/signals.tsv) at a 1.65 V threshold. It uses a serial control owner to check freshness every 10 µs and call the trip function. Inject LOW, HIGH, lost PERMIT, an unreadable observation or silence at all 171 sampled phases. The 855 cases each produced one ordered gate and pad shutdown with the fault latched. The latest withdrawal was 1,040 µs after injection. Normal simulated control ticks resume for 30 ms, followed by withdrawal and re-request. None starts again.

This isolated replay advances the independent checker even for a silent producer. It does not install a timer, interrupt handler, peripheral capture, production polling loop or hardware interlock. It does not establish a tolerable fault latency. Verify a separately effective veto, signal integrity, concurrency, clock failure and the full disable path on a future revision.

From the integration checkout run `sh docs/rfq03/runproof/check.sh /Users/bennet/Desktop/temper`.
