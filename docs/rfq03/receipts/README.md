# Verifying a local batch · U618

A valid report needs a complete set of digests and the expected observations inside the logs. The [fixture](../test-collector.sh) removes the trial log's entry from a checksum list, leaving the file in place. Checking only the listed digests succeeds. The new [file check](seal.py) rejects the incomplete list before the [marker check](audit.rs) runs.

From the integration checkout use `sh docs/rfq03/receipts/check.sh "$REPORT"` for the 80 host suites. Append `--images` for the 97-suite record. Both modes require a pass row and the exact expected [markers](markers.tsv) for every suite. These include failure controls. Passing them retains the recorded release holds.

The file check reads the ASCII status table, derives the expected log names and requires exactly one SHA-256 entry per log and table. The ordinary collector writes power, controller and independent status tables. Their concatenation must match the status body in order. A separately assembled batch may instead have just the aggregate status and the logs. Never mix the formats. Other .log and .tsv files are rejected. Use the original evidence directory for reading and a new directory for each collected report.

The test covers a missing log digest, missing status digest, duplicated entries, a path outside the directory, a missing group, an extra report, a linked log, changed content and inconsistent group membership after rehashing. It also tests a valid combined record. The existing marker checks still reject omissions and swapped reports after all file hashes have been recomputed.

These checks detect incomplete or inconsistent local records. They do not authenticate the producer, infer success for a stopped job, or prove a single uninterrupted execution. A rerun in batches needs explicit provenance for the retained and repeated stages. Keep the original partial logs separate from the verified batch.
