# Soft start and mains cut-off

2026-12-23. **Calculated, not built or measured. The qualified reviewer must accept it before mains.**

Plugging in the power board alone can ring its 170 V bus to 290 to 390 V (`../inrush.txt`). This limits it to about 210 V, with bought parts and no circuit board.

```
L from stop switch -- F (20 A) -- K1a --+-- R1 33 ohm -- F2 1 A fast --+-- J1.1 (L)
                                        +-- K2 contacts --------------+
N from stop switch -------------- K1b ----------------------------------- J1.2 (N)
K1 coil: L after F -- thermostat on heatsink -- thermostat in the hob's air outlet -- K1 coil -- N from stop switch
K2 coil: from K2's own output tab to K1b's output tab, on two stacked piggyback terminals (K2's output tab holds J1.1, F2 and the coil), never under J1's screws
```

| Part | Choice | Why |
|---|---|---|
| K1, K2 | Omron G7L-2A-TUB-CB-AC100/120, two of the same | 25 A contacts; coil pulls in by 75 V, 132 V at most, closes within 30 ms (Omron data sheet). K1 cuts both wires. K2 uses one pole |
| R1 | 33 ohm, 50 W, metal-cased wirewound, screwed to an earthed plate (Vishay RH050 series; confirm this value is stocked) | charges the bus in a few milliseconds |
| F2 | 1 A **fast** fuse, 250 V, with holder | if the bus is shorted, K2 never closes and about 3.6 A (436 W in R1) flows: this fuse opens in well under a second. Charging needs only 0.03 A²s |
| Thermostats | normally closed, 250 V, self-resetting, two | cut the mains without any firmware. Temperatures to be set after the first heat measurements |

How it works: K2's coil is fed from behind the resistor, so it can close only after the bus has charged. No control wire, no firmware.
A closed K2 at plug-in would bring the old surge back; it does no lasting damage (`../inrush.txt`), but the board may refuse to start until the bus falls.

`soft_start.txt`: bus peak 210 V when K2 closes at 10 ms or later, 244 V at 5 ms. The firmware refuses above 217 V and the hardware trips at 272 V. 47 ohm or more is worse, because the bus charges too slowly.

**Never put a thermostat on the coil former:** its metal case would heat in the field and stop the cooker. Keep it 158 mm or more from the coil's axis.
If K2's coil wire comes loose, K2 never closes, F2 opens at the first START, and the cooker reports a line fault.
If a dip opens K2 while the cooker is heating, F2 may open too: the cooker then stays dead until F2 is replaced. Keep spares. If K2 welds shut, nothing shows it:
with the plug out, check with a meter now and then that K2's contacts are open.
R1 is screwed to a 100 x 100 x 2 mm aluminium plate, which goes to the earth stud. All joints are 6.35 mm insulated crimp terminals on the relays' tabs.

Not settled: the 24 V supply's input capacitor is assumed to be 47 uF; K2 may see a short 80 A pulse as it closes (worst outlet), which Omron's sheet does not rate; the thermostats' part numbers.
