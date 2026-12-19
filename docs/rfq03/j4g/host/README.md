# J4-G host check for the Mac firmware

**Keep the boards disconnected.** This host experiment uses the current uncommitted firmware files on branch fw/c51-s56-unified at 2a8d15a7b. It builds no ESP32 image, writes no owner source and requires no connected hardware. The exact 23 source and header hashes in [inputs.sha256](inputs.sha256) matter because the branch tip alone does not identify this source.

## Reproduce

Run from this directory with Bash on macOS. Point the command at the exact firmware checkout. Apple Clang 21.0.0 ran with assertions, AddressSanitizer and UndefinedBehaviorSanitizer enabled. The shell script verifies the compiler dependency list and checksums, patches only temporary copies, runs the tests, then checks the owner files again.

```sh
set -o pipefail
bash replay.sh /Users/bennet/Desktop/temper/worktrees/fw-unified/firmware | cmp - results.txt
```

## What changed

The [host-only patch](trial.patch) requires a J4.1 reader for commissioned binding. It checks for a readable low before pre-arm PWM release and again before startup. It requires a readable high after the startup wait. A failed check latches N21_FAULT_HW. Failure at startup requests gate and pads off without returning PWM to idle qualification. Recovery of the input and a new request alone cannot clear the latched fault. Bench logic stays unchanged.

The original suite passed 39 tests. The trial passed 39 tests with [five explicit changes to the test expectations](expectations.patch). No test was skipped. These changes conflict with the previous policy and require review before adoption.

- test_start_order_c39 and test_permit_rb_follows_gate account for the additional low checks.
- test_start_refused_bias_low and test_start_check_timing_and_read_failure require a latched fault instead of a retryable refusal. A stale high or an unreadable input can now prevent pre-arm.
- test_start_not_fitted requires binding refusal when the callback is absent.

The [additional scenarios](check.c) run through the original fake HAL. Each build has 13 commissioned cases and 11 bench cases. [Results](results.txt) use simulated gate and PWM states. The attempts column counts entries into the gate-rise sequence, including one where a failed PWM-off write prevented the gate command. Bench releases count requests to turn PWM on, even if the subsequent read aborted the session.

## Remaining counterexamples

- A false high that appears only when the gate rises passes both modes. Loss immediately after the high check escapes the commissioned start. Bench detects this loss after one PWM release.
- A simulated PWM-off write failure can leave live pads despite software reporting them low. The owner fixture ordinarily drives them low even when reporting failure, so this test substitutes a callback that leaves the simulated pad state unchanged.
- The held-high permit case forces the local GPIO36 readback. It cannot represent a fault beyond that tap which leaves GPIO36 low. GPIO35 is a local report returned over the cable. Neither reports both driver disable pins.
- Pre-arm still allows live idle PWM after a low return. Neither a low return nor a successful command write establishes actual driver inhibition. The fixture omits the ESP32 platform polling loop, physical switching, timing tolerances and stored energy. It cannot verify independent shutdown.

The host trial is an evaluation of refusal handling only. It makes no release claim for either circuit.
