# Host-only experiment for one authorization per RUN_EN rise

This experiment uses the pinned Mac firmware and the G4 temporary trial patch. It leaves the owner firmware, controller, power board and bench paths alone. No physical sideband, identity field or supervisor is assumed to exist on J4. Keep the boards disconnected.

## Replay

From the directory containing this file, pass the owner firmware and the existing G4 host fixture directories. The defaults assume this folder lives at docs/rfq03/<review>/host.

```sh
root=/Users/bennet/Desktop/temper
bash replay.sh "$root/worktrees/fw-unified/firmware" ../../j4g/host > /tmp/temper-host-observed.txt
cmp results.txt /tmp/temper-host-observed.txt
```

The script checks the 23 files and compiler dependency closure pinned in the G4 host fixture. Apple Clang runs with assertions and address and undefined behavior sanitizers. The binding patch applies only in scratch. The test installs two wrappers on the fake HAL after commissioned binding. This fixture does not exercise sideband behavior during reset or initialization.

## Findings

Current commissioned firmware releases PWM during idle qualification. The request for authorization must happen after the start sequence forces the pads low and before RUN_EN rises. The wrapper consumes one new nonzero attempt number at each attempt and requires the simulated reply to match that pending attempt. It refuses a preexisting acknowledgment, exhausted sequence, invalid idle return or unhealthy interlock. Each gate-off operation invalidates both pending and active numbers, including a cancellation injected during the wait. A held request uses the current authorization without renewing it. Loss during the existing J4.1 start check blocks PWM release.

The 500 µs limit is an artificial boundary on a **separate pre-RUN reply**. It does not change the owner's subsequent 2 ms wait for J4.1. The fake clock reports 501 µs in the late case. Neither number is a measured supervisor requirement. The [results](results.txt) count simulated requests and actual fake RUN_EN rises independently. Rejections leave the test inhibited.

A valid-looking reply can still come from a failed source. A bare level or delayed edge cannot identify the attempt. The fixture has no transport, independent source of intent, reboot-persistent sequence, concurrent interrupt handling, or enforced hardware expiry. Revocation after PWM release remains invisible until a control tick. The test observes that interval directly. Independent physical shutdown remains essential.
