# Stage15b bias power and shutdown timing · U799–U806

**20 December 2026 · Offline study only. Keep the boards disconnected. Hold powered tests, orders and fabrication.** The [study archive](Temper-Shutdown-Study.zip) changes five resistors on the [U798 schematic](../field/README.md). No board, sequencer, header, delayed inhibit, PSU substitution or control firmware is supplied. J4 remains incompatible on the original boards.

**PS2 decision.** At 60 kHz the sizing case needs **8.78 W**. The smaller supply has a **7.26 W** budget in the 76 °C, 3,000 m scenario. Plan space for a larger or relocated supply. Keep MPM-20-24 as a study placeholder pending local thermal data. The MPM-30-24 needs a placement change and its own derating review.

**U88 decision.** Keep the current latch unblanked in this copy. A benign stop can still trip it. In the tested all-off cases, current last fell through 2.91 A by **99.27 µs**. A 1 ms mask hid all 24 deliberately short fault packets. Neither elapsed time nor a quiet CT proves extinction or safe restart.

## Inputs and revision

[Extraction](extract.sh) pins the six [simulation and legacy sizing files](inputs.sha256) to `d5b1e9995504f1ee7b6439a57f998d73125b3352` under `zapote/power-stage-120v`. The four stage15b Atopile files match the [source pins](../j4fowner/inputs.sha256). Rebuilds start from U798's verified field study and apply [this patch](source.patch). The 483-part model retains all 1,426 original U798 pins on 277 nets. Controller-fed logic, PS1 loads and the external FIELD_24 contactors are outside PS2's budget.

