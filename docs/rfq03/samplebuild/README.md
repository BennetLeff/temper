# U235 · Repeat the INHIBITED build with both input patches

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep stage15b and R8-VIA disconnected. No device installation, order change or hardware qualification.

[The replay](check.sh) reconstructs the same U47 diagnostic used in the [earlier target checks](../UI.md). It applies the [freshness patch](../firmware-audit/back.patch) and then [the sampling patch](../input/sample.patch) in one disposable tree. The unmodified base, prior trial, overlay and runner each retain their existing checks. This additional configuration has its own [four artifact hashes](images.sha256).

The 46-test host suite passed both normally and with AddressSanitizer and UndefinedBehaviorSanitizer. The two independent ESP32-S3 builds matched byte for byte across the application image, ELF, bootloader and partition table. The bootloader and partition hashes match [U152](../firmware-audit/images.sha256). The application and ELF hashes differ. The diagnostic remains INHIBITED.

The [mid-poll test](../input/README.md) exercises one kind of stale input. Repeatability does not establish real-time performance. Review the [scheduling cases](../phasefit/README.md) before considering any firmware change.

Replay from the integration checkout with ESP-IDF 5.3.6 and Python 3.12 activated.

```sh
sh docs/rfq03/samplebuild/check.sh /Users/bennet/Desktop/temper
```
