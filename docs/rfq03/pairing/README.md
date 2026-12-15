# J4 revision review and readback tests

**14 December 2026 · Keep stage15b and R8-VIA disconnected.** The root `hardware/CURRENT.tsv` selects stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Both baseline checks passed against the 69 identities. The [current-pair check](../interface/README.md) still blocks the 15 V output on J4.1 against the controller's logic readback. No revision was promoted.

The [s57 history](inputs.sha256) is separate. This comparison uses the exact s57 order board `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` and [R8-VIA controller](../interface/inputs.sha256) `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. The quote includes no power board. The previous work had already documented the change. The new evidence independently checks the actual order artifacts and firmware timing.

The [U55 check](../coordination/README.md) also verifies the s57 F2, R130 and J11 order identifiers and series nets. The [U57 route study](../routing/README.md) keeps both alternative traces on disposable copies.

## What changed on pin 1

| Power revision | Documented contact role | Consequence for R8 |
|---|---|---|
| Stage15b | PS1.4, 15 V | Incompatible. Leaving pin 1 open also loses feedback. |
| Stage 38 | Power decisions record removal of PS1 and an unused J4.1 | No readback signal. |
| s48 and s49 | Decision 67 brings out BIAS_GOOD through R146. The later change record describes it as high at healthy idle. | A common net name alone misses this idle-state mismatch. |
| Stage 50 change | The heartbeat gate follows PERMIT. Controller C49 moves the supply onto J13 and assigns GPIO35 to readback. | The expected behavior is low at idle and high after a permitted start with healthy bias. |
| Archived s57 | [Actual endpoint groups](s57.txt) put R135 on PERMIT and return U40 through R146 to J4.1. | The [R8 endpoints](../interface/controller.txt) agree with that intent. Physical behavior is unverified. |

Stages 38–50 above are decision history only. The separate [s57 calculation](../margin/README.md) evaluates the readback network using the fitted values. This comparison does not resolve the historical power board's own protection, isolation, assembly or release questions.

## What was verified locally

The checker uses KiCad 10.0.4 to export the two schematic netlists again and pcbnew to enumerate pads in each routed file. Rust checks exact values and net names at 1,046 historical power pins and 1,061 controller pins. The power layout also contains 59 individually numbered test pads and seven extra physical pads sharing the same numbers, values and nets as their partners on C21–C23, C151–C152 and F1. The comparator handles these explicitly and ignores unnumbered mechanical pads with no net. It checks 83 endpoint assignments per side, including all 16 contacts and both feedback paths. It rejects extra branches on the monitored feedback nets.

The power BOM has 371 references and 374 placement records. The historical P03 exceptions BR1, F1 and RV1 have positions only. R8 has 343 fitted references and 343 placement records. J11 is an unfitted land. [Every value difference and omission](deltas.txt) is explicit. The columns give side, schematic value, order value or dash, and affected references. This records existing differences including U21 and the R8 resistor changes. It grants no substitution approvals. The checker also verifies 12 exact part and catalog identities in the selected circuits. Placement rotations, physical pin order at the mating face, resistance under load and fabricated continuity remain separate checks.

The [fault path extension](../protection/README.md) covers 57 part identities and 228 pin roles, some shared with the original check. The [Rust test](audit.rs) rejects nine original and fourteen additional corruptions in the input replay, including changes made on the board and schematic together. On a synthetic disconnected cable it rejects every single open, pair swap and pair bridge. Three swaps among contacts 2, 4 and 15 would escape a check based only on ground names.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/pairing/check.sh "$root"
```

An optional second argument accepts an existing detached-cable continuity matrix. Use 16 rows in s57 contact-number order. Each row has exactly 16 digits in controller contact-number order, with 1 for continuity and 0 for no continuity. The candidate mapping expects a single 1 at the matching column. Any other result fails this comparison. The file has no header or separators. No actual cable data was available. Software cannot establish that numbering, measurement sensitivity, connector keying or test conditions were correct.

## Firmware regression

The [host harness](sample.c) compiles the actual ESP32 `power_bias_step` adapter with its platform logic. It replaces time, GPIO and binding telemetry with scripted inputs. The [historical replay](../u41/controls.sh) reconstructs the U41 version from the Git tree and verifies the historical hashes before requiring the exact old failures. The [new run](../build.txt) applies the same stimuli to the revised R8 preparation.

| Expected to stay clear at the challenged sample | U41 false trips | Revised |
|---|---:|---:|
| PERMIT low at both polls, intervening pulse | 6,000 / 8,000 | 0 / 8,000 |
| PERMIT high at both polls, intervening restart | 6,000 / 8,000 | 0 / 8,000 |
| Failed samples span only 19,999 µs | 999 / 1,000 | 0 / 1,000 |
| Isolated low samples separated by 20,001 µs | 999 / 1,000 | 0 / 1,000 |
| Gaps of a full 32-bit microsecond or millisecond cycle plus 10 ms | 1 / 2 | 0 / 2 |

Previously, an edge could start a new PERMIT interval while the old failure history survived if the new interval had already cleared its 2 ms blanking time. The adapter now starts fresh evidence at the recorded boundary and preserves a latched idle fault. Microsecond timestamps remove the rounding error. A full-width gap check runs before modular arithmetic. In the tests, continuing bad readings still trip on the expected sample, including across both clock boundaries. The 2 ms blanking, three-of-eight idle rule and 20 ms running threshold are unchanged.

**Scope limit.** The application can only evaluate samples and edges it observes. Repeated gaps longer than 20 ms restart the running check and cannot establish continuous loss under the current rule. The 30 ms diagnostic claim assumes regular 10 ms service. No scheduler guarantee, output timing or physical shutdown was measured. The diagnostic is still INHIBITED.
