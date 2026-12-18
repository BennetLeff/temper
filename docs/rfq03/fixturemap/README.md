# Controller J11 fixture review · U586–U588

**J11.3 is GPIO0 and the shared I²C clock. J11.4 is UART0 TX.** The firmware header's pin comment is wrong. Its GPIO number is correct. This review covers only the C53 controller's ten-contact land. The power board also has a connector named J11 on the blower mains branch. Keep J4 disconnected. Manufacturing and powered work remain on hold.

The original Temper root selects native-21 stage15b, PCB SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. All changes below apply to private copies. No owner file, board, image or physical fixture changed.

## U586 · Establish independent contact expectations

The controller handoff, C41 decision, controller source and firmware's controller-layout test fixture all assign pin 3 to IO0 and pin 4 to TXD0. Controller ORDER §6 and the firmware home-lab logger agree on USB polarity and identify the two ground contacts. Both exclude USB VBUS. The [contact table](contacts.tsv) records board coordinates in mm as viewed from the component side, and module pad numbers separately from GPIO numbers. The [earlier ERC review](../opendigital/README.md) established that J11.9 and J11.10 are spare contacts.

| Contact | Board evidence | Consequence for review |
|---|---|---|
| 1 | Controller v3v3 | This is the controller rail. A VBUS assignment would expose that rail to an unintended supply. |
| 2 | U4 enable, R109 and C91 | A load here can change reset timing or hold the controller in reset. |
| 3 | U4.27 GPIO0, R111 pull-up, U8.22 and U52.2 | External loading can affect both the sampled boot mode and the running clock for the TCA9555 and EMC2301. A UART assignment is invalid. |
| 4 | U4.37 GPIO43, UART TX | A transmit-only signal. The UART receive pin on U4.36 is UI_MISO through R115 to J7. Neither contact 3 nor 4 provides a UART RX path. |
| 5, 8 | selv_gnd | Distinct PCB contacts on the same return net. |
| 6, 7 | U4.13 GPIO19 USB_DN and U4.14 GPIO20 USB_DP | Polarity matters. These nets have exactly two endpoints each. |
| 9, 10 | p9, p10 | Each is one isolated pad. Fixture-side assignments remain unverified. |

[Tag-Connect's exact TC2050-IDC-NL product](https://www.tag-connect.com/product/tc2050-idc-nl-10-pin-no-legs-cable-with-ribbon-connector) has a ten-conductor 0.1-inch ribbon termination. [Drawing sheets 1–2](https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/TC2050-IDC-NL_Datasheet_8.pdf) distinguish the PCB top view, probe end and IDC end. Contact positions are keyed by one guide hole on one end and two on the other. The board and IDC connector use different physical row layouts. The written adapter requirements agree, but no as-built cable drawing or measured continuity record was located in the reviewed controller, home-lab or RFQ materials. The adapter's actual orientation and isolation are still open.

[Espressif's module data sheet](https://documentation.espressif.com/esp32-s3-wroom-1_wroom-1u_datasheet_en.pdf) identifies the ESP32-S3-WROOM-1U-N8, the module pins in §3 and the GPIO0/GPIO46 boot table in §4.1. R20 pulls the shared fan PWM strap GPIO46 down. R110 pulls the UI_DC strap GPIO45 down. These are connectivity checks. Actual reset levels, eFuse state and startup behavior with external loads remain unknown. The [USB console documentation](https://docs.espressif.com/projects/esp-idf/en/latest/esp32s3/get-started/establish-serial-connection.html) independently confirms the D− and D+ GPIO assignment.

The firmware defaults select USB Serial/JTAG, disable the UART console and declare 4 MiB of flash. The N8 module has 8 MB physical flash. The checked partition file ends at offset 0x310000, within the smaller 0x400000 configuration. This static difference alone shows no partition overrun. The check makes no claim about an installed image or the actual flash device.

## U587 · Correct the comment and test the verifier

The [header patch](controller_pins.h.patch) preserves every byte outside the one comment. The [firmware and fixture checks](fixture.py) compare the header, HAL pin assignments, configuration, project fixture notes and original netlist. Five negative controls challenge USB polarity, VBUS isolation, the handoff's UART pin, the GPIO number and the disabled UART console.

The original controller verifier combines both USB endpoint sets and checks whether the debug land occurs anywhere in the union. A swapped pair or even a missing leg passes that condition. The [trial verifier patch](verify_controller.py.patch) requires the ordered ten contacts, separate USB endpoints, the correct boot and transmit positions, both grounds and two unused contacts. Both verifiers pass the eight original miscellaneous checks on unmodified controller data. Only the trial rejects all seven simulated faults. They cover swapped USB, missing D+, swapped boot and TX, reversed contact rows, a spare on reset, missing ground and missing rail.

## U588 · Recheck physical evidence

The [native reader](physical.py) compares each fresh schematic XML export with the actual KiCad pads. Both R8-VIA and the [source-bound controller](../sourceboard/trial.sha256) preserve the ten front contacts, no paste, three nonplated guides and correct hole orientation. The clearance checks repeat the owner's C53 service-clearance geometry on each copy. They exclude only the direct outward trace exits from their own pads.

| Measured feature | R8-VIA | Source-bound controller |
|---|---:|---:|
| Minimum via copper gap over all contacts | 0.671300 mm | 0.671300 mm |
| Minimum via drill gap | 0.821300 mm | 0.821300 mm |
| Minimum other route or via gap | 0.671300 mm | 0.671300 mm |
| Minimum front fill gap | 0.671300 mm | 0.671300 mm |
| Pad 7 to nearest via copper | 0.789245 mm | 0.789245 mm |

The project screen uses 0.508 mm against other routing and verifies an empty centre strip. The [revision note](revision.patch) distinguishes these measurements from the older 0.382 mm concern in FIRST-LOT.md. The owner's separate centred probe-nose estimate of 0.900 mm to the C91 courtyard does not establish upper-body, cable, clip, tolerance or actual board access. Those checks remain open.

Run the [offline replay](check.sh) from this directory with KiCad 10.0.4 and its Python. The optional second argument includes the exact compiled review directory. Without it the script checks R8-VIA only.

```sh
sh check.sh "$TEMPER_ROOT" "$COMPILED_PCB_DIR"
```
