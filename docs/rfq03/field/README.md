# Field loss, coil release and post-inhibit current · U791–U798

**Keep stage15b and R8-VIA disconnected. Hold powered tests, procurement and manufacturing.** This revision changes a copy of the [U790 circuit](../series/README.md). The [original J4 conflict](../interface/README.md), quoted files and selected board are unchanged. J4.1 in the experiment is advisory. No J11 sequencer drives WINDOW, HOLD or FIRE.

[Study archive](Temper-Field-Study.zip) · [Atopile delta](source.patch) · [Pin schedule](parts.tsv) · [Electrical results](limits.txt) · [Fault results](lockout.txt) · [Replay](#replay)

**Decision for prototype planning.** Keep both LC1D18BL mechanisms and a protected floating 24 V source in an external enclosure. Leave PS2 behind J3's thermal loop and interrupt only BR1. Use the MPM-20 pair as the first layout candidates. Gate the next layout on actual local temperature, input protection, contactor breaking duty and the current detector's stop behavior. There is no approved construction drawing.

## Power and altitude

| Candidate | Published output and altitude | Disposition |
| --- | --- | --- |
| [MPM-20-15 and MPM-20-24](https://www.meanwell.com/Upload/PDF/MPM-20/MPM-20-SPEC.PDF) | 15 V at 1.4 A and 24 V at **0.9 A**, 5,000 m | PS1 and PS2 study values. The 0.85 A in U790 was incorrect. Same nominal pin pattern as the old IRM parts. |
| [MPM-30-24](https://www.meanwell.com/Upload/PDF/MPM-30/MPM-30-SPEC.PDF) | **1.3 A**, 31.2 W. PCB version 5,000 m, screw version 3,000 m | Fallback if PS2 needs headroom. The 69.5 × 39 mm PCB body and 61.5 mm longitudinal pin spacing require new placement and holes. Recheck its own thermal curve. |
| [RAC20-15SK and RAC20-24SK](https://recom-power.com/pdf/Powerline_AC-DC/RAC20-K.pdf) | 1.333 A and 0.830 A. 5,000 m OVC II, OVC III only for /NE/W per p. 5, PD2 | Lower rated outputs. Recheck exact suffix and appliance environment. |
| [RACM30-24SK/277](https://recom-power.com/pdf/Powerline_AC-DC/RACM30-K_277.pdf) | 1.25 A, 5,000 m OVC III | Second fallback. No pin, leakage, thermal or protection approval. |

[Case 219A](https://www.meanwell.com/Upload/PDF/MPM-20/MPM-20-SPEC.PDF#page=4) measures 52.4 × 27.2 × 24 mm. The drawing is a bottom view. With L at the origin, front-side N, −V and +V are at (0, 20.8), (45, 20.8) and (45, 12.8) mm. [The check](limits.rs) reads all four inherited pads. The IRM footprint identifier is intentionally retained for this geometry check only. A 1.04 mm pin in a nominal 1.5 mm hole leaves 0.23 mm radial allowance. The drawing's general ±0.5 mm tolerance, finished holes, lead compliance, housing and model need resolution before a fit claim. PS1.3 is the earthed ELV return, PS2.3 is hot N_LS.

- PS1 feeds F2 and U70. The controller retains separate PS3 through J13. Keep the two identically named 15 V rails apart. Do not join FIELD_RET to either board return. Merging the field and observer supplies would remove bus observation on a field outage and put a nominal 24 V source near C180's 25 V rating. No field supply, connector, branch protection or fuse coordination is fitted here.
- PS2 feeds U26 and U41/U42. The [RECOM CTRL specification](https://recom-power.com/pdf/Econoline/RxxC2Txx.pdf#page=7) lists 0–5.5 V. With 100 kΩ / 27 kΩ ±1%, ±2% PS2 tolerance, an extra full 180 mV ripple allowance each way and 0–10 µA sink as a sensitivity, the screen gives 4.673–5.326 V. The 10 µA data point is at 5 V. The unloaded worst divider at a hypothetical 27 V gives 5.831 V. A 27 V module input rating does not protect CTRL. Check startup, overshoot, faults and ripple on the actual load.
- For horizontal operation at ≥100 VAC, apply note 8 once to the **air at the module**. At 3,000 m read the 12–24 V curve at local air +3.5 °C. The 2024-10-30 MPM-20 sheet used here has SHA-256 `24d3a6bb642d74ea2f652714e239876ac5cc0dbc1ef5c4bf223f8dbe42f2dc12`. Check low line separately. Module altitude ratings do not qualify the appliance.

| Local air at 3,000 m | PS1 curve | PS2 curve | PS2 with 10% reserve |
| --- | ---: | ---: | ---: |
| 61 °C | 12.810 W | 13.176 W | 11.858 W |
| 70 °C | 9.520 W | 9.792 W | 8.813 W |
| 76 °C | 7.840 W | 8.064 W | 7.258 W |
| Above 81.5 °C | Outside chart | Outside chart | No credit |

The 7.08 W at 60 kHz, 9.59 W design allocation, 76 °C local-air scenario and 10% reserve come from the **different** s47 comparison in `abeb3bb49:zapote/power-stage-120v/DECISIONS.md`, S18. At 3,000 m they give local-air ceilings of 76.68 and 67.00 °C respectively with reserve. At 76 °C the smaller load leaves 0.178 W and the larger misses by 2.332 W. Neither load is a measurement of this revision. Obtain the actual stage15b bias losses over frequency, line, loading and airflow before selecting PS2.

**Clearance.** The owner's `d5b1e9995:zapote/power-stage-120v/D5-BASIS.md` sets a provisional 8 mm PCB floor. Preserve it for HOT to controller and HOT to PE. Apply the [3,000 m factor](https://www.ti.com/lit/an/sdaa268/sdaa268.pdf#page=12) once to the applicable base air clearance. The PCB target is the larger of that result and the floor. Evaluate creepage independently. If 5.5 mm governs, 6.27 mm leaves 1.73 mm against [U71's 8 mm package minimum](https://www.ti.com/lit/ds/symlink/amc3311.pdf#page=6). Only an actual 8 mm base air requirement would yield 9.12 mm. Confirm impulse category, working voltage, pollution degree, CTI, frequency above 30 kHz, tolerances and all barriers with the applicable appliance standard. No new copper, clearance DRC or package approval.

## Trip circuit

```mermaid
flowchart TD
    field["FIELD_24"] --> ref["U81 threshold and U82 isolation"]
    ref --> proof["U83 field valid"]
    ct["T1 and R39"] --> monitor["R42 and R47 to J4.14"]
    ct --> pick["R193 and D20/D21"]
    pick --> sense["U85–U87 AC excursion"]
    sense --> trip["U88 trip"]
    dis["Both DIS high"] --> trip
    trip -->|Clear| memory["U89 current latch"]
    por["U57 supply valid"] -->|Rising edge| memory
    proof --> guard["U84 start permission"]
    memory --> guard
    por --> guard
    guard --> arm["U58 arm clear and mask"]
    guard --> a["U73 coil A clear"]
    guard --> b["U74 coil B clear"]
```

**Field loss.** R185/R186 are 75 kΩ and 10 kΩ. [TL431AIDBZR](https://www.ti.com/lit/ds/symlink/tl431.pdf#page=10) sinks current through R187 and [U82](https://www.vishay.com/docs/83430/vo617a.pdf) when healthy. With a dark LED, R188 pulls FIELD_BAD high. U83 is a Schmitt NAND used as an inverter. U84 ANDs that result with POWER_OK and CT_CLEAN. U58, U73 and U74 retain their original local vetoes and command inputs.

- Vref × (1 + R185/R186) + Iref × R185 gives 21.357 V nominal. Sixteen sensitivity points use 2.470–2.520 V enlarged by ±34 mV, 0–6.5 µA, 1% and 0.1% resistors. The 20.505–22.412 V range describes only the divider. It excludes cathode-voltage dependence, comparator operation, optical gain, aging, tolerance drift and transient delay. The 4.89 mA weak LED case assumes 2.6 V cathode and 1.6 V LED. Verify saturation and release. U83 does not define field-side hysteresis.
- A detected dropout clears all three requests. Across 32,768 [ideal cases](lockout.rs), returning with held clocks never reset a latch high. The [flip-flops](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) still accept a spurious new edge. A shorted U82 collector or missed interruption can preserve stale requests. The 13 misses in 32 delay examples are consequences of assumed 1–1,000 µs rejection windows, not optical response measurements. Measure the minimum captured dip, brownout, slow ramps, clear pulse widths and recovery relative to the earliest contact dropout. Require independent restart authorization and retained fault handling.

**Coil release.** [LC1D18BL](https://iportal.se.com/Contents/docs/SQD-LC1D18BL_DATA%20SHEET.PDF) has an internal bidirectional limiter. Replace only D18/D19 with bidirectional [SMBJ36CA](https://www.littelfuse.com/assetdocs/tvs-diode-catalog?assetguid=5e26c1d4-63ea-4a4a-b528-cff4330cd7ff#page=45) across each coil and Q10/Q11 with 100 V [DMN10H220LQ-7](https://www.diodes.com/datasheet/download/DMN10H220LQ.pdf). R174/R181 become 4.99 kΩ. The prior divider gave only 4.33 V ideally at 24 V. With optos saturated, 0–0.4 V VCE and 1% resistors, the screen gives 6.60–8.50 V. Check available gate current, opto dark leakage and dV/dt. A conservative simultaneous resistive allocation at 25.2 V gives 238.5 mA before cold pickup and faults.

The [RL comparison](coil.cir) uses 240 Ω from 24 V and 2.4 W at 20 °C. A 40 ms catalog time constant suggests a 9.6 H equivalent for sensitivity only. At 25.2 V the 0.4 V model needs 86.82 ms to 10% current, versus 17.09 and 12.70 ms with forced 40 and 58.1 V limits. Those are electrical decays. The 58.1 V pulse rating is not the actual low-current clamp. Peak drain in this model is 83.31 V. Lead inductance, suppression sharing, repetitive pulse energy, temperature, shorted TVS, drain overshoot, plunger travel and arc extinction are unresolved. No multiplier or 20–30 ms contact release guarantee transfers to this assembly.

**Post-inhibit detection.** R193 and D20/D21 take a separate protected branch at CT_S1. U85/U86 compare CT_POST to ±52.7 mV around CT_S2. U87 ORs excursions. With both driver DIS pins high, U88 clears U89 asynchronously, withdrawing arm and both coil requests. U89 can set only on a rising POWER_OK with trip inactive. A brownout can erase fault memory. This path bypasses firmware and HOT5 but shares T1, the burden, CT_S2, DIS, controller 3.3 V and logic. A DIS line stuck low can mask it.

- The 1,024 static cases assume ±5% supply, 1% threshold and burden resistors, 0.1% midpoint resistors, ±5 mV comparator allowance and ideal 1:100 CT. The resulting 2.91–4.14 A peak band excludes sensor error, frequency response, EMI and clamp behavior. [TLV3201 data](https://www.ti.com/lit/ds/symlink/tlv3201.pdf#page=5) and the [original controller endpoint](../interface/endpoints.tsv) inform this screen.
- The [60 transient cases](current.cir) use 20/60/80 kHz, four phases, C42/C43, 10 pF assumed branch input and ideal comparison. The J4.14 fault is an imposed 1 Ω to CT_S2. It hides 5 A peak at the shared pickup in 12/12 cases. R193 preserves detection in 12/12. Short CT_POST itself and all 12 miss. Steady 2 A also escapes. A CT cannot establish DC extinction, an intact sensor or an open mains path.
- All 12 imposed 20 A peak, 40 µs time-constant decays cross a threshold in the first cycle and are quiet after 150 µs. **A benign-looking decay can therefore cause lockout.** There is no blanking. Do not choose a delay from these examples. Establish the normal decay envelope and maximum tolerable late-fault energy independently, including short pulses, saturation, missing bias, stuck DIS and total power loss. Keep the fast U13 and U22/U23 vetoes.

## Mirror feedback and release

The [history check](lockout.rs) is an offline requirement. With field, observer and receiver valid, require both NC returns low, then A high alone, then both high at closure and through run, then both low after commanded opening. Only one of 1,024 sampled histories matches. Reject invalid or expired observations. Never wait for proof before initiating a trip. Opening an NC does not prove a power pole closed. Fresh live U4/U71 agreement, downstream current sensing and separate upstream feed evidence remain necessary.

A single weld with honest mirror feedback should block restart. A K2 weld plus a stuck-low U80 can connect BR1 at the first K1 closure **before** K2's missing edge becomes observable. Replayed good observations can pass. Field loss is common to both mirror LEDs. No independent sequencer, qualified deadlines or persistent failed-stop reset has been built.

[Stock observations](availability.tsv) record provider timestamps. JLC had zero PS1, DigiKey showed 11. JLC's PS2 record lacked package confirmation. Neither controller U21 code was stocked at JLC. The older Mouser G4 result remains a [distinct order code](../u21lot/README.md). Three base parts are still missing before loading losses. No stock reservation, alternate approval or RFQ change.

## Replay

Run from this directory using Bash, Rust, jq, Python 3, ngspice, shasum, unzip, patch and KiCad CLI 10.0.4.

```bash
bash check.sh --archive
```

This verifies both archives, reapplies the source patch and checks the frozen compiler export against the schedule and live KiCad XML. The compiler calls the two DIS nets a and b. The [verifier](verify.rs) accepts the one-to-one mapping only with all five specific endpoints on each. It compares 483 parts, 277 nets and 1,426 pins and rejects 135 pin changes. ERC has zero errors and 74 warnings, comprising 60 isolated labels including unused U89.3, 12 ground-name warnings and two external contactor footprints. [Inherited exclusions](../pivot/README.md#reproduce) still apply.

For a fresh compile from the pinned source, use a populated offline Atopile 0.2.69 Python 3.12 cache, the original workspace with ps-integrate and matching KiCad footprint libraries. The optional output directory must be new.

```bash
bash check.sh /Users/bennet/Desktop/temper "$(mktemp -d)/study"
```
