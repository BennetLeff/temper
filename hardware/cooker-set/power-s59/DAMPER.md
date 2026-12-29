# Damper across C39: a prepared remedy, not fitted

**Do not fit it unless a measurement asks for it.** s59 is ordered without it, and nothing on the board changes. Nothing here is built or measured; the sums are in `../tank/bus_caps.txt`.

**What for.** Each time the bridge switches, C5 and C6 ring with the four small films C38 to C41 at about 1.6 MHz. If that is stronger than calculated, the films run too warm. A resistor with a capacitor in series across C39 takes the ring's energy out.

**When.** Either of these: `BENCH-S57.md` F2a gives over 350; or, in `MAINS-S57.md` part 3, one of C38 to C41 is over 20 °C above its air.

| At 29.4 A, by the sums | Without | With |
|---|---|---|
| Hardest worked film | 5 A, 20 °C of warming; 41 in the worst case tried | 2 to 3.4 A, 4 to 10 °C |
| C5, C6 | about 16 A, 18 °C | 13 to 14 A, 9 to 11 °C |
| Heat in the damper's resistors | - | 4 to 5 W; 6 taken |

## Parts

| Part | Number | From the maker's sheet | Here |
|---|---|---|---|
| 2 capacitors 0.22 µF side by side, 0.44 µF together | TDK **B32652A6224K000** | [TDK, June 2026](https://www.tdk-electronics.tdk.com/inf/20/20/db/fc_2009/MKP_B32651_658.pdf): 630 V DC, 250 V AC, 6.8 A at 100 kHz for 20 °C of warming, 400 V/µs, 110 °C, 9 x 17.5 x 18 mm, pins 15 mm apart (pages 14, 36) | 198 V at 140 V mains, 288 V at the over-voltage trip; 2 A each |
| 6 resistors 2.0 Ω side by side, 0.33 Ω together | Vishay **PR02000202008JR500** | [Vishay 28729](https://www.vishay.com/docs/28729/pr010203.pdf): metal film, 2 W at 70 °C, 75 °C per W, hottest point 220 °C at most, 0.78 mm copper leads, coating UL 94 V-0 (pages 1, 8) | 1 W each: about 75 °C over the air |

- **Why two of 0.22 and not one of 0.47 µF:** they are the same body as C39, stand 630 V, and TDK's curves for this pin spacing go up to 1 MHz. Those of the longer 0.47 µF types end at 200 kHz. By our sums 0.22 to 1 µF all do.
- **Why six small resistors:** no heatsink and no insulation to earth, and little inductance. TDK and Vishay give no figure at 1.6 MHz for these; that is assumed. Not wirewound. If two come loose the damper still works.
- **Pulses are no trouble.** A plug-in puts at most 0.01 J into all six; at the plug-in's 85 V/µs limit for C5 and C6 a capacitor is at a fifth of its own.

## Where

On top of the board, right of C39: **x 88 to 122, y 12 to 31**, between BR1's pins and the row of parts at y 33. No part stands there. Stay 10 mm from the heatsink and from any plastic, wire or tape: the resistors run at 130 °C and more.

```
 y 12   [ six resistors in a row, 10 mm or more above the board ]
              |                                    |
 C39.2 hv_ret-+ (left post)          [ 0.22 ][ 0.22 ] glued to the board, on their sides
 C39.1 bus_p ------------------------------+ (right post)
```

**How the 6 W leave.** Into the air, not the board. The right fan blows about 6.6 litres a second over the board; 6 W warm that by 1 °C. Through the two wires at most 1.5 W reach the board. So keep the resistors 10 mm up, side by side with 3 mm between them, their long side across the air.

## By hand

1. All off, both plugs out, bus under 5 V, 60 s waited, and the meter on C39's own pins. Board out of the box.
2. Take C39 out. The holes sit in thick copper: a 100 W iron with a wide tip, preheat to about 100 °C, solder sucker. **Do not pull:** a torn hole ends the board.
3. Solder a post of 1.0 mm tinned copper wire, 14 mm high above the board, into each hole (1.2 mm). Wet through to the top side.
4. New C39: its pins wound once round the posts and soldered, its body about 6 mm above the board. A drop of neutral-cure silicone under it.
5. Solder the six resistors between two straight 1.0 mm wires, like a ladder. Leads about 10 mm long.
6. Glue the two capacitors on their sides with the same silicone. One pin of each to the right post (bus_p), the other of each to one wire of the ladder; the ladder's other wire to the left post (hv_ret). Wire 1.0 mm, in PTFE sleeve, each way as short as it goes, **the two ways side by side: 50 mm at most.** Up to 80 nH in all still works; a wide loop does not.
7. Let the silicone cure for a day. Tug at each part.
8. Meter: 0.30 to 0.37 Ω across the ladder before it is joined; no short from C39.1 to C39.2; the bus's capacitance up by 0.4 µF. **Every part of it is HOT: live at mains.**

## Afterwards

- `BENCH-S57.md` A2 and the insulation test again, then F2a: by the sums the ringing now lies at 1.8 to 2.0 MHz and is down to 37 % within 1.5 µs. Slower: the wires are too long. F2a's 1.75 MHz and its 350 are for the board without the damper.
- `TRIP-TEST.md`: with both trips dead 486 A could flow at 95 V, 481 without the damper; the transistors' limit is 495. Damper before that test, or its row 6 again.
- `MAINS-S57.md`: the thermocouples on C38 to C41 stay, one more on a damper capacitor (20 °C over its air) and one on the board under the resistors.
- `tank/bus_caps.txt` and the host tests take the bus as 18.36 to 22.44 µF; with the damper up to 22.9. `test_k1_open wide` passes there too.
- If it is needed at all, the next board revision gets a place for it.
