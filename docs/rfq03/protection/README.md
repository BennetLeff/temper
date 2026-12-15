# Archived s57 and R8-VIA fault path

**14 December 2026 · Offline review.** The candidate in `hardware/CURRENT.tsv` remains native-21 stage15b. [Keep stage15b and R8-VIA disconnected](../interface/README.md). This study concerns the [separately pinned s57 and R8 archives](../pairing/README.md). RFQ 03 excludes the power board. No board, quote, diagnostic image or supplier file changed.

## Two corrections to the historical notes

| Record | What the archived design implements | What changes in review |
|---|---|---|
| Power-stage `FAULT-INTERFACE.md` introduction | s57 U14 pin 5 and C48 pin 1 use HOT5. U14 pins 1 and 6 share the R50 pull-up and drive U15. The stage 48 paragraph describes this change. | Remove credit for a separately powered V15_LS supervisor. A collapsing HOT5 rail still needs separate evaluation. |
| Controller `README.md` RTD single-cause row | A low at either window output or RTD_RAIL_OK releases U35. R56 and R65 pull the fault line **high**. U23 inverts this into a low health input at U22.5. U9 passes the fault to U8 pin 14, P11. | Interpret P11 high as a fault. The window and rail health signals are active low on failure. The firmware already interprets the fault correctly. |

