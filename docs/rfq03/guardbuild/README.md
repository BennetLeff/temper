# Combined knob-release diagnostic · U305

The [target replay](verify.sh) builds the U260 compact queue, U286 cancellation, U270 polling schedule and [U300 angle reset](../turnguard/README.md) in that order. [Each patch and intermediate source](software.sha256) is checked. No early GPIO publication or drop-only control enters the target.

All 46 host tests passed normally and under ASan and UBSan. Two separate INHIBITED ESP32-S3 builds matched on the [application, ELF, bootloader and partition table](images.sha256). The release behavior changes the interpretation of turns spanning a push. The ±2 tick issue at the short modeled read offset remains open. No hardware was flashed or qualified. Keep J4 disconnected.

Activate [ESP-IDF 5.3.6](../UI.md) and run `sh docs/rfq03/guardbuild/check.sh /Users/bennet/Desktop/temper` from the integration checkout.
