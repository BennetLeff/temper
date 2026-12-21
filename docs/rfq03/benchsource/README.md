# Bench 1 · U71 sourcing and fault review · U889–U894

**21 December 2026 · Keep the complete build on hold.** Retain the [U888 assembly candidate](../benchparts/README.md) unchanged. The automotive U71 is a viable option for engineering review. It requires a different JLC rotation. Omitting U71 can report both a low bus indication and a high diagnostic line on an energized observer supply. Reject that configuration for powered bus characterization.

The results apply to the separate rectangular U858 PCB, SHA-256 `e1096a6371bdfbc2eec64a367dad9796b9e3469f42f9ab0b9ce8e3aa52119780`, with the U888 assembly overlay. The selected stage15b baseline remains `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep stage15b J4.1 disconnected from R8-VIA. All purchases, including a PS2 sample, supplier uploads, assembly, wiring and energization remain on hold.

## U889 · U71 sourcing decision

Five boards need five U71 parts before attrition. TI’s public pages and the [JLC and Mouser snapshots](evidence/Stock.tsv) showed zero available for both codes. Indexed US distributor pages showed the following inbound estimates. The DigiKey pages were one to two months old, and the Mouser pages about two weeks old. **No date represents allocation.** The live DigiKey API was unavailable.

| Orderable TI part | JLC | Earliest indexed DigiKey receipt | Earliest indexed Mouser receipt |
|---|---|---|---|
| [AMC3311DWER](https://www.ti.com/product/AMC3311/part-details/AMC3311DWER) | C22441843 | [22 Mar 2027](https://www.digikey.com/en/products/detail/texas-instruments/AMC3311DWER/22106890) | [4 Feb 2027](https://www.mouser.com/en/ProductDetail/Texas-Instruments/AMC3311DWER?qs=ST9lo4GX8V0j5YSwZype2w%3D%3D) |
| [AMC3311QDWERQ1](https://www.ti.com/product/AMC3311-Q1/part-details/AMC3311QDWERQ1) | C22441844 | [18 Jan 2027](https://www.digikey.com/en/products/detail/texas-instruments/AMC3311QDWERQ1/22106879) | [15 Feb 2027](https://www.mouser.com/en/ProductDetail/Texas-Instruments/AMC3311QDWERQ1?qs=HoCaDK9Nz5fMsJCBiktH8Q%3D%3D) |

At a future release, compare dated, traceable allocations for both exact MPNs. Ask for the net quantity after existing orders, lot traceability, compatible reel or cut-tape format, attrition and arrival at the assembly line. Prefer the existing commercial part if timing is comparable. For an earlier Q1 allocation, review the electrical and isolation evidence, revise the source, BOM and CPL together, and verify the assigned supplier footprint before approving the full build. No supplier may swap parts independently. Keep the [eight exceptions](../benchparts/assembly/Sourcing-8.csv) open. A [Coilcraft CST3015-100ED catalog entry](https://www.coilcraft.com/en-us/products/transformers/power-transformers/current-sensing/cst3015/cst3015-100e/) does not establish deliverable quantity for T1.

## U890 · Same pin functions, different rotation

The [commercial data sheet](https://www.ti.com/lit/ds/symlink/amc3311.pdf) and [Q1 data sheet](https://www.ti.com/lit/gpn/amc3311-q1), pp. 3–9, agree on the DWE-16 pin functions, 3.0–5.5 V supply, −0.1 to 2 V linear input, gain of 1, ±0.2% gain error at 25 °C, active-low open-drain DIAG and −40 to 125 °C ambient range. Pin 4 is NC and may connect to high-side ground as drawn. Both specify 1700 V peak repetitive, 6000 V peak transient and 4250 V RMS one-minute isolation test values. The Rev A certificate fields on p. 7 say pending. Verify current certificates separately if relied on. Automotive qualification alone cannot establish assembly or safety equivalence.

| JLC record | Best top CPL | RMS center error | Worst error if left at 180° |
|---|---:|---:|---:|
| C22441843, TL | 180° | 0.319 mm | 0.319 mm |
| C22441844, BL | **90°** | 0.125 mm | **9.325 mm** |

The 90° result is an **absolute angle for this Q1 record**, equivalent to adding 270° to the 180° KiCad angle. The CPL origin remains (219.500, −168.000) mm. In the board top view with Y down, PCB pin 1 is at (224.375, 172.445) mm. The commercial and Q1 library pin 1 offsets start at (−5.194, −4.445) and (−4.445, +4.750) mm respectively. The [16-pin comparisons](Pins.tsv) use [rounded library centers](evidence/Pads.tsv), explaining the 0.0003 mm difference from U876. [Variants.tsv](Variants.tsv) is a review table only. A supplier preview must confirm package, orientation, lead coverage and joints.

[AMC3330](https://www.ti.com/lit/ds/symlink/amc3330.pdf), pp. 3–4 and 8, is unsuitable. TI actually directs grounding pin 7 INN, so the grounding itself is compatible. The decisive differences are gain 2 and ±1 V input. R159–R162 total 880 kΩ above R163 ∥ R164 at 5 kΩ. A 280 V bus gives 1.582 V nominal, reaching 1.614 V at the illustrated resistor corner. Even at 170 V the nominal 0.960 V approaches 1 V. Doubling the gain would shift the detection threshold.

## U891 · Why leaving U71 off is misleading

The frozen pad map shows no direct path from U71 outputs to the enable logic. U71.10/.11 feed U72 and TP52/TP51. U71.14 has R165 and TP53. U72.1 drives the R184 feedback and R197 to J11.11. This topology creates a false indication if the amplifier is absent.

- Assuming a live 3.3 V observer rail, high impedance at the connector and open U71 pads, R169 pulls U72− toward 3.3 V. Even with U72's output initially high, R167 and R184 hold U72+ to at most 3.3 × 220 / 1220 = 0.595 V in the ideal DC model.
- [TLV3201](https://www.ti.com/lit/ds/symlink/tlv3201.pdf) therefore drives low. The 10 kΩ R197 presents that low at J11.11. R165 pulls TP53 high because U71's diagnostic transistor is missing. Changing the bus no longer changes those indications. The high-voltage divider remains connected.
- U4 is a separate channel. Do not credit a missing observer for [independent verification](../benchproof/sequencer.md), or use a low status bit as proof of discharge. A depopulated board would require its own test scope, stencil, rework and inspection review. No partial job was generated.

## U892 · Thin inventory

- R175/R182/R187 need 15 parts before attrition. Yageo AC2010FK-073K3L C230632 showed 34. [FOJAN FRC2010F3301TS C3000595](https://www.lcsc.com/product-detail/C3000595.html) showed 114,280 at JLC. The listed 2010 package, 3.3 kΩ ±1%, 750 mW and 200 V element limit match this screen. Both records have the same numbered land centers and sizes. Keep the original 0° at each site if approved. Check temperature derating, pulse specifications, qualification and the [field-load assumptions](../benchparts/Engineering.md) before substitution.
- Eleven TI SN74LVC1G17DBVR per board require 55. [TI](https://www.ti.com/product/SN74LVC1G17/part-details/SN74LVC1G17DBVR) and JLC C7836 showed zero. The [LCSC catalog](https://www.lcsc.com/product-detail/C7836.html) confirms identity but yielded no reliable current quantity. Mouser showed 95 on 20 December UTC. C19829662 is TECH PUBLIC despite the same MPN text. Reject it as an exact TI match. TI DBVT and DBVRG4 also showed zero at JLC.

## U893 · U16 open

[See the active-load simulation and limits](Fault.md). The 19 V stress case crosses the capacitor rating after HOT5 indicates undervoltage. This keeps the open-shunt fault unresolved. The upper regulated sensitivity case at 17.425 V stays below 16 V in the same model.

## U894 · R5 and F1

The R5 force and sense ends agree with the intended Kelvin topology. The [Vishay WSK2512 drawing, p. 2](https://www.vishay.com/docs/30108/wsk2512.pdf) specifies dimension e = 1.70 mm and c = 0.76 mm at 1 mΩ. Each sense land on the PCB is 1.40 × 0.76 mm, short by 0.30 mm. The force gap is 1.66 mm versus 1.65 mm. Keep the [Kelvin preview and joint inspection](../benchparts/assembly/Fit.tsv). The JLC sense-number swap alone does not reverse the board nets.

Keep F1 uninstalled. A [KLDR015.TXP time-delay fuse, pp. 3–4](https://www.littelfuse.com/assetdocs/kldr-datasheet?assetguid=8f8c3052-d0e1-411d-9a86-62bff0e1cf9a) is a coordination candidate only. The UL opening table permits up to 60 minutes at 20.25 A and specifies a minimum 12 seconds at 30 A. It cannot enforce the [J1 Group B limit](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-3-2-508-1711725). At illustrative 108 V and PF 0.95, even 1600 W total input demands 15.59 A. Neither a nominal watt setting nor a 15 A fuse establishes safe continuous current. Input RMS and R5 RMS differ. Resolve [protection, inrush, clip qualification and the inlet](../ratings/Inlet.md) independently. The archived 25 A entry is unchanged and carries no approval.

## Verification

Run from this directory. The [input manifest](inputs.sha256) pins the U888 archive and the model and supplier inputs. The tests never modify the upstream packet.

- `bash check.sh --tables` rebuilds [Checks.tsv](Checks.tsv), [Pins.tsv](Pins.tsv) and [Variants.tsv](Variants.tsv) and rejects eleven mutations of working copies. The fault outputs are hash checked in this mode.
- `bash check.sh --spice` also regenerates [Fault.tsv](Fault.tsv) and [Fault.svg](Fault.svg) with ngspice 45.2.
- `bash check.sh --archive` adds the upstream U888 archive replay including the saved KiCad reports. No fresh DRC is claimed.

No Mean Well fifth-feature disposition was available at review. Keep PS2's reserved hole isolated pending confirmation. No supplier instructions have changed.
