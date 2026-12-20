# Temper Bench 1 copper trial · offline engineering only

**Do not order, assemble, connect or energize.** This is the rectangular Bench 1 candidate with revised pours on five nets and one relocated gate-output via at TP1. Its J4 interface differs from stage15b. The original stage15b J4.1 puts 15 V on a logic input at the R8-VIA end. Keep those boards disconnected. The rectangle conflicts with R43.

Open section.kicad_pro with KiCad 10.0.4 and the supplied local libraries. K1 and K2 are schematic representations of external parts. Keep field and logic returns separate. J11 has no installed sequencer. The simulation and independent observations in docs/rfq03/benchproof are requirements for review. J11 alone cannot implement them. No time delay was inserted at U88.

The circuit and source.patch are unchanged from Bench 1. That patch relates to the earlier PWM placement study. Only the board file and this note differ from the Bench 1 package, besides the internal manifest. Review dimensions, field harness, protection, independent interruption, sensor integrity, insulation, supply details and thermal and transient results before adopting any design.
