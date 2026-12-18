# Digital ERC review · U577–U579

**U8.1 is an unused open-drain output in the polling design.** The firmware polls the expander. The verified INT net contains one pad and no consumer. TI explicitly covers an unused interrupt in its I²C expander checklist. Keep it isolated for this trial and retain the ERC warning. If a future cable, fixture or revision reads INT, revisit the pull-up and voltage levels.

This review covers [16 pins](pins.tsv) among the [28 single-pin labels](../sourceboard/singletons.tsv) in the exact compiled controller. No component, net, routing, firmware or ERC rule changes here. The original Temper root still selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. Keep J4 disconnected and manufacturing on hold.

## U577 · Trace the actual parts

| Pins | Evidence and disposition |
|---|---|
| U30.20, U50.20 | The [Analog Devices MAX31865 pin diagrams and pin description](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX31865.pdf#page=7) assign **do not connect** to pin 20 in the SSOP-20 package. Both MAX31865AAP+T instances declare this pin as NC3. Leave both isolated. Pin 20 has a different assignment in the TQFN package. |
| U22.9, U22.10, U22.13 | [Nexperia's ordering table](https://www.nexperia.com/products/analog-logic-ics/logic/gates/nand-gates/serie/74hc30-74hct30) identifies 74HC30PW,118 as TSSOP14. The [pin table, §5.2](https://assets.nexperia.com/documents/data-sheet/74HC_HCT30.pdf#page=3) marks these three positions n.c. Preserve isolation. The compiled manufacturer discrepancy below still matters for purchasing. The [second source build](../sourceboard/README.md) corrects both inherited attributes. |
| U24.12 | [TI SN74LVC14A, pin functions](https://www.ti.com/lit/ds/symlink/sn74lvc14a.pdf#page=4) identifies pin 12 as output 6Y. The unused gate's input 6A at pin 13 is tied to selv_gnd in interlock_block.ato and both netlists. Leave the output unloaded. Do not tie it to ground. |
| U45.1, U46.1, U12.1 | The resolved inverters are SN74LVC1G14DBVR. [TI's DBV table and footnote](https://www.ti.com/lit/ds/symlink/sn74lvc1g14.pdf#page=4) give pin 1 no internal connection and specify soldering the lead. Retain each pad without signal routing. These findings depend on the resolved part identity below. |
| U8.1 | [TI TCA9555, PW pin functions](https://www.ti.com/lit/ds/symlink/tca9555.pdf#page=4) and [§9.3.3](https://www.ti.com/lit/ds/symlink/tca9555.pdf#page=16) describe an open-drain INT output requiring a pull-up to VCC. The typical value given is 10 kΩ. [TI SCPA063, table 6-1, p. 12](https://www.ti.com/lit/an/scpa063/scpa063.pdf#page=12) explicitly permits an open INT when unused. Its use would require a pull-up. The internal GPIO pull-ups do not bias INT. |
| U8.7, U8.8 | P03 and P04 are spare GPIOs. The [TCA9555 description](https://www.ti.com/lit/ds/symlink/tca9555.pdf#page=3) describes internal pull-ups on undriven inputs. Keep these ports configured as inputs. Reassess this disposition if the part changes to a variant lacking those pull-ups. |
| U39.4, U39.6 | [MSKSEMI SRV05-4, C2836319, pin configuration](https://atta.szlcsc.com/upload/public/pdf/source/20240508/EF36D3FC5A9A50CF298BE201155B3B9D.pdf#page=2) identifies IO3 and IO4 as protection channels. The source uses IO1 and IO2 for J7_DC and J7_CS_EXP_N and connects pins 2 and 5 to ground and 3.3 V. Leaving the other two channels spare is a circuit interpretation. The table gives no explicit unused-channel instruction. Credit no protection from either spare. |
| J11.9, J11.10 | [Tag-Connect TC2050-IDC-NL, drawing](https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/TC2050-IDC-NL_Datasheet_8.pdf#page=2) shows ten contact positions. The controller.ato debug pin list explicitly leaves 9 and 10 unused. Preserve both pads and keep them unassigned in the fixture. The land pattern is excluded from assembly. Fixture wiring remains unverified. |

Two part-identity conflicts are deliberately checked on the pre-correction compilation. The U22 resolved attributes retain Texas Instruments for the Nexperia order code. See the separate [manufacturer correction](../sourceboard/maker.patch). For U45, U46 and U12 the raw default.net library part says TLV3201AIDBVR, while each source instance instantiates Lvc1g14. The resolved records, CSV and KiCad XML agree on SN74LVC1G14DBVR. Do not purchase or infer pin functions from those raw library entries. The verifier rejects a different raw identity so any corrected build receives a fresh review.

## U578 · Check the firmware assumptions

U8 has A0, A1 and A2 grounded. The [pinned firmware](firmware.sha256) addresses 0x20 and polls both input bytes starting at register 0. In the controller HAL, ctrl_exp_config0 returns 0xFF at initialization and restoration, and 0xBF while the food-probe chip select is asserted. Only P06 changes direction. Under [TI's configuration table 7](https://www.ti.com/lit/ds/symlink/tca9555.pdf#page=24), set bits 3 and 4 keep P03 and P04 as inputs. Neither bit has an assigned signal in controller_pins.h. These are static checks of the firmware paths, without a live bus or device.

**Fixture discrepancy.** The UART transmit comment in controller_pins.h says J11.3. Both netlists and the PCB put UART0_TX on J11.4. J11.3 carries I2C_SCL_BOOT on the boot strap and shares the clock with U8. Check fixture continuity against the schematic before use. Pins 9 and 10 remain unused regardless of this comment.

## U579 · Reproduce the review

Run from this directory after the [compiled controller check](../sourceboard/check.sh) has produced its exact frozen and PCB directories. The frozen input needs the pre-correction elec folder alongside it. The PCB input needs the local library, local.json or lib.json ERC report and its sibling unit's guarded.xml one directory above the PCB files. The PCB directory argument can be omitted when pcb and frozen have the same parent.

```sh
sh check.sh "$TEMPER_ROOT" "$EXACT_FROZEN" "$EXACT_PCB"
```

The [runner](check.sh) checks the hardware and RFQ hashes at both ends. The [reader](review.py) checks all 28 label names and UUIDs and traces the selected 16 through the source pin declarations, resolved attributes, CSV, compiled netlist, KiCad XML, schematic and PCB. Each label must have exactly the expected pad and no track, via or zone. Six negative controls challenge missing and duplicate warnings, a wrong pin, an added route and two GPIO direction changes. The upstream ERC replay keeps all 28 isolated-pin warnings and reports a second label warning per pin when all checks are enabled. Manufacturer references above were reviewed manually. The offline check verifies the local evidence, without retrieving vendor files or granting a waiver.
