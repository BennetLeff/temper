# Temper field interruption study · U791–U798

**Offline schematic only. Keep both original boards disconnected. No power, fabrication or ordering.** No command sequencer, field source, harness protection or routed PCB is included.

Open section.kicad_sch with the adjacent libraries. PS1 and PS2 use the prior IRM land pattern with MPM study values. K1 and K2 are off-board. Field loss detected by U81–U83 clears the holds and arm through U84. U85–U89 trip on a CT excursion when both DIS are high. The detector can trip on residual ringing, miss a shorted CT_POST input and lose its memory on brownout. Loss of field proof can be masked. A mirror transition cannot prove power-contact closure.

Read limits.txt and lockout.txt as model results. The hypothetical coil clamp and thermal cases are unqualified. The driver-disable names a and b in the compiler export map to leg_a-driver_dis and leg_b-driver_dis in KiCad. The repository contains the complete assumptions, independent mapping and replay under docs/rfq03/field. Review the 74 ERC warnings and inherited exclusions before making any new study.
