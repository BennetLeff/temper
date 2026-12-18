# Local route exposure · U292–U293

**The 22-move control was rejected.** The [13-move trial](../frontdrill/README.md) excludes the closer approaches identified here. No changed trace gained close parallel length. Several vias moved closer to signals on other nets. These are geometry findings for the disposable R8-VIA controller. Keep J4 disconnected and manufacturing on hold. The original root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`.

## U292 · Measure both ends of each move

[The comparison](risk.rs) verifies the two [geometry identities](boards.sha256) and matches the [22 moves](../frontdrill/moves.tsv) to 22 changed vias and their 44 changed traces. It scans all 7,022 routed items per board. Each via spans every signal layer. A trace sees other traces on its own layer and through vias. Same-net copper is excluded. Use the [earlier capsule model](../clock/sweep.rs) for edge gaps, clipped lengths and the 15° parallel test. The 0.50 mm threshold is a comparison screen.

[The ledger](pairs.tsv) retains every changed-item and peer-net pair with minimum edge gap at most 1 mm on either board. All distances and lengths are mm. For a trace, near length is the union of intervals within 0.50 mm of that peer. Parallel length also requires a straight overlapping projection. For a via, the last two columns sum nearby lengths of the peer's traces across layers. The minimum gap can be to another via even when nearby trace length is zero. Pair rows can overlap and must not be added as unique board exposure. The switch flag marks pairs involving a listed clock, data, drive or selected logic net. Every peer is considered regardless of flag.

## U293 · Retain the tradeoffs

| Moved via | Peer | Prior gap | Trial gap | Prior nearby peer trace | Trial nearby peer trace |
|---|---|---:|---:|---:|---:|
| C34.1 RTD_AVDD | RTD_SCK | 0.349983 | 0.258602 | 1.009011 | 1.311380 |
| R82.2 ref2v5 | ct_zc | 0.681583 | 0.249479 | 0 | 1.225807 |
| R34.2 COIL_REF | COIL_SENSE | 0.669031 | 0.201555 | 0 | 1.062144 |
| R64.2 COIL_FAULT | runaway_healthy | 0.825000 | 0.325000 | 0 | 1.050000 |
| R123.1 BIAS_GOOD_RB | UI_MISO | 0.827082 | 0.473528 | 0 | 0.373092 |
| R1.2 pwm_ha | pwm_ha_mcu | 0.876482 | 0.463015 | 0 | 0 |

R82.2 also clears 0.427200 mm of nearby pwm_ha trace. R154.1 clk moves away from RTD_SCK, from 0.607841 to 1.104782 mm. Among all 98 pairs, the only nonzero parallel lengths are on the rear. The overlap of R82.2 ref2v5 with rx_a_n falls from 2.000000 to 1.800000 mm. U40.1 RIM_HOT loses its entire 0.374963 mm overlap with IL_WDI.

The screen omits pads, plane coupling, adjacent-layer broadside coupling and actual switching activity. It gives neither a crosstalk estimate nor a functional clearance. Check reference noise, temperature measurements and fault/readback activity on the intended assembly.

Invoke [check.sh](check.sh) with the absolute paths of the U280 and 22-via `balanced/geometry.tsv` files, in that order. The five tests cover switching names, layer and same-net exclusion, via reach, interval overlap and crossing geometry.
