# J4 bias readback on native-21 stage15b · 17 December 2026

Root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The R8-VIA controller PCB is `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`.

**Keep J4 disconnected. Manufacturing and powered tests remain on hold.** Stage15b supplies 15 V on J4.1. The controller expects a logic signal through R124 to GPIO35. No pin permutation can provide the missing feedback.

| Decision | Evidence | Result |
|---|---|---|
| U438 · Trace the power-side signal | [Monitor and disable paths](paths.txt) | 297 PCB and schematic endpoint checks identify an internal active-high fault signal at U40.4 and TP18. |
| U439 · Rule out passive remapping | [Enumerate role-preserving assignments](check.rs) | Zero complete matches. Only replacing the power-side J4.1 role could close the one-contact deficit while retaining the other 15 roles. |
| U440 · Define feedback acceptance | [64 settled cases](cases.tsv) and [12 source mutations](results.txt) | The raw signal, its inverse, PERMIT, inverted BUS_FAULT and inverted ideal driver disable each fail the receiver contract. |

## What the hardware actually exposes

The [original interface check](../interface/README.md) identifies both supplies, controller input conditioning and contact roles. The additional checks follow three independent monitor channels on stage15b.

| Domain | Comparator, transistor and crossing | U25 input |
|---|---|---|
| Low side | U29, Q7, U32.13 | A, pin 1 |
| High side A | U30, Q8, U33.13 | B, pin 3 |
| High side B | U31, Q9, U34.13 | C, pin 6 |

The pinned `f6_bias.ato` treats any asserted monitor fault or loss of a monitor's input-side power as bad. U25 combines those faults. R126 and C143 filter the result before U40 buffers it. U40.4 drives U22.2 and U23.2 and appears on PCB-only TP18. Each OR gate combines that fault with a local disable from the PERMIT circuit and drives U1.5 or U2.5. J4.10 instead carries U13's combination of the isolated bus fault and two overcurrent flags. A high-side monitor fault can change TP18 with the J4.9 and J4.10 logic levels unchanged.

The role search assigns at most one wire per contact. It tries omitting each receiver contact and substituting the missing role at each source contact. Only J4.1 succeeds in each respective search. Six equivalent assignments count the permutations of three named returns. This arithmetic says nothing about physical return-current paths. Leaving J4.1 open still loses mandatory feedback. The minimum applies to connector roles only. It gives no component count or approved adapter.

## Acceptance conditions for a future revision

The [receiver specification](../../../firmware/README.md#bias_good-read-back-power-board-s48s50-j41-power-stage-open-items-b13-h2) requires PERMIT and valid bias supervision, including a running heartbeat. Its description of another power design supplies the **requirement only**. Stage15b's U40 is a noninverting buffer. No heartbeat qualification appears in the traced path.

- Keep the supply off the feedback contact. Preserve the independent driver inhibits, original returns, other signal roles and separate controller supply.
- Require low at idle and on any reported monitor fault. Require high only when permitted, all three monitors report healthy and supervision is valid. Expose a loss of supervision even if all three fault flags are stuck low. Keep BUS_FAULT independent.
- With all rails healthy at idle, inverted TP18 would report high. With PERMIT high and healthy flags, inverted ideal DIS still reports high after loss of supervision. The final column of the case table is a requirement under settled conditions. The heartbeat column is a hypothetical validity input, absent from the stage15b path.
- A replacement still needs revision-specific source, layout and assembly checks, electrical limits at GPIO35, startup and shutdown timing, open and short fault behavior, partial-power behavior and independent review of protection coverage. The logical model assumes powered, functioning logic. It cannot establish those properties.

## Replay

From the integration worktree run `sh docs/rfq03/biaspath/check.sh /Users/bennet/Desktop/temper`. Use KiCad CLI and pcbnew 10.0.4 with Rust 2021. The runner checks baseline identity and original hashes before and after the temporary export. It requires the original U34 incompatibility, rejects changed monitor, power, return and logic paths, and compares regenerated outputs byte for byte. Success confirms the block.
