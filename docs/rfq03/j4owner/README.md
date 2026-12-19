# J4-B source trial on stage15b

**Keep the existing boards disconnected. This experimental source has no manufacturing or powered-test release.** The original root selects stage15b PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. The [source patch](source.patch) applies only to a separate copy of the power owner at commit `d5b1e9995504f1ee7b6439a57f998d73125b3352`, under `zapote/power-stage-120v`. The [edge qualification patch](edges.patch) is applied after the J4-A patch. All four original Atopile files must match the selected baseline.

## What changes

- J4.1 receives the buffered status through R154 and R155. The source keeps PS1.4 on `v15_selv` and leaves J4.2 through J4.16 assigned as before. Board-only items such as TP12 require a separate copper check.
- U59 conditions PERMIT. U54 captures a rising request when clear is released. U55 qualifies both legs at R6 and R14. U56 drives the feedback resistor pair separately. The original U40 veto remains connected to both driver-disable gates.
- U51 monitors raw and filtered bias faults and BUS_FAULT. Its output gates the U52 local oscillator and clears the U53 one-shot. U58 combines that result with U57 power reset to clear U60 and U61. Those stages shift in a HIGH over two rising clock edges. U61 releases the asynchronous clear on U54. A held request cannot generate a fresh clock edge on its own in the ideal logic model.

**The oscillator sits after the isolation crossings.** It cannot detect a monitor output stuck in its healthy state. U53 can also trigger when clear rises with A low and B high. The extra stages reject that pulse alone in the settled model. A burst of clock activity followed by a stop can still qualify until timeout. Shared faults, glitches on PERMIT, partial power, recovery timing, line leakage and tied conductors need separate analysis. The signal name `permit_safe` is only a net identifier.

## Replay

From the integration checkout, set `UV_CACHE_DIR` to an offline uv cache containing Atopile 0.2.69 for Python 3.12 and dependencies. Run `sh docs/rfq03/j4owner/check.sh /Users/bennet/Desktop/temper`. The runner needs the original root, owner Git objects, Rust, jq, uv and Python 3.12. It builds in a temporary copy, verifies telemetry is disabled, and uses the existing [Python socket guard](../atonames/offline/sitecustomize.py). The compiler reports implicit declaration deprecations on both the unchanged and trial source.

The [checker](verify.rs) starts from 351 owner parts and 1,011 pins. It checks 214 compiled nets and all 1,113 pins against the original plus [three changed connections and 102 added pins](delta.tsv). [Attribute checks](attributes.sh) preserve every original resolved component and verify the [29 additions](parts.tsv), including passive values. Eight netlist mutations and one resolved part substitution must fail.

Use the compiler's resolved component attributes for part identification. Atopile 0.2.69 groups `libsource` entries by footprint in `atopile/netlist.py`. The first part number in each footprint group differs from the resolved selection on 191 original references and 208 trial references. For example, U54 shares its footprint with U53 but needs the D flip-flop. The checker confirms this grouping independently of the resolved attribute comparison. No purchasing file is generated.
