# Verifying a local batch · U618

A valid report needs a complete set of digests and the expected observations inside the logs. The [fixture](../test-collector.sh) removes the trial log's entry from a checksum list, leaving the file in place. Checking only the listed digests succeeds. The new [file check](seal.py) rejects the incomplete list before the [marker check](audit.rs) runs.

From the integration checkout use `sh docs/rfq03/receipts/check.sh "$REPORT"` for the 80 host suites. Append `--images` for the 97-suite record. Both modes require a pass row and the exact expected [markers](markers.tsv) for every suite. These include failure controls. Passing them retains the recorded release holds.

The file check reads the ASCII status table, derives the expected log names and requires exactly one SHA-256 entry per log and table. The ordinary collector writes power, controller and independent status tables. Their concatenation must match the status body in order. A separately assembled batch may instead have just the aggregate status and the logs. Never mix the formats. Other .log and .tsv files are rejected. Use the original evidence directory for reading and a new directory for each collected report.

The test covers a missing log digest, missing status digest, duplicated entries, a path outside the directory, a missing group, an extra report, a linked log, changed content and inconsistent group membership after rehashing. It also tests a valid combined record. The existing marker checks still reject omissions and swapped reports after all file hashes have been recomputed.

These checks detect incomplete or inconsistent local records. They do not authenticate the producer, infer success for a stopped job, or prove a single uninterrupted execution. A rerun in batches needs explicit provenance for the retained and repeated stages. Keep the original partial logs separate from the verified batch.

## Comparing a host report with its expanded copy · U629

Use this check when both records are meant to contain the **same host evidence**. From the integration checkout run the command below with two distinct report directories.

```sh
python3 -IB docs/rfq03/receipts/index.py "$HOST_REPORT" "$FULL_REPORT" >run.tsv
```

The [indexer](index.py) audits each report, requires the host status rows at the start of the expanded report, then compares every common log byte for byte. It records the file size, required observation count and SHA-256 digest for each suite. The count includes repeated observation lines when required by [the marker list](markers.tsv). The collector fixtures change an unrelated log line and reorder two status rows in turn, recomputing all affected hashes. Both individually valid reports fail the pair comparison.

Two independent runs may differ in timestamps, paths or timings. Compare those with the individual audits. The joint index is useful when verifying that extending an existing record with image results preserves its host evidence unchanged.

## Verified batch · 18 December 2026 · U631–U633

**All 97 suite records passed. Keep stage15b and R8-VIA disconnected and retain the manufacturing hold.** The [per-suite index](run-20261218.tsv) contains 80 host logs with 257 expected observations and 17 image logs with 172. The [record digests](record-20261218.sha256) cover the joint index, two checksum manifests and the supplementary logs. Failure controls and incompatible hardware are among the required observations.

The host report combines 78 independent checks, the fresh power-board trials and the extended controller replay. The first independent run completed 69 host checks and five image configurations. Nine additional host checks ran separately. The remaining twelve image configurations ran in two batches of six after the interruption, including a fresh run of the interrupted configuration. Each target comparison used two independent INHIBITED builds. This was a recovery in batches, with no firmware installation.

The controller log contains the completed stages through U199 from the original RFQ replay and the subsequent stages from the retained scratch copy. The incomplete placement output is excluded and that stage ran again. The [strict comparison](../replayids/README.md) confirmed both rear plots and the two PCB identities. The extended driver then finished all 123 distinct controller checks with 143 required line occurrences. The U531 and U546 output directories match the earlier independent builds byte for byte. The 69 original hardware inputs, selected stage15b PCB and original source list were checked again.

The [review pair](../reviewpair/README.md), [post geometry](../postcheck/README.md), [long-first timing](../phaseorder/README.md), [U21 full reel](../u21reel/README.md), [rail detector](../railbudget/README.md), [single-pulse comparison](../pulseguard/README.md), [earlier deadline](../earlyframe/README.md) and [repeated pulses](../pulsetrain/README.md) passed separately. They do not add to the 97-suite count.

The local evidence directory is `worktrees/rfq03-record-u628` under the original Temper root. The name identifies the most recent design trial included. The raw logs remain local. To verify the stored run, start in the integration checkout and set `RECORD` to that directory.

```sh
set -eu
checks="$PWD/docs/rfq03/receipts"
(cd "$RECORD" && shasum -a256 --quiet -c "$checks/record-20261218.sha256")
result=$(mktemp)
trap 'rm -f "$result"' EXIT
python3 -IB "$checks/index.py" "$RECORD/host" "$RECORD/full" >"$result"
cmp "$result" "$checks/run-20261218.tsv"
```

A later fresh run can produce different log hashes. The marker checks and retained input hashes are the acceptance tests for new runs. The dated digests identify this one.
