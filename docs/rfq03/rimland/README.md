# Rim return through +130 µm on all layers · U323–U325

**Zero gaps across 524 samples on the revised controller.** The [extended sweep](first.tsv) first misses at +131 µm on the rear and +142 µm on the front and In2. In3 has no rim pad or trace. One sampled step separates the rear limit from the review threshold. This is projected coverage. Electrical noise, return impedance and tolerance need independent evaluation.

## U323 · Move two resistors and one fan via

From [U320](../masktrial/README.md), the [editor](edit.py) shifts R96 by (+45, 0) µm and R97 by (+100, −50) µm. Both footprints retain their orientations. Eight old trace ends remain within the translated lands, including the locked 0.400 mm v3v3 track. The [check](proof.sh) requires each cap center inside the pad's rectangular core and its radius no larger than the rounded corner radius. All other pad positions stay fixed.

Moving the FAN_TACH via only 120 µm right [failed](rejected.json) with 0.1058 mm clearance to rim_buf_out on In2 against 0.1500 mm required. The [negative control](reject.sh) reproduces that violation. The retained via moves from (182.600, 29.300) to (182.720, 29.420) mm with its two attached segments. No zone settings change. The [measured gap](retained-pairs.tsv) to rim_buf_out stays 0.190685 mm. Length within 0.500 mm of that net increases from 0.200000 to 0.341760 mm, while the close parallel length falls to zero. Review coupling.

## U324 · Recheck plotted geometry

The [unshaped board](route.sha256) retains the 5,694 tracks, 1,328 vias, all three clock projections and all 22 analog checks. The [sweep](inspect.sh) requires zero missing regions at 131 samples per layer, with the original through-terminal allowance. All locked objects stay in place. Both this board and U325 pass saved and refilled 10.99.0 DRC with all checks enabled, stable 10.0.4 with four inherited ignores, DFM and 22 layout checks.

## U325 · Check the combined artwork

The [final trial](outputs.sha256) reuses the U275 shaped U4 stencil. Six copper layers, both masks, rear paste and both drill files agree between U324 and U325. Relative to U321, the [export comparison](art.sh) checks the four relocated front mask and paste flashes, one shifted plated drill, the corresponding In3 flash, unchanged rear mask and paste and unchanged nonplated holes. Other layers have changed routing or refilled copper. Rerun placement export and verify assembly coordinates if the shifts are ever adopted.

The [contact inventory](../viafan/contacts.tsv) retains 166 land contacts, 154 at paste. The [mask screen](mask.tsv) finds 12 individually reachable new front holes within 50 µm. At most seven occur together. All [381 reachable pairs](nets.tsv) through 100 µm share their respective nets. See the [continuous-shift review](../registerdisk/README.md). Keep fill and cap on every via. These disposable studies leave the RFQ unchanged. J4 remains disconnected and manufacturing stays on hold.
