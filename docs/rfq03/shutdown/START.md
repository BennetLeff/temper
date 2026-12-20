# Temper · shutdown sizing study U799–U806

**Offline review only. Do not connect the boards, apply power, fabricate or order from this archive.** No header, external command sequencer, field supply, PCB or approved blanking circuit is present.

The five changed resistors preserve all U798 endpoints. The KiCad sheet retains two external contactors, an unblanked U88 current latch, separate unblanked U10/U11 overcurrent comparators and the MPM-20 study footprint. Keep all adjacent libraries when opening the sheet. The compiler aliases a and b are the two driver DIS nets.

Read loads.tsv for PS2 scenarios and waveforms.tsv for separate simulated bridge-off cases. The thermal, current and timing numbers are model outputs. No validated extinction time or safe restart follows. Consult docs/rfq03/shutdown in the repository for context, full inputs, source links, assumptions and verification scripts.
