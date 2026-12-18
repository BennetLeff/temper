# U531 supply pin and fitted bypass audit · U553–U555

**The U531 board has C50 fitted in its design data. The older layout check also passes with that capacitor marked do not populate.** On a private board copy that single flag change left both the 22-check layout report and the fabrication DFM report byte-identical. The new check rejects the altered assembly. This is a demonstrated gap in the checks, with no evidence of a missing physical component.

The [U531 review](../j16parts/README.md) has PCB SHA-256 `f57902c836a664922bf30ff6190fc271268cac4189da8467ccbf91105b834be5`. Keep J4 disconnected and manufacturing on hold. The original native-21 stage15b baseline, RFQ files and owner tools remain unchanged.

## U553 · Separate reset from power

The [25 drawing corrections](../fieldcheck/differences.tsv) include TPS3823A-33DBVR at U21. The older model dictionary recognizes only the non-A order number. Its layout fallback treats both U21 pads on 3.3 V as supply pins. The separate owner current calculation raises an unmodelled-part error for the A part.

[TI SLVS165O, pp. 3–4, 7 and 18](https://www.ti.com/lit/ds/symlink/tps3823.pdf) identifies the A device and its pins. The [review patch](roles.patch) gives the exact A part a separate entry. The [reader](pads.py) passes the actual U21 pad nets to the owner current function in isolation.

| U21 pad | Function | U531 net |
|---|---|---|
| 1 | Active-low reset output | `wdt_good` |
| 2 | Ground | `selv_gnd` |
| 3 | Manual reset input | `v3v3` |
| 4 | Watchdog input | `IL_WDI` |
| 5 | VDD | `v3v3` |

The amended model counts one 0.025 mA term. TI §6.6 specifies that maximum with WDI, MR and outputs open. This board ties MR high and drives WDI. Driven-pin current, watchdog behavior and full-system rail margin need separate evidence. The trial makes no timing claim.

## U554 · Reconcile the supply rows

The [old report](historical.tsv) has 48 generic measurements. The [amended report](supplies.tsv) retains 47, removes the spurious U21.3 to C66 row and adds five. This gives 52 supply pads on 48 ICs and 50 distinct nearest capacitors. Three U14 pads select C85. U13 is a shunt reference with no modeled VDD pin.

| Added pad | Reason for prior omission | Rail | Nearest capacitor | Pad centers |
|---|---|---|---|---:|
| U1.3 | VIN modeled as other | v15_selv | C5 | 2.18 mm |
| U2.3 | VIN modeled as other | V15_BLW | C14 | 2.18 mm |
| U51.3 | VIN modeled as other | V15_BLW | C123 | 2.18 mm |
| U16.2 | IN modeled as other | v5_drop | C95 | 1.98 mm |
| U50.3 | RTD2_AVDD omitted from generic rail list | RTD2_AVDD | C110 | 4.06 mm |

[TI TPS6293x, table 7-1](https://www.ti.com/lit/ds/symlink/tps62933.pdf) places VIN on pin 3 for both buck variants. [TI TLV760, p. 3](https://www.ti.com/lit/ds/symlink/tlv760.pdf) places IN on pin 2 and OUT on pin 1. The independent check includes the three buck input companions C4, C13 and C122 and the U16 output capacitor C96. The pre-existing RTD-specific edge check already covers U50.3 at 2.61 mm against its 3 mm limit. The generic 5 mm limit uses pad centers and comes from the project layout rule.

## U555 · Check the fitted parts and actual geometry

The [Rust audit](verify.rs) reads 949 numbered U, C and R pads through KiCad 10.0.4. It checks fitted status, matching Value and MPN fields, model roles, all 25 corrected positions and the divider endpoint pairs. All twenty corrected capacitor references appear among the selected bypasses. An unexpected pin role or missing expected capacitor stops the comparison.

U21.5 is 1.980 mm from C50.1. Omitting C50 from the search leaves C66 only 4.429 mm away, inside the generic limit. C66 already serves U6. The audit requires the watchdog’s C50 and the measured supply assignment. The [four front-trace stubs](stubs.tsv) terminate in distinct vias. Their center spacings are 2.092 mm on the rail and 4.433 mm on ground. These spacings do not measure current paths through filled planes. Effective capacitance under bias, impedance and transient performance remain unverified.

The ten rejected controls cover C50 marked DNP on a real board copy plus nine changes to the extracted records. These change the MR role, supervisor suffix, R23 or C50 part number, C50 position, C95 input, C96 return, C13 supply or U21.5 via position.

## Replay

From the integration checkout, provide the complete [retained U531 directory](../j16parts/review.sh) with its expanded project. The first command checks actual board geometry and both pin models. The second also runs the older layout and DFM tools with C50 marked DNP and repeats both checks on the intact U531 board with the model patch.

```sh
sh docs/rfq03/pinmodel/check.sh "$TEMPER_ROOT" "$U531_DIRECTORY"
sh docs/rfq03/pinmodel/check.sh "$TEMPER_ROOT" "$U531_DIRECTORY" --native
```

The [runner](check.sh) checks the hardware and study hashes before and after the trial. It applies the existing [rear-side courtyard fix](../placement/back.patch) to copies of the [pinned owner files](owner.sha256). Only temporary copies receive the role patch and DNP change. The [native replay](native.sh) pins full report hashes separately. No manufacturing data is emitted.
