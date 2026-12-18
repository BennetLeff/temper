# U61 feedback path · 17 December 2026

Root `hardware/CURRENT.tsv` selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. **Keep stage15b and R8-VIA disconnected.** Stage15b supplies 15 V at J4.1. U61 is a separate engineering alternative. Manufacturing and powered tests remain on hold.

| Decision | Evidence | Result |
|---|---|---|
| U456 · Rebuild and compare | [Fresh source and archive exports](evaluate.sh) | The rebuilt U61 PCB differs from s57. The schematic bytes and complete sorted component, pad, pin and net records agree. |
| U457 · Verify supervision | [134 endpoints](endpoints.tsv) | Three monitor domains, PERMIT, U40, both driver disables and GPIO35 retain the same connectivity and modeled values. |
| U458 · Challenge feedback | [Independent transient](witness.cir) and [results](readings.tsv) | In the 47 kΩ leakage case GPIO35 can report HIGH with U40 low. The two-sample sequence cannot establish valid supervision. |

## Evidence boundary

| Input | SHA-256 |
|---|---|
| U61 power PCB, rebuilt with [the pinned source replay](../integration/build.sh) | `4817438a8767e86a701c48b038752613d9c94e11099f55f5dbb2beb714d8608b` |
| Archived s57 PCB | `609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19` |
| Power schematic, both exports | `cced012ce8b9f703c281405bf8094c53ffeb9dd1f442c6a7832bcf676ec7045f` |
| R8-VIA controller PCB | `6dc18e60b5d52bc079b11284bbcb4ebac08c07a96a4a2a672034d10ab7c0edea` |

The script checks the original archive and design sources, rebuilds U61, exports both power boards independently and checks both against the same R8-VIA and archived order data. The BOM and placement inputs describe the assumed configuration. They provide no evidence of parts physically fitted to U61. The [net rules](nets.txt) require exact fanout except for selected supply contacts marked `+`. Test pads are PCB-only. Some schematic pins are typed passive. Their functions follow the pinned parts and design intent.

## Which signals can disagree

U30 and U31 feed U43 and U44. D18 and D20 combine the high-side monitor paths with U29 on the low-side monitor node. U45 and U32 carry the heartbeat to U46. Despite its name, `hsb_good` at U46.1 comes from PERMIT through R135. The other U46 input is the received heartbeat. R132, C164, C165, D19, C166 and R133 lead to U40's hold input.

U40.4 drives TP19, U22.2 and U23.2 **before** R146. Each NAND combines this signal with its local PERMIT path and drives U1.5 or U2.5. With U40 low, both ideal disable outputs stay high. A false GPIO35 reading alone does not imply that either driver enabled. After R146 (220 kΩ), J4.1 reaches R124 (10 kΩ) on the controller and GPIO35 with R123 (1 MΩ) and C97 (1 nF) to return.

## Counterexample and limits

With the circuit identity established, the runner repeats the [margin calculation](../margin/README.md) and [bridge sweep](../j4hold/README.md) and compares the numerical results, excluding the archived firmware probe. A separate ngspice run uses explicit resistors, zero pin current, discharged nodes, a 3.135 V rail, 3.015 V high sources, R146 at 217.8 kΩ, R124 at 10.1 kΩ, R123 at 990 kΩ, 2 nF on the line and 1,052 pF at GPIO35.

| Case | 50 µs from PERMIT | 2 ms from PERMIT |
|---|---:|---:|
| Intact, U40 rises after 13.6 µs | 0.128967 V | 2.385663 V |
| 47 kΩ from J4.9 to J4.1, U40 stays low | 0.730162 V | 2.363459 V |

Both samples classify LOW then HIGH using 0.78375 V and 2.35125 V limits. In a separate loss case U40 drops at 12 ms. Ten milliseconds later the modeled pin reads 2.363459 V with the bridge and effectively zero without it. All six results agree with the analytical values within 12 µV.

These are hypothetical source waveforms and loads. U61 routing and artwork differ. The net comparison cannot establish leakage, board or cable parasitics, effective thresholds, monitor timing, output impedance, return noise or physical inhibit behavior. No actual bridge or measured fault rate is claimed.

Run `sh docs/rfq03/u61path/check.sh /Users/bennet/Desktop/temper` from the integration worktree with [the rebuild dependencies](../integration/README.md) and ngspice.
