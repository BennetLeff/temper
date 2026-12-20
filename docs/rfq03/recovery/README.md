# PS2 placement and signed current · U807–U814

**20 December 2026 · Review only. Keep stage15b and R8-VIA disconnected. Hold powered tests, procurement and fabrication.** J4.1 still supplies 15 V to a position where R8-VIA expects logic. The original quote and hardware are unchanged.

**Reserve space for the larger PS2.** [The layout trial](Temper-PS2-Fit-Study.zip) fits the provisional MPM-30-24 outline on stage15b and preserves both sampled copper paths. This is a 351-part placement study with the original PS1 and **none** of the additional [U806 interlocks](../shutdown/README.md). It does not resolve PS1 altitude suitability, qualify PS2 or establish that the 483-part circuit fits.

**Reject signed current as a sole shutdown test.** A positive shunt signal caught 52 of 54 one-cycle drive faults. Passive recovery also produced positive indications under plausible measurement errors. Keep the existing hardware trips active. Do not add a blanking interval or permit restart from this signal.

## Layout trial

![Changed footprints and nearby fixed components](location.svg)

The [source change](supply.patch) replaces only HotSupply24's MPN and footprint. The source comes from `zapote/power-stage-120v` at `d5b1e9995504f1ee7b6439a57f998d73125b3352`. The four Atopile files match the selected stage15b source. The original board SHA-256 is `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Atopile 0.2.69 reproduces the frozen net section byte for byte. The original project and rule files stay pinned.

