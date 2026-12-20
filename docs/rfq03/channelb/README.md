# Channel B · independent bus observation

**19 December 2026 · Hold manufacturing and powered tests. Keep stage15b and R8-VIA disconnected.** The [original interface](../interface/README.md) still presents 15 V to a logic input. This [KiCad and Atopile study](Temper-Observer-Study.zip) has no matching PCB. Both feed ends remain open. No independent interrupter, coil drive or J11 sequencer is installed.

The [patch](source.patch) adds a locally powered bus observer to the [397-part experiment](../pivot/README.md). Its two outputs have no consumers. Loss of PS2 or HOT5 need no longer blind *both* voltage signals if PS1 and its local rail remain healthy. Shared mains, grounds, surge exposure, power failure and layout remain common causes. Neither observer can establish that the contacts opened or that the tank stopped conducting.

## What the readings mean

| Observation | Interpretation |
| --- | --- |
| OBS_BUS_PRESENT high | Treat the bus as energized. A false high may block use. |
| OBS_BUS_PRESENT low | Unknown. A live valley, loss of supply, damaged divider or failed amplifier can give the same result as a low bus. |
| OBS_DIAG_N low or local power invalid | Reject the observation. An external receiver would have to detect loss of observer power independently. A high DIAG level cannot test the divider. |
| J4.1 high | Advisory only. A controller may veto operation on a mismatch. It cannot grant operation from this line. |

The [ngspice and Rust checks](sense/README.md) show six single divider faults that hide 170 V. A healthy detector also goes low for 0.832 ms around a zero crossing when the input is forced to follow an ideal full-wave sinusoid. A delay cannot address a broken divider. Never translate this bit directly into the interlock's Safe state.

## Power and signal path

