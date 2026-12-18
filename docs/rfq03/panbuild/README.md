# Detector-loss diagnostic for ESP32-S3 · U429–U431

The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold. The two disposable firmware images use INHIBITED mode. No device was flashed.

**U429 · Isolate the change.** The [overlay](apply.sh) carries the [U413 unavailable status](../panfault/unavailable.patch) onto the [U394 diagnostic](../retrybuild/images.sha256). It translates five hunk addresses because the U413 host harness has an additional eleven-line Start check. All four resulting [source hashes](applied.sha256) must match. This isolates detector loss from the later host experiments with Stop, observation identity, replacement timing and preconditions.

**U430 · Inspect the linked path.** In the [linked evidence](target.tsv), all four state handlers call the shared guard. The unavailable status is 2. In PREHEAT and HEATING, a false return branches past the call to the C1 temperature controller. The message helper retains both the C1 stop and the ordinary request withdrawal calls.

A linear disassembly of HEATING passed over a real call. Two bytes after a jump were decoded together with the first byte of the next block. The [inspection](trace.sh) requires both timer branches to point to `0x4200ae66`, then disassembles from that address. The guard is at `0x4200ae6b`, the failure branch at `0x4200ae6e` and the controller call at `0x4200aed7`. These addresses apply only to the pinned ELF.

Both initialization functions remain in the discarded sections and the pulse service still returns false. The image supplies no successful native detection evidence. The [controlled C1 comparison](../panloop/README.md) exercises the failure path on a host with simulated sensor and stage inputs.

**U431 · Reproduce the image.** Both normal and sanitized host runs passed 46/46, including the unchanged transition and C1 tests. The two independent builds matched all [four artifacts](images.sha256). Application and ELF hashes differ from U394. Bootloader and partition table hashes are unchanged. The log includes the original parent's separate 45-test check.

With the project's ESP-IDF 5.3.6 environment active, run `sh docs/rfq03/panbuild/check.sh /Users/bennet/Desktop/temper` from the integration checkout. The runner checks the power-mode guards, link evidence and byte identity, then removes the temporary build directories.