The [review footprint](MPM30_ReviewOnly.kicad_mod) uses a 69.5 × 39 × 24 mm body. Compare the [Mean Well specification](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF) with the [bottom view on page 4](https://www.meanwell.co.uk/assets/pdf/MPM-30-spec.pdf#page=4). The front view mirrors the two columns. The supplier library for C5776643 uses a shared PWRM-TH_MPM-30-12 model with five positions. The drawing identifies only four electrical functions. Match by function before comparing numbers.

| Signal | Supplier position | Study pad | Net |
| --- | --- | --- | --- |
| AC/L | 3 | 1 | tco_l via J3.2 |
| AC/N | 1 | 2 | n_filt |
| −V | 5 | 3 | n_ls |
| +V | 4 | 4 | v24_raw |
| Unconfirmed | 2 | unnumbered | no connection assumed for geometry only |

The four lands use 2.2 mm copper and 1.6 mm drills against a nominal 1.04 mm lead. A 2.2 mm unplated reservation 5.5 mm below L carries 3.25 mm zone clearance. **Do not infer that a real lead there is electrically inert.** Verify the fifth position, orientation, pin tolerances, holes and insulation with the manufacturer before freezing the footprint. The [U806 sizing cases](../shutdown/README.md) require the 31.2 W supply to retain 31.3–33.5% of nameplate with the study reserve. Confirm its actual derating at 3,000 m, orientation, local air temperature, heat rise, loading, protection and supply availability.

The [placement and routing changes](trial.tsv) move J7/J8 by (−11, +5.25) mm and J9/J10 by (−8, 0) mm. Each link still spans 13 mm. The two rows are now offset horizontally by 3 mm and separated vertically by 18.25 mm. R22–R25 move down 1.5 mm with their local copper. J3, L1 and C21 stay fixed. No extra space was taken from the SELV extension.

The [nine changed boxes](locations.tsv) clear each other and the fixed footprints. The PS2 review outline has 0.725 mm to the top edge, 0.570 mm to R22, 1.150 mm to J3 and 1.660 mm to J10. These are planar distances. Check the link hardware, installation tools, wire bends, enclosure, vertical envelope, assembly tolerances and cooling separately.

## Copper and verification

- The first refill left J10 and PS2 neutral open. Extending the neutral connection and reshaping HV_RET and N_FILT restored connectivity. TCO_L runs on the front, L_FILT on the back, and the two PS2 outputs on In1.
- An intermediate layout had **zero opens and a short** between L_FILT and J7.1. A first detour gave 2.817 mm. The final [trace-to-pad gap](gaps.tsv) is 3.915 mm against the 3.2 mm screen. The [contour comparison](copper.rs) checks selected nearby pads, tracks and filled zones with 1 µm polygon approximation and 3 µm comparison allowance. It uses 0.2, 3.2, 5 and 8 mm spacing classes. The 194 rows include 16 flagged tank bleed pairs also present in the control. Those remain review items, including the resistor pads themselves. No new flagged pair appeared.
- [Connected path estimates](neck.rs) use a 50 µm grid, square clearance and four-way connectivity through filled zones only. HV_RET runs from the trunk side of J10 to (155, 30) mm on In1. N_FILT runs from (99, 6) to (206, 30) mm on the front. Keeping both link rows aligned narrowed the estimates to 0.9 and 1.0 mm. The [final](neck.txt) and [original](original.txt) both give **4.3 and 2.4 mm**, respectively. [Fixed transects](sections.txt) still see 0.850 and 1.439 mm in partial windows because the continuous paths detour outside those windows. This metric excludes pad entry, current density, temperature and via capacity.
- [Pin checks](verify.rs) match 351 resolved parts, 194 nets and 1,011 terminals to both live KiCad XML and PCB pads. The board has 398 footprints and 1,068 numbered pads, including 37 additional test nodes. KiCad connectivity reports zero opens after refill and reload. All 13 deliberately changed XML pin assignments fail. ERC reports zero errors and 63 warnings, comprising 54 isolated labels and nine ground-pin warnings.
- **Native PCB DRC is unresolved.** KiCad 10.0.4 crashed on both the unchanged control and modified boards before producing a report. The macOS CLI failed in screen handling, including with reduced threads. The separate pcbnew report attempt failed in library parity. The geometric checks do not cover complete DRC, schematic parity, creepage or regulatory compliance. Run [drc.sh](drc.sh) in a working graphical environment and inspect the full JSON and all remaining findings before integration.

## Can current direction separate drive from recovery?

[The experiment](direction.rs) extends the [U806 bridge](../shutdown/bridge.cir) with a [behavioral pickup](direction.cir) across the 1 mΩ R5 path. Positive LEG_RET to HV_RET current suggests bus draw. An isolated pickup could work without CT_MON or HOT5, but it shares R5 and its Kelvin path with protection. No pickup is fitted and no loading of the existing trip circuit is authorized.

The [AMC3302 data sheet](https://www.ti.com/lit/ds/symlink/amc3302.pdf) informs a sensitivity model with gain 41, ±2.49 V clipping, a 549 ns output pole and 10 Ω per input with 1 nF differential capacitance. A 5 ns derivative approximation adds 0, 0.5 or 2 nH effective pickup inductance. A conceptual 1 kΩ/22 kΩ network loads OUTP toward ground and OUTN toward 3.3 V. [1,024 static corners](direction.txt) give 3.080–4.263 A thresholds. Require 100 ns above threshold. Isolation delay, overload recovery, dynamic common mode, comparator implementation, wideband interference and actual coupling remain unmodeled.

| [Transient cases](events.tsv) | Indications | Interpretation |
| --- | ---: | --- |
| All gates off, rested pickup | 0/12 | No false positives in this subset |
| All off, 2.4 V initial output | 12/12 | Prior state alone can trigger |
| Same initial state with 0.5 nH | 12/12 | None remain when scoring from 4 µs |
| Same initial state with 2 nH | 12/12 | 10/12 still trigger from 4 µs at the low threshold |
| One driven cycle, rested ideal pickup | 52/54 | Two misses at both threshold extremes |

Driven cases use 52.788 µH, 1.9835 Ω, 0.50 µF, an isolated 18.4 µF bus, two parasitic capacitances, 33/106/170 V, 0 or ±10 A and 0/10/60 µs delay. Each diagonal conducts for 7.93 µs with 20 ns ramps and 25 mΩ switches. Both misses start at 33 V and −10 A with immediate drive. Positive current peaks near 3.49 A before filtering. Four extra runs compare 5 and 10 ns steps at 106 V, with first high-threshold crossings within 0.008 µs. These 106 ngspice runs cover different faults from U806's 24 sinusoidal packets.

A quiet or negative reading cannot prove extinction. The next circuit comparison needs an independent indication of actual drive, a fault indication for loss of the sensor, and measured pickup behavior. Preserve fast OCP and the unblanked latch while this remains open.

## Replay

Run from this directory. The archive check validates the ZIP and 63-file manifest, reads saved copper, exports fresh XML, runs ERC and repeats the geometry, pin and transient checks. It needs KiCad 10.0.4 with its Python bindings and library tables, Rust, Python 3, jq, ngspice and standard shell tools. Set KICAD_PYTHON and KICAD_CONFIG_HOME for a different installation.

```sh
bash check.sh --archive
bash check.sh /absolute/path/to/original/temper
bash drc.sh /absolute/path/to/new-report-directory
```

The second command also needs the original owner worktree and a populated offline uv cache for Atopile 0.2.69. It rebuilds the study in scratch, refills zones, checks the control paths and verifies original hardware, RFQ and interface inputs before and after. An optional second argument saves the rebuilt files to a new directory. The third command is separate and remains outstanding.
