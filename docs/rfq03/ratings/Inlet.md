# Bench 1 inlet review · U877–U879

21 December 2026 · [U858 board and U876 assembly identities, scope and replay](README.md)

**Hold the 15–20 A build.** Resolve J1's end-use rating and F1's protection of the actual circuit before freezing a purchase list. Neither the fuse rating nor a clean layout check establishes an allowed operating current. There is no approved substitution here.

## J1 carries the whole input

J1.1 feeds F1 on `ac_l_in`. F1's `l_f` feeds RV1.1 and L1.1. J1.2 reaches RV1.2 and L1.2 on `ac_n_in` without passing through F1. L1.4 and L1.3 supply `l_filt` and `n_filt`. Include auxiliary loads in line current.

[Phoenix Contact 1711725, Technical data and Approvals](https://www.phoenixcontact.com/en-us/products/printed-circuit-board-terminal-mkds-3-2-508-1711725) lists multiple ratings for MKDS 3/ 2-5,08. The nominal 24 A entry uses a nominal 2.5 mm² cross section. The cULus recognition E60425-19770427 gives the 300 V screw connection **15 A in Group B and 10 A in Group D** (AWG 30–12). The separate CSA B and D entries are 10 A. The component approvals have different conditions. The applicable end-use category, conductor, termination and equipment evaluation still need to be established. The table alone neither prohibits a particular laboratory evaluation nor supports a 20 A North American Group B claim.

For **1,800 W real input** the required RMS current is P / (Vrms × true PF), with distortion included in PF. If 1,800 W means delivered heat, conversion losses and auxiliaries increase the input requirement. These are sensitivity cases, not measured PF or a guaranteed mains range.

| Line RMS | PF 1.00 | PF 0.95 | PF 0.90 |
| --- | ---: | ---: | ---: |
| 108 V | 16.67 A | 17.54 A | 18.52 A |
| 120 V | 15.00 A | 15.79 A | 16.67 A |
| 132 V | 13.64 A | 14.35 A | 15.15 A |

At 120 V and PF 0.95 a 15 A ceiling corresponds to 1,710 W **before** any margin. Establish the minimum line voltage, true PF, maximum sustained RMS current and terminal temperature for the intended wiring. If that duty exceeds the applicable rating, change the inlet or restrict the duty with verifiable protection. No particular current limit is authorized by this screen.

## Entry and fit

![J1 entry and possible RV1 interference in plan view](Entry.svg)

- The [Phoenix dimensional drawing](https://www.phoenixcontact.com/en-gb/products/printed-circuit-board-terminal-mkds-3-2-508-1711725?type=pdf) shows an 11.2 mm deep body. The board has 5.08 mm pitch and Ø1.30 mm holes, matching the adjacent pitch and nominal hole callout. The web table also shows a conflicting 15.24 mm pin spacing. Confirm the exact two-position drawing. A sharp 0.90 mm square has a 1.273 mm diagonal, leaving only 0.027 mm diametral reserve. A hypothetical 1.22 mm finished hole loses 0.053 mm against that diagonal. Actual pin corners and hole tolerances decide fit. Check with finished holes and production pins. Support the body for the specified 0.5–0.6 N·m tightening torque.
- Pad 1 is at (280.955, 7.500) mm and pad 2 at (286.035, 7.500). The KiCad 10 model opens toward increasing board Y. The model's local mouth at Y −5.283 mm (STEP points 252, 254, 259 and 264) and the manufacturer's 5.3 mm offset put the entry at Y ≈12.8. This direction was read manually from the zero-offset model `TerminalBlock_Phoenix_MKDS-3-2-5.08_1x02_P5.08mm_Horizontal.step`, SHA-256 `3a0d37570e8effa4c30a293b3b5430e75bd56ddc43e5a8aae899662b215df377`.
- RV1's holes lie on X 276.500 at Y 24.251 and 31.751. A centered upright 9 × 23 mm maximum body envelope begins at Y 16.501 and reaches X 281.000. That leaves 3.701 mm from the entry and projects 0.045 mm across the line axis. A straight Ø3 mm example wire overlaps the projection by 1.545 mm. Lead forming, height and wire routing can change this result. Verify insertion, insulation, bend radius, tool access and strain relief using the actual parts. A collision is **unproven**.

### Prospective replacements

| Candidate | Evidence | Decision |
| --- | --- | --- |
| [Wieland 8285/2 TOP V, 25.751.0253.0, catalog p. 19](https://www.farnell.com/datasheets/1792470.pdf) | 5.08 mm, Ø1.3 mm drill, 0.8 × 1 mm pin. Legacy table gives UL 20 A field and 25 A factory wiring, IEC category III 16 A. | Fit study only. An 18.5 mm deep body about 9.2/9.3 mm either side of the pin row would overhang Y = 0 by 1.7–1.8 mm and reach Y = 16.7–16.8 beside RV1. Verify current approvals, availability, pin fit, access, panel rails and spacing before selection. |
| [Phoenix 1705469](https://www.phoenixcontact.com/en-mx/products/pcb-terminal-block-smkds-25-2-508-1705469) | 15 A cULus B and Ø1.4 mm hole | Does not solve the rating and hole constraints. |
| [WJ131-5.08](https://media.digikey.com/pdf/Data%20Sheets/Reliance%20North%20America/WJ131-5.08.pdf) | 20 A Group B, Ø1.6 mm drill | Requires a footprint review and larger hole. |

## F1 and both clips

[Littelfuse KLDR025.TXP, pp. 1–4](https://www.littelfuse.com/assetdocs/kldr-datasheet?assetguid=8f8c3052-d0e1-411d-9a86-62bff0e1cf9a) is a 25 A, 600 VAC, time-delay Class CC fuse. Its AC interrupting rating is 200 kA RMS symmetrical for the fuse. The opening table shows why it cannot establish a 15 A or 20 A operating ceiling.

| Current | Data sheet condition |
| ---: | --- |
| 25 A | Temperature stabilization |
| 33.75 A | 60 minutes maximum to open at 135% |
| 50 A | 12 seconds **minimum** at 200% |

[01250003H, 125 series](https://www.littelfuse.com/assetdocs/littelfuse_fuse_clip_105_106_125_datasheet?assetguid=7f5dd6c3-968b-45d2-8391-6d27f22d0f39) is a 30 A maximum, 13/32-inch size clip with ears. The four 1.20 × 2.50 mm slots have 10.80 mm centers per clip and 41.76 mm between the outer slot centers. Check seating of the 10.3 × 38.1 mm cartridge including its stepped end. Generic clips do not establish Class CC rejection, contact retention, working voltage, guarding or fault duty of the installed holder. Keep the cartridge out pending evidence for the complete arrangement.

Compare the actual prospective fault current, upstream protection, overload duration, fuse clearing and let-through, startup inrush and conductor, terminal, trace and choke limits. Select a coordinated protective arrangement. Simply lowering F1 could create nuisance opening without resolving those questions.

## L1 and RV1

**L1** · [TDK B82726S2203A020, pp. 3–5](https://www.tdk-electronics.tdk.com/inf/30/db/ind_2008/b82726s22x3.pdf) is the 1.6 mH, 250 VAC, **20 A** variant. The 24 A sibling is 0.75 mH. Voltage is specified at 50/60 Hz, current at 50 Hz and +60 °C. The line path uses 1–4 and neutral 2–3. The 10 × 25 mm grid and Ø2.50 mm holes allow nominal Ø2.0 ±0.1 mm leads. Both windings together at 4.5 mΩ typical **each** at 20 °C dissipate 2.025, 3.600 and 5.625 W at 15, 20 and 25 A RMS. The last point is an overload example. This excludes higher hot resistance, AC and core losses. At 20 A there is no margin against the reference current. Apply ambient derating above 60 °C and qualify the distorted 60 Hz waveform and local temperature.

**RV1** · [Littelfuse TMOV20RP175E, ratings and dimensions](https://www.littelfuse.com/assetdocs/varistors-tmov-datasheet?assetguid=BD475732-1071-4352-B8AA-F78B0007EB05) sits across fused, unfiltered line and neutral. Limits include 175 VAC continuous, 225 VDC, 243–297 V at 1 mA, 455 V maximum clamp at 100 A (8/20 µs), 135 J at 2 ms and 10 kA for a single 8/20 µs pulse. These ratings do not ensure a 280 V bus ceiling. Review surge exposure, thermal disconnect, short-circuit failure and fuse coordination separately.

The inline 7.50 mm, Ø1.20 mm holes sit within the nominal pitch range of 6.5–8.5 mm. The bulk drawing also shows a 1.5–4.0 mm lead stagger and Ø0.76–0.86 mm leads. Only 0.34 mm diametral play remains at maximum lead diameter. Check an actual formed sample for fit without stressing the coating or thermal link. Resolve the adjacent wire envelope at the same time.
