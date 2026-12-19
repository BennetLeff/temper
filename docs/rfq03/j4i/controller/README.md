# Controller return for supervisor status

Experimental schematic only. Keep J4 disconnected and manufacturing on hold. No controller copper, connector location or harness is released. J12 already serves the rim probe. This revision reserves J16, a B2B-XH-A(LF)(SN) with active-high status on pin 1 and SELV ground on pin 2. **J1 and J2 use that same header.** Resolve misconnection by keying or changing the connector family before physical integration.

J16.1 drives U53.2 through the remote 330 Ω source. R160 and R161 independently bias that input low at 10 kΩ each. U53 is a non-inverting Schmitt buffer powered from local v3v3 with C144 bypass. Its output reaches U8.7 through R162 (390 Ω). R163 (6.8 kΩ) opposes the expander pull-up if that output goes high impedance. U53.1 has its own NC net. U8 is the TCA9555 at 0x20. Read register 0 bit 3 with configuration bit 3 set in 0x06 and polarity bit 3 clear in 0x04. Only a new valid low then high can indicate fresh readiness. A sampled high cannot independently guarantee shutdown, detect every short or prove that an actuator is safe. Existing R8-VIA has none of this receiver and its bare input can read high.

## Replay

Keep this directory under j4i in the review checkout. Use the offline uv cache containing atopile 0.2.69 and the pinned Mac checkout. Run from this directory with a fresh output path.

```sh
UV_CACHE_DIR=/path/to/offline-cache sh check.sh /path/to/temper /tmp/new-controller-review
```

The script builds the patched owner ATO in scratch space. It uses resolved component attributes because the raw Atopile netlist's libsource can identify a different part sharing a footprint. The original ATO lacks R159 and includes older part choices. Only the seven new instances are rendered from the build and appended to the pinned R8-VIA sheet. KiCad XML exports verify all 344 original symbols' values and footprints, 1,061 original pin connections and the 17 additions. The original renderer uses passive pins and global labels for layout comparison. The generated project mirrors Ctl symbols and local footprints. The 28 remaining KiCad warnings are isolated labels. The run checks schematic consistency only.

## DC limits

The 96 cases use ±1% endpoints for five resistors with both J16 pulls present or either one open. These are sensitivity checks at a common 3.0 V test point using a shared ideal ground. They assume the 16 mA drive limits apply at these lighter loads and endpoint leakage bounds hold at intermediate voltages. See TI’s [SN74LVC1G11](https://www.ti.com/lit/ds/symlink/sn74lvc1g11.pdf) and [SN74LVC1G17](https://www.ti.com/lit/ds/symlink/sn74lvc1g17.pdf) electrical characteristics and [TCA9555](https://www.ti.com/lit/ds/symlink/tca9555.pdf) sections 7.3 and 7.5.

| Node | High minimum | Low maximum | Inactive driver maximum | Acceptance |
| --- | ---: | ---: | ---: | --- |
| U53.2 | 2.2470 V | 0.3890 V | 0.1515 V | Above 1.92 V or below 0.89 V |
| U8.7 | 2.2670 V | 0.4156 V | 0.7555 V | Above 2.10 V or below 0.90 V |

Inactive cases allow 10 µA driver leakage plus 5 µA at U53 or 100 µA from U8. The model provides no guarantee at nominal 3.3 V or across actual rail and temperature corners. Resolve thresholds, leakage, ramp and partial-power behavior, cable transients and return offsets, receiver failures, layout, connector keying and bench validation before enabling the target.