| Function | Study choice | Evidence still needed |
| --- | --- | --- |
| Controller | Retain the external PS3 feed through J13.1, D9 and the controller buck. The [controller export](../interface/controller.txt) calls its local 15 V node v15_selv. Keep it separate from the identically named PS1 net. | C51 at owner revision f02a4fb52, zapote/controller/DECISIONS.md, selects MPM-90-15ST. Its historical 61 °C, 3,000 m allocation left about 0.8 W. Recheck the actual harness and load. |
| Local supply | [PS1](https://www.meanwell.com/Upload/PDF/IRM-20/IRM-20-SPEC.PDF) pin 4 feeds F2 [0451001.MRL](https://www.littelfuse.com/~/media/electronics/datasheets/fuses/littelfuse_fuse_451_453_datasheet.pdf.pdf) and U70 [OKI-78SR-3.3/1.5-W36-C](https://www.murata.com/-/media/webrenewal/products/power/datasheet/oki-78sr.ashx?cvid=20200224052008000000&la=en-us). Only the observer uses OBS_3V3. Channel A stays on J4.3. | The 1 A fast fuse is provisional. Verify clearing with a current-limited PS1, startup surge, brownout, regulator fail-high, ripple, backfeed, effective capacitance, thermal limits and vertical clearance. No coil load allocated. |
| Isolation | U71 [AMC3311DWER](https://www.ti.com/lit/ds/symlink/amc3311.pdf) powers its high side through its own converter. Pins 1 and 3 share OBS_HVIN. Pins 2, 4, 7 and 8 return to HV_RET. Pin 4 is internally unconnected. Pins 13 and 16 share OBS_LDO. R165 pulls up pin 14. C182–C188 follow TI §8.4. | Verify input protection, common-mode transients, bypass loop placement, TI's ferrite guidance, supply sequencing, isolation and EMC. Separate PS1 does not guarantee observer survival on line loss. |
| Presence threshold | R159–R162 and R163 in parallel with R164 give a 177:1 division. C190 filters the tap. U72 [TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) compares the differential outputs through R166–R169. | The nominal 26.55 V crossing is an engineering probe point. Establish validity, hysteresis, chatter, leakage, startup, comparator loading and fault coverage before using any signal. |

A simple linear regulator dropping 15 V to 3.3 V would dissipate about 0.48 W at U71's 41 mA maximum supply current alone under the datasheet's unloaded HLDO condition. That motivated the switching candidate. The [endpoint table](parts.tsv) specifies every study part and pin. No procurement approval follows from inclusion.

## Shutdown decision

The [policy replay](policy/README.md) encodes the draft distinctions between normal stop, pan loss, protective trip and failed shutdown. Keep the full off-state checks even on normal restart until charged standby has independent evidence. A reset can acknowledge a protective trip only after valid observations. A failed stop requires retained service lockout. A hidden weld that reports open still defeats the model if all other observations also appear safe.

The old two-feed contract requests both contacts open on stop. **Do not implement its simultaneous commands as a physical timing guarantee.** The [phase sweep](timing/README.md) gives a counterexample. With 10 ms of assumed bias hold after PS2 input loss, bias could disappear before or at the last possible line crest in 6,554 of 36,000 timing combinations. The [IRM-20 data](https://www.meanwell.com/Upload/PDF/IRM-20/IRM-20-SPEC.PDF) do not guarantee light-load hold or the release times of all three bias rails.

Prioritize hardwired electronic inhibit and independent BR1 interruption on a fault. Evaluate retaining bias through interruption where available. Preserve the thermal chain and cover its independent operation, total power loss and a welded contact. Whether PS2 needs a separate switch remains open. Measure fault-to-DIS, fault-to-current-extinction and independent off-state proof separately. No measurements or safe deadlines exist here. No additional Channel A gates were added. Late PWM, J4.9 glitches, J4.1 loading and a stuck WINDOW remain unresolved.

### Interrupter screening

| Candidate | What the manufacturer specifies | Disposition |
| --- | --- | --- |
| [Panasonic AHES4291](https://industry.panasonic.com/global/en/products/control/relay/power/number/ahes4291) | Two NO poles, one NC mirror, 40 A at 277 VAC resistive. 12 V coil, 1.88 W pickup. Initial release up to 10 ms at 20 °C without a diode, excluding bounce. | Exclude from the 3,000 m design pending manufacturer qualification. The [HE-S catalogue](https://industry.panasonic.com/ac/cdn/e/control/relay/power/catalog/mech_eng_hes.pdf) specifies 86–106 kPa. [TI's altitude reference](https://www.ti.com/lit/an/sdaa268/sdaa268.pdf) gives 70 kPa at 3,000 m. Two poles share a mechanism. |
| [Schneider LC1D18BD](https://download.se.com/files?p_Doc_Ref=LC1D18BD_DATASHEET_WW_en-WW&p_File_Name=LC1D18BD_DATASHEET_WW_en-WW.pdf&p_enDocType=Product+Data+Sheet) | 0–3,000 m, 32 A AC-1, 18 A AC-3, NC mirror, 24 V DC coil drawing 5.4 W at 20 °C. Opening 20 ms ±20%. 45 × 77 × 95 mm. | External comparison candidate only. Its coil needs a suitable independent rail. Its auxiliary contacts require a rated interface. Keep PS2's hot bias supply out of this circuit. |

Neither rating establishes make and break performance on this filtered bridge. An open mirror does not prove the NO contact closed. Determine actual inrush, interruption energy, ambient and altitude, contact life, weld tolerance, independent loss-of-feed sensing and packaging before committing to an actuator. An opening-time specification cannot bound current extinction in the appliance.

## Verification and layout boundary

Two clean builds produced the same logs and the same schematic, netlist and pin map. The [comparison](results.txt) checks 423 parts, 236 nets and 1,239 pins. It rejects 32 changed KiCad pins. Atopile 0.2.69 aliases MPNs by package in the netlist. The checker verifies the original 351 attribute sets and uses resolved attributes for part identities. The prior 397-part replay also passed.

KiCad 10.0.4 returned zero ERC errors and 72 warnings. Among 60 isolated labels, OBS_BUS_PRESENT replaces the formerly isolated PS1 output. The 12 ground-name warnings include U71 pins 2, 7 and 8 on HV_RET. The symbol represents the isolated DC/DC secondary and return as power outputs, like PS1. F2 represents intact power transfer. The inherited ERC exclusions remain visible in erc.json. No ERC rule proves isolation or fault detection.

KiCad rendered all 16 pads of the [DWE0016A study footprint](DWE0016A_Isolation_ReviewOnly.kicad_mod). The [geometry check](pads.rs) verified TI drawing 4223098/A's alternate 1.65 × 0.60 mm lands, 1.27 mm pitch and nominal 8.10 mm copper gap. No board fit, routed clearance, creepage, altitude correction, solder process or DRC is established. Before layout classify OBS_DIV_A/B/C, OBS_IN, OBS_HVIN and OBS_HLDO as hot, the remaining OBS nets as low voltage, and both open AC feeds as mains. Check the entire isolation boundary, including connector and copper paths.

## Reproduce

Run in this directory with Bash, Rust, Python 3, jq, ngspice, unzip, shasum and KiCad CLI 10.0.4. The first command verifies both pinned archives and 75 observer manifest entries, applies the source delta, re-exports the archived schematic and repeats the endpoint, footprint, ERC, mutation, policy, timing and analog checks. It uses frozen compiler output and requires no owner checkout or uv cache.

```bash
bash check.sh --archive
```

For a clean recompile, point UV_CACHE_DIR at a populated offline cache for Atopile 0.2.69 and Python 3.12. Supply the original Temper root with ps-integrate, RFQ inputs and stage15b. Set KICAD10_FOOTPRINT_DIR if the matching KiCad footprint library is outside the default Mac installation. The optional second argument retains the study in a new directory.

```bash
bash check.sh /Users/bennet/Desktop/temper "$(mktemp -d)/study"
```
