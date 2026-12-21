# Bench 1 component limits · U877–U882

**Follow-up** · [U883–U888](../benchparts/README.md) evaluates the 16 V split reservoirs, J1 rotation and sourcing alternatives on the same copper. The original U876 calculations below remain unchanged.

21 December 2026 · **Keep the order on hold.** This pass compares nine part groups (22 references plus both F1 clips) against their data sheets, the actual pad nets and the full assembly package. It covers hardware only. No change to the board, BOM, placement, stencil or supplier files.

| Priority | Result | What would close it |
| --- | --- | --- |
| Before committing to 15–20 A | [J1, F1, L1 and RV1](Inlet.md) · J1's 24 A headline does not establish a 20 A cULus Group B connection. F1 cannot enforce the lower current limits. | Establish the applicable termination rating, actual RMS demand, holder and protection coordination. Resolve the [wire path beside RV1](Entry.svg). No alternate cleared yet. |
| Single fault to resolve | [C126–C129](#c126c129-and-the-split-supplies) · nominal 2.01 V is inside 6.3 V. The resistor model reaches 6.94 V or 8.64 V for an open split regulator with sustained bias. | Demonstrate containment with the actual shutdown behavior and loads, or change the protection or capacitor selection. The calculation below is a sensitivity check. |
| Conditional on waveform and assembly | U36 and D6–D9 have plausible nominal drive. R5 has little thermal allowance in the 28 A, 90 °C example. The M4 geometry matches the drawing. | Verify drive transients, line detection, shunt RMS and pulse stress, paste and joint quality, as-built thickness and insulated lug fit. |

**Prior holds still apply.** The [U876 correction](../benchfull/Electrical.md) already selects MIC5233-5.0YM5-TR for U3, U37, U38 and U39. Keep the old TPS70950 assembly instructions withdrawn. Thermal and circuit validation of U3 remain open. Retain the [bounded J11 CAM alternative](../benchcam/Fabrication.md) and obtain Mean Well's PS2 fifth-feature disposition. Keep all purchases including the sample, uploads, manufacturing and powered operation on hold.

## C126–C129 and the split supplies

[Panasonic 6SVPC220M](https://industrial.panasonic.com/ww/products/pt/OS-CON/models/6SVPC220M) is a polar 220 µF ±20%, 6.3 V polymer capacitor. The 27 mΩ ESR and 2.32 A RMS ripple figures are at 100 kHz, with ripple specified at 105 °C. [C6 land recommendation](https://industrial.panasonic.com/cdbs/www-data/pdf/AAB8000/AAB8000COL10.pdf) gives a 2.1 mm inner gap, 9.1 mm outer span and 1.6 mm width. The board's 3.5 × 1.6 mm pads on 5.6 mm centers match. Confirm the positive land and the manufacturer's polarity mark against the supplier preview. All four retain 0° with NO_EXACT_FOOTPRINT in the [placement audit](../benchfull/assembly/Placement-review.tsv).

| Part | Pin 1 positive via 0.68 Ω | Pin 2 negative | Split regulator | Feed from positive rail |
| --- | --- | --- | --- | --- |
| C126 | R51 to sw_a | n_ha | U18 | R71 from p_ha |
| C127 | R52 to leg_ret | n_ls | U16 | R72 from v15_ls |
| C128 | R55 to sw_b | n_hb | U20 | R74 from p_hb |
| C129 | R56 to leg_ret | n_ls | U16 | R75 from v15_ls |

[TI TLVH431B, pp. 3–6](https://www.ti.com/lit/ds/symlink/tlvh431.pdf) has REF on 1, cathode on 2, anode on 3 in DBZ. The 6.2 kΩ and 10 kΩ feedback resistors set approximately 1.24 × (1 + 6.2 / 10) = **2.0088 V**, ignoring reference current, tolerances and dynamics. The nominal positive gate drives are approximately 14.90 V high side and 14.99 V low side. Verify shunt regulation, startup and shutdown polarity, overshoot and ripple across each capacitor.

The [0.68 Ω ±1% damping resistors](https://www.digikey.com/en/products/detail/yageo/RL1206FR-070R68L/3886046) are rated 0.25 W. At +1% resistance that gives **0.603 A RMS** before thermal derating. Passing 2.32 A RMS through 0.68 Ω would dissipate 3.66 W. Each capacitor branch has its own series resistor. Use the actual branch current spectrum for both parts. No measured ripple is implied here.

### Establish the rail spans from pin connections

- [TI TPS7A4700, pin functions and ANY-OUT programming](https://www.ti.com/lit/ds/symlink/tps7a47.pdf) at U26 has pins 4, 5, 8, 9 and 10 grounded to n_ls and pins 6, 11 and 12 open. The output is 1.4 + 6.4 + 6.4 + 1.6 + 0.8 + 0.4 = **17.0 V** relative to n_ls. The net name v15_ls is misleading here. U37 sees that span. U3 sees approximately 15 V in regulation because its return is ocp_kelvin_p.
- [RECOM R24C2T25/R, pp. 2 and 4](https://recom-power.com/pdf/Econoline/R24C2T25_R.pdf) uses a nominal 2.5 V feedback reference. R92/R93 and R94/R61 set the U41/U42 spans to 2.5 × (1 + 63.4 / 11) = **16.909 V**. These values agree with the [earlier bias budget](../shutdown/README.md). The replay reads both dividers and the U26 straps independently on this revision. Neither value is a worst-case rail limit.

### What if one TLVH431 is open?

Assume the affected regulator is electrically absent, the feedback and monitor dividers remain, and its isolated supply stays at the stated nominal voltage. Model each disabled [UCC21550](https://www.ti.com/lit/ds/symlink/ucc21550.pdf) gate as held directly at its local negative supply. This maximizes the load through each 10 kΩ gate-to-source resistor. Stopping PWM does not by itself discharge a sustained supply.

- One split has three parallel divider strings of 16.20, 14.42 and 17.68 kΩ (feedback, undervoltage and overvoltage). Each leg adds a 4.99 kΩ feed and a 10 kΩ gate return. The low side shares one regulator and one set of dividers across two legs. For n legs, conductances in mS are Gu = n / 4.99 and Gd = 1 / 16.20 + 1 / 14.42 + 1 / 17.68 + n / 10.
- The resistor-only DC equilibrium is Vs × Gu / (Gu + Gd). The unbalanced current at a 6.3 V split is (Vs − 6.3) × Gu − 6.3 × Gd. A positive value would continue charging the capacitors without another sink. DC drop in each 0.68 Ω resistor is zero in the ideal no-leakage model.

| Single open | Legs | Assumed span | Calculated equilibrium | Span at 6.3 V equilibrium | Additional sink needed at 6.3 V |
| --- | ---: | ---: | ---: | ---: | ---: |
| U18 or U20 | 1 | 16.909 V | 6.943 V | 15.342 V | 0.314 mA |
| U16 | 2 | 17.000 V | 8.642 V | 12.393 V | 1.846 mA total |

This is a **fault hypothesis**, separate from the normal DC check. It omits leakage, the faulted part's residual conduction, active loads, rail collapse, tolerances and timing. U3 and the HOT5 loads in particular return through R5's positive Kelvin side and can inject additional current into the low-side split. No credit is taken for unknown leakage as a protective path. Determine the maximum voltage over the full fault and supply-decay interval, including the time after inhibit. Require evidence that each part stays within its voltage and polarity ratings or revise the circuit. No live fault injection is prescribed.

## U36 line detector

[Vishay VOL628A-3X001T, pp. 1–4 and 8](https://www.vishay.com/docs/82401/vol628a.pdf) uses the option 1 LSOP-4 package. Antiparallel LEDs on 1 and 2 see filtered AC through R67–R70, four [16.5 kΩ ±1%, 0.25 W parts](https://www.digikey.com/en/products/detail/yageo/RC1206FR-0716K5L/728572). Pin 3 is the SELV emitter and 4 the collector pulled to 3.3 V by 33 kΩ R125 into U24. The lands are 1.30 × 0.90 mm on 2.54 mm pitch, with 9.50 mm row centers and 8.20 mm inner gap. A device VIORM of 1,050 V peak is conditional on the specified insulation system. Board and system insulation require separate assessment.

- The board's outer span is 10.80 mm. Against the 10.30 ±0.40 mm tip span on p. 8, the centered toe allowance is 0.25 mm nominal and 0.05 mm at maximum span before placement error. Confirm wetting and placement tolerance with the assembler.
- A 132 V RMS sine, all resistors −1% and zero LED drop give a 2.857 mA peak against ±60 mA absolute maximum at 25 °C. At 108 V RMS, +1% and illustrative 1.5 V drop the peak is 2.269 mA. At 132 V the largest individual resistor loss with one high and the others low is 67.33 mW, or 119.30 mW with one resistor shorted. These values exclude surges.
- Bin 3 specifies 100–200% CTR at ±1 mA, VCE 5 V and 25 °C. The 0.4 V maximum saturation point is specified at ±1 mA input and 0.5 mA collector current. R125 takes at most 101 µA at 3.3 V, −1% and zero collector voltage. This supports conduction away from zero. Check both half-cycle edge times, pulse width and noise at minimum supply and temperature extremes. CTR at 1 mA does not determine timing near zero.

## D6–D9 gate discharge

[Nexperia PMEG6030EP,115, pp. 1–2 and 8](https://assets.nexperia.com/documents/data-sheet/PMEG6030EP.pdf) is CFP5/SOD128. Pin 1 (bar, cathode) returns to a driver output through R53/R54/R57/R58 respectively at 1 Ω. Pin 2 is the gate anode on Q2/Q3/Q5/Q6. Each discharge branch parallels R10/R12/R18/R20 at 3.9 Ω. The local 16.91 and 17.00 V drive spans are below 60 V reverse in the nominal model. Check overshoot at the diode pins.

The 3 A average rating uses a 20 kHz, 50% square wave with defined ceramic-board ambient or solder-point conditions (≤50 °C or ≤135 °C respectively). The 50 A, 8.3 ms half-sine is nonrepetitive. Neither qualifies the repeated turn-off pulse. [Infineon IPW65R018CFD7](https://www.infineon.com/assets/row/public/documents/24/49/infineon-ipw65r018cfd7-datasheet-en.pdf) gives typical 234 nC at 0–10 V, 400 V and 58.2 A. At 60 kHz that represents 14.04 mA of average charge transfer per device, plus 0.60 mA for the external 1 nF at 10 V. Actual swing, current sharing, peak, pulse shape and junction temperature (150 °C maximum) remain open.

The 4.4 mm pitch and 1.4 × 2.1 mm lands carry full-size rounded paste apertures, radius 0.25 mm, area 2.886 mm² each. Review solder volume with the assembler against the smaller 1.2 × 1.9 mm paste suggestion in figure 15. This finding is separate from the SOD-123F toe review.

## R5 four-terminal shunt

[Vishay WSK25121L000FEA, pp. 1–3](https://www.vishay.com/docs/30108/wsk2512.pdf) is 1 mΩ ±1%, with ±250 ppm/K in this resistance range. Pad 1 carries leg_ret, 4 carries hv_ret, 2 senses ocp_kelvin_p and 3 senses ocp_kelvin_n. The force pads are 3.30 × 2.03 mm with a 1.66 mm gap (drawing 1.65 mm). The sense pads are **1.40 × 0.76 mm versus 1.70 × 0.76 mm**. Check actual overlay and toe coverage, polarity, joint inspection access and Kelvin error including HOT5 return current. The CPL shows 270° with KELVIN_REVIEW still pending.

The 1 W rating through 70 °C ambient derates linearly to zero at 170 °C. An **assumed** 28 A RMS through R5 yields 0.784 W nominal or 0.79184 W at the high initial tolerance. At 90 °C ambient only 8.16 mW remains before temperature drift or uncertainty. The simple crossover is 90.816 °C. Independently establish shunt RMS, pulse energy and local temperature. The input current and power setting alone do not establish shunt current.

## Eight M4 terminals

[Würth 74650074, pp. 1–4](https://www.we-online.com/components/products/datasheet/74650074.pdf) specifies 50 A maximum at 20 °C subject to the connections and PCB. Each site matches a 5.87 mm square pattern of four Ø3.20 mm lands with Ø1.85 mm holes, a Ø4.30 mm nonplated center and four Ø3.10 mm paste openings. Confirm the 150 µm paste process, through-hole reflow profile, solder fill, 1.60–2.00 mm actual board thickness and 1.2 N·m torque with mechanical support. Exclude wave soldering for these terminals. Obtain an engineering disposition for any thickness outside the manufacturer's range.

[Studs.tsv](Studs.tsv) gives center distances. J7/J8 and J9/J10 are 13 mm apart, J2/J5 are 15 mm and J13/J14 are 14.718 mm apart. J9 and J10 are only 6.5 mm from the edge at their axes. Verify insulated lug barrel sweep, rotation restraint, cable strain relief and spacing to live parts separately. A matching stud footprint cannot qualify the attached conductor or copper.

## Identity and reproduction

| Scope | SHA-256 |
| --- | --- |
| Original native-21 stage15b, 69 pinned inputs | `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94` |
| Separate U858 rectangular Bench 1 PCB | `e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780` |
| [U876 full assembly archive](../benchfull/Temper-Bench1-Full-HOLD.zip) at 8db787392 | `43b005d8da6c20c96c3ad43109ed5ab6a8cbfec8c2cba293f54ac818d5b37676` |

Keep stage15b J4.1 (15 V) disconnected from R8-VIA's logic input. The component conclusions here apply only to the separate U858/U876 combination.

Run in this directory with Rust 2021, Bash, shasum and unzip. The full archive path also uses the [parent replay environment](../benchfull/README.md).

```sh
bash check.sh --tables
bash check.sh --archive
```

Both paths check [input hashes](pinned.sha256), unpack the full archive, compare the assembly tables, join 511 parts with the source manifest and reconcile all 461 SMT references. [audit.rs](audit.rs) checks the selected nets, models, dimensions and saved rotations. [stencil.rs](stencil.rs) matches [56 paste flashes](Apertures.tsv) in the pinned top paste export, including 32 for the studs. The [numerical cases](Stress.tsv), [terminal spacing](Studs.tsv) and [entry diagram](Entry.svg) regenerate byte for byte. Fourteen single edits to real input copies must each fail the relevant check. The archive mode additionally replays U876, checks the separate board hash and verifies the saved native DRC reports. It does not rerun native DRC or the source rebuild.

The data sheet interpretations and STEP orientation were read manually. The executable checks preserve that review against changed inputs. They cannot verify supplier orientation, assembled joints, insulation, thermal margin or behavior on hardware.
