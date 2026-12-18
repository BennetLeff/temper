# Separate controller feedback pair · U505–U510

**Keep J4 disconnected.** The original root's `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. It supplies 15 V at J4.1 and has no qualified J16 transmitter. The [original R8-VIA](../originals.sha256) expects logic at J4.1. Keep RFQ 03 unchanged. No build, wiring, powering, substitution or manufacturing release follows from this experiment.

## U505 · Remove the 15 V path to GPIO35 on a copy

Start from the [verified U357 controller](../clockstitch/outputs.sha256), descended from the RFQ controller PCB with SHA-256 `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea`. Only the copies in this experiment carry the new assignments.

| Contact | [Sheet](feedback.patch) and [routing](board.patch) on the split trial |
|---|---|
| J4.1 | One plated contact, explicitly unconnected. The old cable can still make this pad live. Leave cavity 1 vacant at both ends, exclude legacy cables by design and verify loose harnesses individually. |
| J4.2 through J4.16 | All fifteen previous assignments retained. Pins 2, 4 and 15 remain on controller ground. |
| J16.1 | New input at (220.600, 74.150) mm, connected through the existing via at (220.600, 72.100) to R124.1. |
| J16.2 | Controller ground at (221.850, 74.150) mm, routed to the ground via at (223.000, 73.000). |
| J16 mechanical pads | Two unassigned retention pads. |

J16 is a top-entry JST GH BM02B-GHS-TBT(LF)(SN). The embedded footprint is adapted from the [KiCad libraries](https://www.kicad.org/libraries/license/) by the KiCad Library Team and contributors, CC BY-SA 4.0 with the KiCad exception. [Input hashes](patched.sha256) pin the KiCad 10.0.4 JST footprint, the patched board before refill and its sheet. The trial adds placement, identifiers, project fields and net assignments.

The [split copy](split.sha256) drops 18 routed strokes and one via, adds two 0.20 mm front strokes including the return, and reduces routed signal length from 215.914392 to 22.366719 mm. Through R124, 10 kΩ, the signal still reaches U4.28 with R123, 1 MΩ, and C97, 1 nF, to ground. The absent source leaves a passive pull-down. There is no high drive. The [U475 model](../edgewire/README.md) needs a different receiver bias and a supervised transmitter. Adding pull-ups would change the disconnected state. A level alone cannot authorize heating. See [return faults](../j16return/README.md) and [physical fit](../j16fit/README.md).

## U506–U507 · Check the bare split first

[Run DRC](drc.sh) three times per row with all track errors, all severities and schematic parity. Require empty violation, unconnected and parity sets on every run. Pin the project, custom rules, local libraries and single-thread settings. Check hashes after each comparison.

| KiCad version | Zone state | Ignored checks | U505 | Combined |
|---|---|---:|---:|---:|
| 10.99.0 | Refilled on each run | 0 | 3 passed | 3 passed |
| 10.99.0 | Saved fill | 0 | 3 passed | 3 passed |
| 10.0.4 | Saved fill | 4 inherited, via centring enabled | 3 passed | 3 passed |

An early experiment saved the board under a different basename and picked up default project rules. That produced an invalid 0.20 mm minimum in place of the project’s 0.15 mm and a capped 199 track-width reports. Discard that run. The [replay](prepare.sh) now preserves the basename and restores project settings after saving. An actual missing J16 MPN was corrected along with the source instance.

The [inventory comparison](inspect.rs) starts from 1,061 original pin assignments. The only changes are J4.1, R124.1 and two added J16 contacts. Both split and combined sheets have 1,063 endpoints. Six X2 copper layers each contain just one flash for the isolated J4.1 net. J16 land, mask and paste checks and [nine negative controls](negative.sh) catch incomplete or modified records. These checks establish digital layout consistency only.

## U508–U510 · Combine the J3, U4 and J16 changes

[Build the combined copy](combine.sh) by applying the [J3 moves](../j3gap/README.md) and the [U4 opening changes](../u4print/README.md) to U505. Only the J3 adapter's expected item totals change. Check the four changed placements, ten moved pads and 23 routing records against the split copy. Check the [combined hashes](merged.sha256) before and after DRC.

- [Copper comparisons](planes.sh) preserve all 56 original layer results and match all eight revised J3 branches. Two independent extractions agree on routed strokes.
- [U4 comparison](region.sh) matches the nine aperture macros, tools and flashes and the fourteen local plated holes against [the extracted reference](u4.txt). Rebuild the reference with `sh region.sh new.gtp drills` on the [U504 outputs](../u4print/outputs.sha256).
- The [DFM and layout replay](fit.sh) passes the existing DFM rules and 22 layout checks. Its historical height and connector tables omit J16. The independent [J16 fit study](../j16fit/README.md) uses the actual STEP body in a historical assembly.
- The combined board has 5,678 strokes and 1,334 vias. Ordinary front mask and paste openings still intersect 166 and 154 via sites respectively, with none on the rear. J16 introduces no contact. Its closest plotted mask or paste edge is 0.742365 mm from a via drill edge. A deliberately moved hole fails. The process still needs filled and capped vias, registration and print evidence.
- The feedback projections are separate from the original 56 records. On this combined copy the nominal uncovered areas on front and rear are 0.002940967 and 0.017283938 mm² for bias_good_j16, and 0.008922289 and 0.031425958 mm² for BIAS_GOOD_RB. The [follow-up route](../j16gap/README.md) addresses a nonterminal rear gap after the [parts correction](../j16parts/README.md). Plane coverage alone cannot establish immunity.

## Replay

Use the [controller replay](../LOCAL.md) to regenerate U357, or run `sh docs/rfq03/j4split/check.sh /absolute/path/to/temper "$U357_DIRECTORY"` from the integration checkout with the same environment. The supplied directory must match the full U357 output manifest. The scripts use temporary working copies. The [source recovery](../c53source/README.md), [proposed Atopile edits](../j4source/README.md) and [synthetic regeneration](../j16regen/README.md) distinguish the original, edited and regenerated sheets.
