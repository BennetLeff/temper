# Temper Bench 1 · connector and copper experiment

**Offline design review only. Do not order, assemble, connect or energize.** The R43 controller bay collides with this rectangle. The original stage15b J4 pin 1 supplies 15 V into a logic input on R8-VIA. Keep those boards disconnected.

Open section.kicad_pro with KiCad 10.0.4. The schematic includes the two off-board contactors. J11 and J12 are different domains. Do not join their returns. J11 has no integrated sequencer, no validated status buffers and no power export. The 10 kΩ taps are for high-impedance observation. The CT protection path stays direct. J13 and J14 are separate M4 power contacts on this board. The mating hardware, interlock, disconnect, isolation, thermal design and harness are unqualified.

The source patch applies to the U831 placement archive. See docs/rfq03/bench1 in the J4-F checkout for the decision log, pin schedule, tests and unresolved work. The internal manifest covers every file except itself.