The RTD case assumes valid logic supplies. [TI's U35 function table](https://www.ti.com/lit/ds/symlink/sn74lvc1g38.pdf) shows the open-drain NAND behavior. See the [U9 buffer](https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf) and [U8 PW package](https://www.ti.com/lit/ds/symlink/tca9555.pdf) pin maps. The reference numbers in this paragraph belong to the controller.

## Logic and readback

[Pairing](../pairing/check.sh) re-exports both KiCad schematics and routed layouts, then checks the BOMs and placement lists. [Additional checks](path.rs) cover 228 pin assignments, 52 exact net memberships and 57 part and catalog identities. In the [power](section.txt) and [controller](controller.txt) lists, a leading plus permits other branches. Exact nets include PCB-only test points. Fourteen altered records exercise these checks alongside the original nine.

[Settled logic](logic.rs) resolves each gate connection by its physical pad. It evaluates six power faults, nine controller inputs, both prior latch states, both run levels and four reset transitions. All 524,288 combinations agreed with the expected latch, PERMIT and readback states. With valid supplies, a sustained fault clears permission. Fault removal alone leaves the cleared latch clear. A healthy falling reset request can set it. U37 also requires RUN_EN. Correlated inputs are varied independently to expose individual mistakes.

The [C test](expander.c) exercised all 65,536 raw words through R8's actual decoder. P11 was active high throughout. Exactly 4,096 words satisfied the thermal predicate with fresh data. The test covers 50,000 and 50,001 µs sample ages, a backward timestamp, a failed poll and an intentionally inverted decoder. Thermal clearance alone cannot grant permission.

## Filter and open-wire sensitivity

The isolated branch passes through R134, C167 and U47 before U13. The two CT channels enter U13 directly. Applying the isolated branch's delay to CT trips would be incorrect.

| Assumption at the isolated branch | Calculated result |
|---|---:|
| C55 original slow step, 0 to 3.135 V, 1.01 kΩ and 105 pF, including 6.5 ns | 107.02 ns |
| Same assumed threshold and delay, high reduced by 0.4 V | 134.89 ns |
| Also include 4.5 pF typical U47 input capacitance | 140.40 ns |
| Fast RC toward 3.465 V, from 0 V to 1.48 V | 52.39 ns |
| Same fast RC, from 0.4 V to 1.48 V | 40.86 ns |

**Pulse spacing matters.** With 1 kΩ, 104.5 pF and a 3.3 V source, two 40 ns pulses separated by 20 ns produce peaks of 1.050 and 1.641 V. The second crosses the lower 1.48 V threshold used by C55. It remains below the upper 1.92 V value. The modeled gap at equality is 53.13 ns. This is an input-voltage example. Whether an actual device responds or a clear pulse reaches the latch remains unknown.

**Opening J4.10.** The standalone interlock's 20 µA total leakage assumption gives 2.933 V at 3.135 V through R61 at 10.1 kΩ. In the R8 archive both U23 and U9 load this net. With 500 pF retained plus their 9 pF combined typical capacitance, the model reaches 2.0 V in 5.89 µs and the 2.7 V interface target in 13.02 µs. The latter requires a sink below 43.07 µA. At 40 µA the steady level is 2.731 V, or 2.704 V with a 1 MΩ load. At 45 µA the 2.7 V target is unreachable, although the line can still switch a receiver. Actual aggregate leakage and cable capacitance are unknown.

The [calculation](edges.rs) and [independent transient deck](edges.cir) agree on six quantities. [Results](results.txt) include all input cases. The script rejects six independently altered readings. These ideal RC models omit bounce, interference, output dynamics, cable inductance, return shifts, supply collapse and input current variation. Agreement checks the arithmetic.

### Timing sources and limits

- [C55 inputs and interface documents](inputs.sha256) pin the original calculations. The [U47 data sheet](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) specifies the 1.48–1.92 V range at 3 V. Applying that row over the supply sweep is an inherited assumption. The [U9 isolator](https://e.chipanalog.com/Public/Uploads/uploadfile/files/20250123/CAIS372xdatasheetVersion1.08en20241217.pdf) gives a 0.4 V allowance at 2 mA. A reduced ideal step illustrates sensitivity to that allowance.
- The [U23 inverter](https://www.ti.com/lit/ds/symlink/sn74lvc14a.pdf) and [U9 buffer](https://www.ti.com/lit/ds/symlink/sn74lvc244a.pdf) each list input currents up to 5 µA at the 85 °C range and 20 µA at the 125 °C range under specific input and supply tests. The 10 and 40 µA sums are stress cases. The tables do not bound every intermediate voltage. A slow open-wire edge at U9 still needs qualification.
- The [U13 OR gate](https://www.ti.com/lit/ds/symlink/sn74lvc1g332.pdf) 4.5 ns figure assumes 15 pF and the 85 °C range. The [U22 NAND](https://assets.nexperia.com/documents/data-sheet/74HC_HCT30.pdf) delay table lacks a 3.3 V row. The [U20 flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) specifies a 2.7 ns minimum clear pulse at 3.3 V. Actual pulse width, loading and recovery timing are unknown. No complete fault-to-current-cessation time follows.

## Reset request

The controller requires at least 1 ms of healthy inputs before a new falling reset edge. The topology has no 1 ms timer on the J4 fault path. In the [host comparison](reset_test.c), a simulated active-mode binding accepted a confirmed request at the instant BUS_FAULT cleared. It also accepted backward time at the request rate check and the gate wait. **The U47 INHIBITED diagnostic has no active reset command.**

The [candidate patch](reset.patch) is confined to a temporary copy of the exact R8 binding. It waits 1 ms, rechecks available evidence including ADC freshness, and rejects short waits and observed time reversals. The test checks the one-second rate boundary, refusal without confirmation, 17 adverse schedules and both clock regressions. The original issued immediately before the scheduled changes. The candidate refused all 17, passed the existing 40 binding tests, and issued at 1,000 µs on the healthy fake clock. A refusal causes no automatic retry.

**Still unresolved.** A 200 µs fault from 400 to 600 µs passed unseen between the two observations. The expander can return the same cached sample twice. The reset API cannot establish continuous health for every source. Keep the patch experimental until independent evidence covers the entire interval, including input changes between samples. No reset or gate was exercised on a board.

**Update U53–U54.** The [receiver study](../history/README.md) tests the entire interval grid, including the 200 µs case and a fault after the final observation. Only the model with continuous coverage rejected all recovered pulses.

## Replay

Run from the integration checkout with the original Mac worktrees available.

```sh
root=/Users/bennet/Desktop/temper
sh docs/rfq03/protection/check.sh "$root"
sh docs/rfq03/verify-ui.sh "$root"
```

[Selected replay output](replay.txt) records the 14 December run. KiCad 10.0.4 emitted a wxApp initialization warning when loading the controller without its GUI. A separate load reproduced the warning and returned all 347 footprints with J3 matching the four recorded nets. The schematic export and PCB check agreed on all 1,061 numbered controller pins.

The first command performs pin, logic and transient checks. The second reconstructs the diagnostic and runs the [separate host comparison](reset.sh) with address and undefined-behavior sanitizers. The candidate never enters the target build. The [full replay](../check.sh) includes both commands and the [copper study](../clearing/README.md).
