# Two series breaks on BR1 · U782–U790

**19 December 2026 · Schematic experiment. Keep stage15b and R8-VIA disconnected. Hold powered testing and manufacturing.** The [original J4 incompatibility](../interface/README.md) remains. No production board, release package or firmware changed.

Use **two external LC1D18BL contactors** as the comparison baseline. Each gives one normally open power contact and its own normally closed mirror. Separate mechanisms matter when a power contact welds. The compact PCB option remains a packaging experiment. **Both installed IRM-20 supplies have a published 2,000 m limit.** Resolve the supply and insulation basis before treating any option as a 3,000 m design.

[Open the KiCad and Atopile archive](Temper-Series-Study.zip) · [Pin schedule](parts.tsv) · [Calculations and negative controls](trials.txt) · [Replay](#replay)

![Functional sketch of the series breaks, trip and feedback paths](sketch.svg)

## Interrupter comparison

Each row assumes two independent devices. A single three-pole contactor still has one mechanism. Published load categories do not establish inrush, interruption, short-circuit coordination or life with this rectifier. The ideal 1,800 W / 120 V quotient is 15 A. Actual RMS current depends on efficiency and power factor.

| Pair | Coil power and feedback | Mechanical and timing evidence | Decision |
| --- | --- | --- | --- |
| TE [T9GV1L14-15](https://www.te.com/en/product-1558661-4.html), 1558661-4 | Direct 15 V candidate on a separate protected PS1 branch. Two 249 Ω coils take 120.5 mA nominal and 137.2 mA at 15.375 V and −10% resistance. No mirror. | 29 × 21.5 × 15.7 mm each. [Family data](https://www.mouser.com/datasheet/2/418/10/ENG_DS_T9G_A-3600010.pdf) give over 6.4 mm contact-to-coil clearance and over 8 mm creepage. No verified 3,000 m rating. | Screen only. The 30 A label alone cannot qualify it. Independent per-contact evidence remains missing. |
| Schneider [LC1D18BL](https://iportal.se.com/Contents/docs/SQD-LC1D18BL_DATA%20SHEET.PDF) | 24 V DC, 2 × 2.4 W at 20 °C. Each NC mirror needs at least 17 V and 5 mA switching service. | 45 × 77 × 95 mm each. 3,000 m. Closing 65.45–88.55 ms, opening 20–30 ms. | Drawn off board. Lower coil burden than BD. The added clamps mean release must be measured again. |
| Schneider [LC1D18BD](https://download.se.com/files?p_Doc_Ref=LC1D18BD_DATASHEET_WW_en-WW&p_File_Name=LC1D18BD_DATASHEET_WW_en-WW.pdf&p_enDocType=Product+Data+Sheet) | 24 V DC, 2 × 5.4 W at 20 °C. Two mirrors. | Same nominal body envelope. 0–3,000 m. Closing 63 ms ±15%, opening 20 ms ±20%. | Faster catalog motion and 6 W more nominal coil heat. Requires a new driver and thermal check. |

The [IRM-20 sheet](https://www.meanwell.com/Upload/PDF/IRM-20/IRM-20-SPEC.PDF), page 2, gives PS1 **15 V, 1.4 A**, PS2 **24 V, 0.9 A**, and an operating altitude of 2,000 m. Its generic temperature note does not extend that rating. PS2 is in the hot domain. Neither source feeds the BL pair. Keep F2 unchanged pending actual PS1 current-limit, capacitor surge and fuse clearing data.

FIELD_24 and FIELD_RET are an **unfitted floating input**. The BL pair draws 200 mA nominal. Even counting both mirrors at 7.71 mA and both optical drive branches at 2.1 mA, the illustrative allocation is under 220 mA at nominal coil draw. This excludes cold pickup, tolerances, protection and other loads. The [MPM-20-24](https://www.meanwell.com/Upload/PDF/MPM-20/MPM-20-SPEC.PDF) is a supply candidate at 24 V, 0.85 A and 5,000 m listed operating altitude. Confirm derating, enclosure, mains protection, brownout and appliance insulation. Its 0.85 A rating does not automatically replace PS2's 0.9 A.

## Circuit and shutdown

- The [Atopile delta](source.patch) restores J3.1 to L_FILT upstream of the thermal cutoff. BR1.2 takes power through K1 and K2 in series. N_FILT remains on BR1.3. This interrupts replenishment. It does not provide service isolation, discharge the bus or prevent a second weld. K1 and K2 model six [used terminals](https://www.se.com/us/en/faqs/FA110040/) each. Unused poles, connections to the enclosure and harness insulation need separate review.
- U6 shunt protection, U7 overvoltage and HOT5 status combine through U8 and U9. U10 and U11 supply the two CT overcurrent trips. U13 combines those with the isolated trip. A high BUS_FAULT takes U51 LOCAL_OK low, withdrawing the existing Channel A authorization and asynchronously clearing both coil latches through U73/U74. U22/U23 remain the final DIS logic. The circuit does not poll firmware or J4.1.
- Each [three-input AND](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) requires LOCAL_OK, POWER_OK and its own HOLD. Each [D flip-flop](https://www.ti.com/lit/ds/symlink/sn74lvc1g74.pdf) needs a new FIRE edge after clear. U77/U78 [VO617A-3](https://www.vishay.com/docs/83430/vo617a.pdf) drive Q10/Q11 [DMN62D2UT-7](https://www.diodes.com/datasheet/download/DMN62D2UT.pdf) on the field side. D18/D19 [PMEG6030EP](https://assets.nexperia.com/documents/data-sheet/PMEG6030EP.pdf) are study clamps. Verify optocoupler transfer, release tails, gate stress, coil flyback, driver heating, power sequencing, and clear pulse and recovery timing.
- Each NC return drives its own U79/U80 through 3.3 kΩ. With 24 V ±5%, 1% resistors and a 0–1.6 V assumed LED drop, each branch spans 6.36–7.71 mA and the resistor reaches 0.194 W. OPEN_A_N and OPEN_B_N are low with loop current. Loss of either supply, a shorted receiver or crossed wiring can invalidate that interpretation.
- **Unresolved common failures.** U13, U51, U57 and controller 3.3 V remain shared. FIELD_24 can disappear without clearing either stored request. Restoration could reclose the pair. Require independent field undervoltage and power-return lockout hardwired into both HOLD paths, with a new request after verified release. No such circuit, sequencer, or receiver exists here. The four command pins and WINDOW have only pull-downs and inputs.
- CT_MON comes through R47. CT_ZC comes from U12. Overcurrent and zero crossings alone cannot prove current extinction or detect every late PWM fault. A separate post-inhibit current detector and loss-of-signal response must withdraw HOLD independently and latch a failed stop. No timing credit is assigned to an open command or retained PS2 input. Test thermal trips and total power loss separately.

## Startup plausibility and weld checks

The [trial logic](trials.rs) is a requirements screen. It does not drive the schematic. The earlier [stop model](../channelb/policy/README.md) still assumes switchable PS2. Its released predicate cannot be reused unchanged with live bias.

1. Require valid sensors, line and field supply, no previous retained fault, DIS high, no current, both mirrors indicating open power poles, and both voltage readings low. External-feed absence, tank state, driver bias and current proof are separate obligations. The [bring-up links](../pivot/README.md) J7–J8 and J9–J10 mean low downstream voltage cannot establish contact position.
2. A 50 ms timer expires before either Schneider closing range begins. Model the intermediate state with K1's mirror released, K2 still indicating open and no unexpected voltage. A hidden K2 weld can energize the bridge on the first closure. The post-close check is already too late to prevent it. A mirror opening alone cannot prove closure. Require independent deadlines and a retained failed-stop state.
3. With both mirrors released, compare fresh, simultaneous differential readings at two consecutive independently identified crests. Scale [U4](https://www.ti.com/lit/ds/symlink/amc1311.pdf) by 1 + 1,880 / 15.8 and [U71](https://www.ti.com/lit/ds/symlink/amc3311.pdf) by 177. Their references differ across the shunt. At 170 V the nominal outputs are 1.4168 and 0.9605 V. Require U71 health, valid power, positive U72 and an independent line reference. The 5 V dark, 120–200 V crest and 10 V disagreement thresholds are illustrative test stimuli. They need error, phase, loading, temperature and transient budgets. Both analog receivers remain absent.
4. All 24 challenges for the six pre-existing divider faults blocked eligibility. Late failures, simultaneous false observations or a stale receiver can evade startup checks. Do not infer that the bridge is off when the comparator reads low. Retain independent fault reset. Normal pan recovery with a charged bus remains unapproved.

R184 adds 1 MΩ positive feedback. The [forced-output ngspice check](threshold.cir) gives ideal 29.10 V rising and 23.29 V falling. A forced 170 V peak rectified sine still crosses both for a low interval of about 0.821 ms. The trial uses matched crests instead of stretching this bit into off-state evidence. No analog hold circuit was added. Recheck chatter and the revised thresholds over corners. The old U781 sweep describes the old circuit.

The [contact-sensing counterexample](leakage.cir) places a hypothetical 1 MΩ path across each contact and models an unloaded rectifier at 60 Hz with the 18.4 µF bank and three bleed paths. The last 100 ms of a 40 s run peak at 12.17 V with both contacts open or 22.01 V with one weld. Both fall below the nominal falling threshold. No such bypass is fitted. Mirrored contacts avoid that intentional leakage.

## Mechanical and insulation screen

![Space-only trial against stage15b](fit.svg)

The [geometry check](fit.txt) uses 398 non-text footprint boxes and six outline segments from the original stage15b board. Two T9G body envelopes and one U71 courtyard fit simultaneously with 1 mm of arbitrary space on each side. The search excludes copper, keepouts, new support parts, actuator terminals, current loops, isolation corridors and height. There is no routed board or new DRC result.

The inherited provisional HOT–SELV rule uses 8 mm clearance and creepage. Establish whether altitude was already included. The [IEC 60664-1 example in TI's guide](https://www.ti.com/lit/an/sdaa268/sdaa268.pdf#page=12) uses 1.14 for clearance at 3,000 m. Apply it once to the applicable base clearance. Creepage needs a separate material, pollution and working-voltage assessment. If the base air gap is 8 mm, the screen becomes 9.12 mm. [U71's package](https://www.ti.com/lit/ds/symlink/amc3311.pdf#page=6) guarantees 8 mm, and its alternate lands give nominal 8.10 mm. Neither establishes 9.12 mm. Moving board copper cannot enlarge the certified package gap. Review the optos, contactor terminals and both sides of each insulation boundary too.

The [live JLC check](u21.tsv) still showed zero for both controller U21 codes. The three-controller shortfall remains before assembly losses. No substitution or order.

## Replay

Run in this directory with KiCad CLI 10.0.4, Rust, Bash, jq, Python 3, ngspice, shasum and unzip.

```bash
bash check.sh --archive
```

The archive route uses frozen Atopile output and stage15b geometry. It runs live KiCad ERC and XML export, compares 456 parts, 262 nets and 1,343 pins, rejects 116 changed pins and repeats the geometry and electrical screens. ERC gave zero errors and 73 warnings, comprising 59 isolated labels, 12 ground-name warnings and two deliberately unfitted Harness footprint links for the external contactors. The inherited [ERC exclusions](../pivot/README.md#reproduce) remain. Treat this as an electrical drawing only.

For a clean Atopile 0.2.69 build set UV_CACHE_DIR to a populated offline Python 3.12 cache. Supply the original root, ps-integrate checkout and matching KiCad libraries. Override KICAD_PYTHON and KICAD10_FOOTPRINT_DIR if needed. The optional output folder must be new.

```bash
bash check.sh /Users/bennet/Desktop/temper "$(mktemp -d)/study"
```