- The older `native-21/bias_sizing.py` assumes the retired transformer supply. U41 and U42 each use a [RECOM R24C2T25/R](https://recom-power.com/pdf/Econoline/R24C2T25_R.pdf) in single-output mode. The last -R denotes packaging. Its 53% efficiency is typical at the stated test load. The 2 W average and 2.5 W for 5 seconds limits still require thermal derating. U26 supplies both low sides.
- [D33 charge records](edges.tsv) cover 504 simulated cases and a 26-case negative-bias sensitivity. The higher integrated negative-rail charge of 661.205 nC is a proxy for cycle demand. The sizing allowance is 740 nC. Both already include the external gate capacitors. The [IPW65R018CFD7](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipw65r018cfd7-datasheet-en.pdf) typical gate charge at a different drive swing and load cannot establish actual PS2 current.
- The [135 Round 6 grid rows](pans.tsv) cover 180, 220 and 260 mm pan cases in the 28 A scenario. Columns give case, Hz, equivalent µH, equivalent Ω, bank µF, peak A and peak V. These simulations span 32.622–55.999 µH, 1.2135–2.9602 Ω, 38.60–59.18 A and 311.06–449.50 V. Actual hot winding resistance, pan coupling during lift and synchronized current and capacitor voltage at disable are unknown.
- C21–C23 and C151–C152 give 5 × 100 nF. C5/C6 and C38–C41 give 2 × 9 µF + 4 × 100 nF. The older Round 3 trip deck used 0.54 µF and two 2.7 µF capacitors. R22–R25 across the tank bank give 1.88 MΩ, or 0.94 s at 0.50 µF in isolation. That discharge continues long after CT current falls.

## PS2 load

The [calculator](bias.rs) checks component identities and reads the resistor values from the resolved BOM. Each channel takes Q × f, driver current, shunt feed through 4.99 kΩ and duty-weighted 10 kΩ gate pull-down current. The split is 1.24 × (1 + 6.2/10) = 2.009 V. Each monitored domain pays for the 2.2 kΩ reference feed, two divider strings, comparator, isolator, 10 µA LDO allowance and 5 V pull-up once. Branches supplied by the reference feed are counted there only.

- U26 input power uses PS2 voltage times the current for two 17 V channels, one monitor, HOT5 and regulator ground current. The separate heat column is already included.
- U41/U42 each supply one channel, one monitor and feedback at 2.5 × (1 + 63.4/11) = 16.909 V. Input power is the greater of output divided by efficiency and a 35 mA enabled-idle floor. Add two CTRL dividers once. The gate-only column in [loads.tsv](loads.tsv) is a 17 V comparison, already represented in the channel model.
- Reference allowances in mA are 1.5 per driver channel, 1.0 per comparator package, 1.6 per isolator, 12 for HOT5 and 1 for U26 ground. Use 24 V and 50% positive drive duty. Sizing uses 4.4, 1.6, 2.4, 30 and 10 mA respectively, 24.66 V and simultaneous full pull-down allocations. These are sensitivities. The [UCC21550](https://www.ti.com/lit/ds/symlink/ucc21550.pdf), [LM339B](https://www.ti.com/lit/ds/symlink/lm339b.pdf), [ISO7710](https://www.ti.com/lit/ds/symlink/iso7710.pdf) and [AMC1311](https://www.ti.com/lit/ds/symlink/amc1311.pdf) test conditions differ from this application.

| 60 kHz scenario | HS efficiency | PS2 W | PS2 A | Margin at 76 °C | MPM-20 air ceiling |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simulated edge proxy | 50% | 6.440 | 0.268 | +0.818 W | 79.15 °C |
| Sizing | 53% | 8.041 | 0.326 | −0.784 W | 72.97 °C |
| Sizing | 45% | 8.776 | 0.356 | −1.519 W | 70.14 °C |
| Sizing | 40% | 9.385 | 0.381 | −2.128 W | 67.79 °C |

At 45%, 3.8953 W goes to the low side, 2 × 2.4354 W to the high sides and 0.0102 W to CTRL. U26 dissipates 1.380 W and each converter dissipates 1.340 W while delivering 1.096 W. Check their separate local temperatures. The 80 kHz sensitivity reaches 10.619 W outside the normal 35–60 kHz band. Startup, ripple, transient loads, thermal shutdown and converter efficiency over temperature remain unresolved.

### Thermal and physical limits

Use the [MPM-20 curve and note 8](https://www.meanwell.com/Upload/PDF/MPM-20/MPM-20-SPEC.PDF) as in [U798](../field/README.md). Horizontal mounting, at least 100 VAC, 3,000 m and a 10% design reserve are assumptions. At 76 °C local air, read the curve at 79.5 °C. The available output is 21.6 W × 0.37333 × 0.90 = 7.258 W. The sizing load would require 65.4% high-side efficiency here. At 70 °C the 8.813 W budget leaves only 37 mW at 45%. Keep the smaller body as an option only if actual losses and worst local air support it, including low line and startup.

The [MPM-30-24](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF) must retain at least 31.3% of 31.2 W with the same reserve at 45% efficiency, or 33.5% rounded up at 40%. Confirm its own derating curve, orientation, protection, holes and supply before selection. The [stock snapshot](availability.tsv) showed zero JLC units of this model. PS1 and U21 [sourcing](../field/availability.tsv) remains open.

The [placement screen](space.txt) projects 397 other stage15b footprint boxes on both faces. It excludes the 91 × 50 mm controller-side extension reserved for SELV in the owner's 8 October decision. Neither orthogonal orientation of the 69.5 × 39 mm PCB body fits the remaining 290 × 140 mm region without overlap. Near PS2 it intersects J3 and L1 even before clearance. The best 1 mm halo example still intersects three parts. The smaller body has a candidate rectangle. This excludes new support parts, routing, copper and enclosure constraints. No DRC or isolation credit. Compare redistribution against a separately protected mounting that preserves J3's thermal loop, HOT return boundaries and the BR1-only trip path.

## Shutdown model

[ring.rs](ring.rs) starts with all four gates off and lets the antiparallel diodes return energy to a finite, isolated DC bus. Within each segment let s be the current sign, j its magnitude and x = s × Vtank + Vbus + 2 × Vf. Solve L dj/dt = −Rj − x and dx/dt = j × (1/Ctank + 1/Cbus) to the next zero. Continue only when the opposite diode path can conduct. Check energy and bisect the last falling 2.91 A crossing, using the lower [U798 static detector threshold](../field/limits.txt). Each column reports a separate maximum.

| [Sweep](ring.txt) | Starts | Last 2.91 A crossing | Last ideal diode conduction |
| --- | ---: | ---: | ---: |
| Loaded pans, nominal C | 8,640 | 54.66 µs | 68.31 µs |
| Loaded pans, tolerance and phase stress | 77,760 | 61.96 µs | 71.64 µs |
| Removal sensitivity | 36,000 | 99.27 µs | 107.31 µs |

Nominal uses 16 synthetic quadrature phases, buses at 0, 33, 106 V and line crest, and 0.8 V per diode. Stress adds simultaneous extrema, both ±10% capacitance endpoints and 0 or 0.8 V per diode. Removal varies 59.85–77 µH, 0.05–0.25 Ω, 0.45–0.55 µF, 16.56–20.24 µF, 0–198 V bus, 0–59.2 A and ±450 V independently. The longest crossing used 77 µH, 0.05 Ω, 0.50 µF, 20.24 µF, 59.2 A, 450 V and a zero bus. These deliberately independent starting values need not coincide in operation.

[ngspice](bridge.cir) checks six cases at 5 and 10 ns with two lumped switch capacitances. Each adds 1 nF to either 396 pF or 4,144 pF. The energy and time equivalents are distinct sensitivity cases. With an ideal 100:1 CT, R39/C42 and R193 into 10 pF, the latest 43.65 mV crossing in [24 runs](waveforms.tsv) was 97.153 µs. Step change moved it by at most 0.001 µs across cases. Up to 1.19 A remained in the 300–400 µs window. In the synthetic 198 V crest case, energy return raised the bus to 238.28 V. Include that stress in the surge review. There is no nonlinear Qoss, reverse recovery, live rectifier, CT saturation, actual layout, measured gate propagation or moving magnetic load in this model.

A shorted differential bridge can instead circulate stored energy. At 73.15 µH, 0.55 µF, 59.2 A and zero initial capacitor voltage, a linear RLC envelope falls below 2.91 A after 3.80 ms at 0.116 Ω or 8.82 ms at 0.05 Ω. Continued switching can replenish the tank indefinitely. The all-off sweep cannot bound either fault.

### U88 and field monitor

[Delay cases](delay.txt) assume a 3.3 V rail ±5%, 1% R, ±20% effective C, ±5 µA, 0–100 mV high-level loss and an illustrative rising threshold of 45–70% of supply. A 10 kΩ / 33 nF network takes 144.6–518 µs from 0.10 V but only 29.3–346.6 µs from 1.20 V. Actual [Schmitt thresholds](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf), discharge, edge timing and tolerances need characterization. These are sensitivities only.

The [mask test](delay.rs) applies 10 A peak at 60 kHz for 1, 3, 6, 12, 24 or 48 cycles starting 0, 25, 50 or 100 µs after disable. The ideal detector trips at 4.14 A. A 150 µs mask hides 11 of 24 packets. Either 1 or 2 ms hides all 24. Keep U10/U11/U13 fast OCP and U88 unblanked. Before relaxing the nuisance trip, establish a non-retriggerable stop deadline, a separate way to detect renewed drive inside it and a fault-energy budget. Capture DIS-to-gate-off, both CT paths, tank current and bus voltage in a separately approved validation setup. A shorted CT_POST can still hide current.

| [Study substitutions](parts.tsv) | Reason and limit |
| --- | --- |
| R127/R129 to 20 kΩ | Retain 100 kΩ upper arms. Across 21–27 V, ±1% and 0–10 µA loading give 3.277–4.576 V. The /R CTRL recommended ceiling is 5.5 V and absolute maximum 7 V. At 32 V the divider gives 5.423 V worst high. This confers no input overvoltage protection. |
| R185 to 71.5 kΩ ±0.1% | [TL431A](https://www.ti.com/lit/ds/symlink/tl431.pdf) sensitivity uses 2.436–2.554 V, 0–6.5 µA and 10 kΩ ±0.1% below. The static range is 19.819–21.317 V, leaving 1.483 V to 22.8 V. Both 60.4 and 62 kΩ can indicate good below the [LC1D18BL](https://iportal.se.com/Contents/docs/SQD-LC1D18BL_DATA%20SHEET.PDF) 19.2 V operating floor at 60 °C. Dropout is a separate specification. |
| R190/R191 to 0603 | Retain 3.3 kΩ. Nominal dissipation is 0.842 µW per resistor. |

No field hysteresis is fitted. Divider arithmetic excludes cathode voltage, optocoupler gain, aging, chatter and missed dips. Require slow-ramp, short-interruption and stale-command tests before accepting the threshold. Defer a mixed command and status header until receiver defaults, ground domains, unpowered backfeed and independent shutdown are defined. WINDOW, HOLD and FIRE remain undriven.

## Replay

Run from this directory with Bash, KiCad CLI 10.0.4, Rust, ngspice, Python 3, jq, shasum, patch and unzip.

```sh
bash check.sh --archive
# Full rebuild with the original Temper root, ps-integrate history, KiCad Python
# and an offline uv cache containing Atopile 0.2.69 and its dependencies
bash check.sh "$TEMPER_ROOT"
```

Archive mode checks the [zip digest](archive.sha256), 86 manifest entries, U798, source patch, frozen compiler output and fresh KiCad export. It repeats ERC, 40 rejected pin mutations, load, waveform, timing and placement checks. Full mode also extracts the pinned inputs and live board boxes, rebuilds Atopile and verifies the original 69 baseline inputs, RFQ files and interface hashes before and after. Both produced the same results. ERC has **zero errors and 74 warnings** comprising 60 isolated labels, 12 ground warnings and two external footprints. None of these checks authorizes construction or energization.
