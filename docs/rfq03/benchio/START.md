# Temper Bench 1 I/O study · design review only

**Hold purchasing, assembly, connections and powered tests.** This 290 × 190 mm bench board conflicts with R43. It is a separate candidate from native-21 stage15b. Keep stage15b and R8-VIA disconnected. The original power board supplies 15 V on J4.1 where the controller expects logic.

Open section.kicad_pro in KiCad 10.0.4 with the included libraries. The source patch applies to the Bench 1 Copper Study. The moves and route tables describe only this revision. Probe coordinates use the board frame in mm, viewed from the front. TP49 and TP50 are on the back. Probe pads are board-only. C208 is DNP despite its presence in the circuit inventory. R204 is nominally zero. U95 drives TP55 only. U87 still drives U88 directly. No blanking or new protection delay is authorized.

J11 now has local Schmitt receivers on the five commands. The four status taps retain their original limits. K1 and K2 are external symbols. Field and logic returns are separate. There is no installed sequencer, independent interruption, validated restart inhibit or qualified field supply. Dropping WINDOW alone can leave both coil requests set. See docs/rfq03/benchio for limits, tests and open issues. Do not use this package for fabrication.
