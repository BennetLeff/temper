# U247 · INHIBITED target with pending-turn expiry

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. There was no installation or device test.

The [target replay](verify.sh) rebuilds U47 and applies the freshness, publication and [turn expiry](../expiry/README.md) patches in order. It verifies the complete [applied C file](applied.sha256) before running the normal and sanitizer suites. The [U235 target](../samplebuild/README.md) is a separate two-patch control.

An initial build rejected a patch whose context formatting changed during the run. The old and new patches applied to identical C bytes. A temporary runner also failed shell parsing during development. The final run starts from the frozen zero-context patch. Only the run that checked both the input and resulting source hashes is included in the batch report.

The [image list](images.sha256) identifies the application, ELF, bootloader and partition table from the reproducibility run. Both independent builds must match byte for byte. The bootloader and partition hashes must match U235. Check the extra queue storage, duration under the UI lock, and the assumed 100 ms lifetime on real hardware before adopting it. Build success alone cannot resolve missed Start or Back presses.

With ESP-IDF 5.3.6 and Python 3.12 activated, run `sh docs/rfq03/queuebuild/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The [check](check.sh) also requires the emitted hashes to match the reviewed set.

Both sets of 46 host tests passed, including the ASan and UBSan run. Both target builds matched. The application image and ELF differ from the two-patch control. The bootloader and partition table are byte-identical to their U235 counterparts by SHA-256 comparison.
