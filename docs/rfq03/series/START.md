# Temper · dual contactor sketch

**Electrical study only. Do not wire, power, fabricate or order. Keep the original boards disconnected.** The cabinet is hypothetical. KiCad 10.0.4 can open section.kicad_sch.

Find K1 and K2 at the bottom. They represent two external LC1D18BL assemblies with separate mechanical systems. The six logical pins map in order to 1L1, 2T1, A1, A2, 21 and 22. Other poles are unused. Both Harness names are wiring labels and have no PCB footprint. FIELD_24 and FIELD_RET are an unfitted floating supply boundary. HOLD, FIRE and WINDOW have no drivers. Restoring field power with a stored request can reclose contacts. A coil-command bit cannot prove contact state.

The circuit retains PS2 on the J3 thermal loop. PS1 and PS2 have a 2,000 m operating limit in the reviewed datasheet. No 3,000 m approval is implied by the contactors. The checker models a startup cross-check separately. It has no physical receiver, independent current proof, contact timing guarantee or fault memory in this sheet.

See docs/rfq03/series/README.md and run bash check.sh --archive from that directory. The netlist omits private sheet path prefixes. The assembly schedule and geometry checks do not qualify a PCB.
