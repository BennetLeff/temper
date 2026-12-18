# Release cancellation target · U326

This [diagnostic](verify.sh) adds the [raw-release guard](../jitterguard/raw.patch) to the exact [U305 stack](../guardbuild/README.md). It retains the U300 polling schedule and excludes both slower trials. An unread Start becomes invalid at the first published raw release. A short or bouncing tap can be lost. The unresolved jitter and pre-sample lift cases remain.

The INHIBITED compile guard and target symbol checks passed. All 46 host tests passed normally and with ASan and UBSan. Two independent ESP32-S3 builds matched the [four hashes](images.sha256) and each other byte for byte. The runner discards disposable object directories after checking each pass and retains both sets of comparison files through the byte comparison.

Activate the [ESP-IDF environment](../UI.md) and run `sh docs/rfq03/releasebuild/check.sh /Users/bennet/Desktop/temper`. No device was flashed. Keep J4 disconnected and manufacturing on hold.
