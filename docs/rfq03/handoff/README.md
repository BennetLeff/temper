# From a Start sample to the pan detection request · U374–U381

**Keep all four deferral trials on the host.** They block a late Stop at the first observation. The same Stop at the observation that finally accepts Start can still leave a 5% application request outstanding until the next control update. They also miss short presses. The [U373 target builds](../lastbuild/images.sha256) use [U366](../lastread/README.md) alone on top of the previous diagnostic.

**No power was delivered or measured.** This replay uses a fake hardware interface. The native-21 default is INHIBITED. Power-on self-test fails the PWM check and never enters IDLE in the unbound control. The timing comparisons below explicitly simulate a successful self-test to exercise IDLE. No test binds the service. The original root selects native-21 stage15b, SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold.

## U374 · Trace the actual state transition

The [host executable](bridge.c) links the UI I/O loop to the existing state machine and state handlers. It uses the transport suite's fake SPI bus, Hall model and clock, plus the state suite's other peripherals. Every application request goes to a recorder and the [unbound power service](service.c). An assertion checks zero requested watts, no armed bridge and no active burst after requests and control steps. The 5% column in the [transcript](results.tsv) reports the application recorder.

In the successful self-test simulation, Start goes low after publication at tick 320. The control task reads after publication every 10 ticks. A positive target and an available blower allow IDLE to enter PAN_DET and call `power_set_level(5)` synchronously at tick 340. With a missing blower or no Start there is no request.

| Change at tick 340 | U363 | U366 |
|---|---|---|
| Stop during the post-Hall direction read | Request at 340, withdrawn at 350 | No request |
| Back or release during that read | Request persists | No request |
| Stop just after publication, held or present for one subsequent input poll | Request at 340, withdrawn at 350 | Same |
| Back or release just after publication | Request persists | Same |
| Knob lifted just after publication | Request at 340, withdrawn at 350 | Same |

A persistent request here means only that the no-pan fixture still recorded 5% at its last control update. PAN_DET checks Stop. Back and a released Start do not act as Stop once the transition happens. Zero in a request or withdrawal tick column means no such call in that run. The model injects the direction change at the 490 µs bus hook and checks that the hook actually fires once. Subsequent changes occur after publication and before the scheduled consumer. One tick represents 1 ms. These are selected interleavings. The [two-thread replay](../lastread/README.md) separately covers waits and wake latency.

## U375–U378 · Require a second fresh observation

The [hold experiment](hold.patch) keeps the gate armed after the first qualified read. Only a second distinct publication within 35 ms can consume the press. Both reads retain the original 100 µs freshness limit. Expiry consumes the arm, as do sampled vetoes. Enabling or disabling Start clears the wait. The 35 ms experimental budget permits three 9–11 ms control intervals. No change to the production button contract is proposed.

Each trial cancels the first press for the late Stop, Back, release, lift, input error, disable/re-enable and three skipped updates. Repeating the Stop immediately before the consumer on the actual acceptance tick defeats each trial. In the last three trials this moves the request to tick 350 and its withdrawal to 360.

| UI variant | 36 ms press | 61 ms press | 86 ms press | Latest acceptance for 86 ms | Fixed phases | Alternating phases | Three intervals |
|---|---:|---:|---:|---:|---:|---:|---:|
| U366, immediate | 148/190 | 190/190 | 190/190 | 44 ms | Already accepted | Already accepted | Already accepted |
| U375, [original cadence](hold.patch) | 38/190 | 152/190 | 190/190 | 74 ms | 10/10 | 6/10 | 24/27 |
| U376, [2 then 3 ms](even.patch) | 95/190 | 190/190 | 190/190 | 54 ms | 4/10 | 10/10 | 22/27 |
| U377, [cover fixed offsets](cover.patch) | 95/190 | 190/190 | 190/190 | 54 ms | 10/10 | 6/10 | 19/27 |
| U378, [cover both sweeps](both.patch) | 95/190 | 190/190 | 190/190 | 54 ms | 10/10 | 10/10 | 23/27 |

The press sweep uses 19 start ticks and ten control phases. Changing the simulated pin just after a publication means the consumer may see that publication on the release tick. The timing sweeps use 86 ms presses. After the first qualifying read, the next read comes 6 through 15 ms later. The fixed sweep then keeps a 10 ms period. The alternating sweep returns to the original phase every 20 ms. A passing phase requires all 190 cases. For the three-interval test the initial read is fixed at tick 340. Each following interval independently takes 9, 10 or 11 ms. U378 misses 9/10/9, 9/10/11, 11/10/9 and 11/10/11 ms.

## U379 · Bound the scheduling tradeoff

The [Rust enumeration](schedules.rs) verifies the U378 elapsed ticks against all 47 timing rows, then checks every distinct fixed publication pattern with 2 or 3 ms gaps through 35 ms. It assumes every planned publication succeeds, a continuing press and a consumer at publication. Among [17,991 patterns](counts.tsv), the best captures 26 of 27 interval triples. Requiring a publication at 10 ms reduces that ceiling to 25. Also requiring both phase sweeps leaves 175 patterns and a ceiling of 23. U378 meets that last bound. This result is specific to the tested deadline and schedule family. It does not establish physical latency or safety.

## U380–U381 · Challenge startup and refusal paths

The [binding fixture](binding.c) starts with both simulated gate and PWM pads high. Default initialization returns the telemetry-only result, drives both low and offers no commissioned binding. No gate rise or output enable occurs in the replay. In the original firmware, `n21_hw_start` binds only on `N21_INIT_BIND`. In the host control, `test_pwm_generation` sees an unbound service, so the state machine latches `FAULT_SELF_TEST_FAILED`. Holding Back after tick 360 results in six total PWM self-test checks including boot. None gets through. Other startup checks use the existing mocks.

Two separate processes exercise the successful self-test simulation with injected refusals. Removing blower permission between the IDLE and PAN_DET checks leaves the application request at zero. Simulated low bias allows a recorded request, which the handler withdraws one nominal control period later. This checks application behavior against the bias refusal stub. It cannot qualify a real BIAS_GOOD signal or make the two J4 pinouts compatible.

## Replay

From the integration checkout run `sh docs/rfq03/handoff/check.sh /Users/bennet/Desktop/temper`. The [runner](check.sh) checks source identities and constructs all six variants in a temporary copy. The [build](compile.sh) selects the state unit target's source list, substitutes the real UI and unbound service for the respective stubs, and enables AddressSanitizer and UndefinedBehaviorSanitizer. Both the transcript and the independent timing counts must match. No target image includes the deferred API.
