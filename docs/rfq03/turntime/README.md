# Compact encoder queue · U258–U261

The compact trial uses **688 fewer bytes** for the UI state on ESP32-S3. It preserves the [U246 trial](../expiry/README.md) limit of 100 pending steps and expires each at 100 ms. The time limit remains a design assumption. The diagnostic stays INHIBITED. Keep J4 disconnected and manufacturing on hold.

## U258 · Store one byte per pending step

The [patch](compact.patch) keeps the full time of the last expiry check. If at least 100 ms have elapsed since that check, every pending step has expired. Otherwise a step that survived the last check was then at most 99 ms old and can now be at most 198 ms old. Subtracting the stored low byte from the current time modulo 256 gives the exact age in this range. A compile-time check limits the lifetime to 128 ms. A backwards check time clears pending entries by unsigned subtraction.

The single Hall producer supplies ordered samples. The patch rejects a sample older than the newest pending step. Expired steps form a prefix even across the ring boundary. Binary search examines at most seven ages for expiry, compared with up to 100 sequential removals. A reversal cancels the oldest opposite steps in one operation. An append may still write up to 100 bytes inside the lock. Measure the actual duration on target before adoption.

## U259 · Compare with the full timestamps

The [sanitized host test](check.sh) extracts the prior implementation from a hash-checked U246 copy and compares it with the patched queue. The [comparison](compare.c) enumerates 515,000 prefix splits across all head positions and lengths. It also runs 250,000 ordered mixed operations, including delayed samples, saturation, reversals, reads and long time jumps. It checks the ring head, signed count and every live age. Regressing time and unordered samples are separate rejection tests. The publication overlap and turn lifetime scenarios also replay against their previous recorded results.

## U260 and U261 · Verify the build and read the target symbol

The [target replay](target.sh) checks 46 host tests normally and with AddressSanitizer and UndefinedBehaviorSanitizer. Two independent ESP-IDF 5.3.6 INHIBITED builds matched the [four artifact hashes](images.sha256). The [size check](measure.sh) builds U247 and U260 separately, verifies each artifact against its own pins, then reads the local data symbol from each target ELF using Xtensa nm.

| Configuration | [ESP32-S3 s_ui bytes](sizes.txt) | Host fixture bytes |
|---|---:|---:|
| Full timestamps | 1,040 | 1,040 |
| Compact queue | 352 | 352 |

The 688-byte reduction applies to this symbol. It does not measure heap, stack, total RAM or task latency. The earlier host fixture without the queue used 240 bytes. The [polling study](../polling/README.md) still exposes phase-dependent loss of clean input.

From the integration checkout run `sh docs/rfq03/turntime/check.sh /Users/bennet/Desktop/temper`. With the [ESP-IDF environment](../UI.md) active, run `sh docs/rfq03/turntime/build.sh /Users/bennet/Desktop/temper`. Both use disposable copies. No image is installed.
