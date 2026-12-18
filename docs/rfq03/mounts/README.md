# RFQ 03 mounting clearance trial · U130–U132

**Retain the two-sided courtyards for engineering review.** These are board-only graphics added to disposable copies of UI-K3 and A1-Q1 and their local footprint library. The quote, production generator and panel stay unchanged. No DRC exemption was added.

## U130 · Use the existing mechanical envelopes

The UI worktree's [pinned sources](inputs.sha256) define the stud, boss and standoff centers in tools/floorplan.py. The radii below come from UI_HOLES and TAB_HOLES in layout/world.py. The trial uses the existing copper keep-out radius as a component placement envelope on both faces. This is an engineering choice pending the actual hardware. The keep-outs currently exclude traces, vias and filled copper but allow pads and footprints.

| Board and refs | Drill | Courtyard radius | Basis |
|---|---:|---:|---|
| UI H1–H4 | 7.0 mm | 4.5 mm | Stud opening radius plus 1 mm |
| UI H6–H8 | 3.4 mm | 3.5 mm | 6 mm boss diameter plus 0.5 mm radial allowance |
| Tab H1–H3 | 2.7 mm | 3.0 mm | 5 mm head diameter plus 0.5 mm radial allowance |

UI H5 is an open notch at (22, 56) mm on the PCB. Preserve the notch and its keep-out. The enclosure owner still needs to assess bearing at that edge. No round hole or extra footprint was inserted there.

The [readback](measure.py) verifies every center against (u + 126, 116 − v), the NPTH and assembly exclusions, both circular outlines, and the four-layer rule area's 192 vertices. Its inradius is slightly smaller than the ideal circle. The [measurements](holes.tsv) include the distance from the courtyard centerline to the nearest board edge or cutout and a conservative lower bound using the nearest electrical pad bounding box. Minimum gaps are 0.500 mm to the edge on UI H7/H8 and 1.846 mm to J9 mounting pads on tab H1/H2.

**Tab H3 is the limiting magnet clearance.** Center spacing is 28 mm to the knob axis. Subtracting the 25 mm exclusion radius leaves exactly 3 mm. The assumed 2.5 mm head radius leaves 0.5 mm for combined radial growth and inward displacement. Confirm actual nonmagnetic hardware, assembly tolerance, spacer height, tool access and the installed sensor response. The circular courtyard itself has zero extra margin here.

## U131 · Compare complete individual-board exports

The [artwork test](artwork.py) exercises two comparisons for each board. First add only the graphics to the unmodified board. Then repeat on the [centered and refilled trial](../coverage/centers.py). Each before/after pair must agree byte for byte after normalizing only creation times. All [56 comparisons](plots.tsv) matched across four copper layers, masks, paste, silkscreens, profile, both drill files and Gerber job metadata. Each NPTH tool, position and hit count must also match the independent coordinate table. These are individual board checks. They exclude panelization and do not claim that centering tracks preserves the original copper.

## U132 · Challenge the checks

The centered copies with courtyards passed [18 full-severity checks](drc.tsv), including opens and parity. For each board KiCad 10.0.4 checked saved copper three times and 10.99.0 checked both saved and refilled copper three times each. Zero checks were ignored. The original [expanded report](../coverage/expanded.json) retains the ten warnings.

Increasing UI stud radii to 10 mm and tab radii to 7 mm produced exactly four specific overlap pairs per board in 10.99.0. During development 10.0.4 crashed on the deliberately oversized copies with a Swift array error. Only 10.99.0 supplies overlap-control evidence. The [independent tests](negative.sh) reject loss of a face, undersizing, a shifted center, allowed vias, altered NPTH hits and modified mask artwork on each board. A failed KiCad invocation stops the check.

From the integration checkout, with the [local tools](../coverage/README.md) and KICAD_DEV_CLI configured, run

```sh
sh docs/rfq03/mounts/check.sh /Users/bennet/Desktop/temper
```

Adoption would require updating the owning footprint generator and the local library together, rebuilding the panel and rechecking its exact outputs.
