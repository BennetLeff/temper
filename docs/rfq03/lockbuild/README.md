# ESP32-S3 detector admission · U447–U449

The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected. Manufacturing and powered operation remain on hold.

**U447 · Isolate the diagnostic.** The [build overlay](apply.sh) reconstructs the [U431 detector-loss image](../panbuild/README.md) in temporary storage, then adds [the U446 precondition](../panlock/README.md). Each intermediate source set is checked by hash. The ordinary state machine tests use a ready detector stub. The separate U446 simulation replaces that stub with the real service check. The Stop challenge and synthetic positive detector are excluded from the target.

**U448 · Verify both linked paths.** The [ELF trace](target.tsv) shows the timer and initialization checks followed by a support query. At `0x42043ae4` the query returns zero unconditionally. The pulse service at `0x42043aec` also returns zero. On entry the branch at `0x4200ab85` requires a nonzero result to reach the 5% call. The failure path clears the profile, calls the message helper, updates the watchdog and jumps to the return at `0x4200abf5`. This blocks the software request even if both handles appear valid.

All four updates still call the detector-loss check. In HEATING the two timer branches converge on `0x4200aea2`. Disassembling from that instruction recovers the call at `0x4200aea7`. Its false result branches past the C1 step. The [link check](link.sh) requires both independent ELFs to reproduce these same instructions and the discarded initialization sections. Every address here is specific to this image.

**U449 · Rebuild and compare.** The normal and ASan/UBSan suites each passed 46 of 46. The [four file hashes](images.sha256) match between builds. The application and ELF differ from U431. Both remain INHIBITED. No device was flashed and no power or pan response was measured. The trial prevents an invalid command while sensing is unavailable. A functioning sensor and protected pulse mechanism remain open.

From the integration checkout with [ESP-IDF 5.3.6](../UI.md) active, run `sh docs/rfq03/lockbuild/check.sh /Users/bennet/Desktop/temper`. The original Mac worktrees are required.
