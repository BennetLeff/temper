# U276 · Staggered Hall polling on ESP32-S3

The [build script](verify.sh) applies only the [U270 polling change](../readphase/stagger.patch) after the U260 compact queue patches on a private copy. It verifies the patched source, requires the INHIBITED compile guards and checks the host suite with and without sanitizers. All 46 tests passed in each mode. Two independent target builds matched the [four hashes](images.sha256). The application and ELF changed relative to U260. The bootloader and partition table stayed identical.

Run `sh docs/rfq03/phasebuild/check.sh /Users/bennet/Desktop/temper` in the integration checkout with the [ESP-IDF environment](../UI.md) active. The [timing replay](../drift/README.md) still exposes missed inputs. These builds provide no device timing, physical qualification or authority to install. Keep J4 disconnected and manufacturing on hold.
