# Panel R2: what the program must know

The panel's food probe has its own converter, U11: a MAX31865, the same chip and the same parts round it as the controller's U50. `rtd_food.c` and `rtd_food_service.c` work as they are. Only the way to the chip is new. **The program has it since the R2 integration** (`ui_esp32.c`, `ui_qual.c`, `rtd_food.c`, `probe_loop.c`): run on the host against a model of U11, compiled for the controller, never run on a board. `diag food ice` stores the ice-water reading, `diag food clear` forgets it. A probe programme ends 4 hours after START plus the timer's time; that figure is the program's own.

## 1. Expander U1 (`main/platform/ui_board_map.h`)

GP5 was a spare input. It is now an output, `UI_BIT_FOOD_CS`: the food converter's select, idle high.

| Register | Before | Panel R2 |
|---|---|---|
| OLAT, idle | 0x88 | **0xA8** |
| IODIR | 0x37 | **0x17** |
| GPPU | 0x37 | **0x17** |

Write OLAT before IODIR, as now. OLAT starts at 0x00 after a reset and would select all three devices.

- Old program, new board: GP5 stays an input, R27 holds it high, U11 is never selected. Nothing else changes.
- New program, old board: GP5 drives a pin with only R27 on it. The converter reads as absent: "no reading".

## 2. Select

U12 makes `CS_FOOD_N = GP5 OR BUS_BUSY`. BUS_BUSY is high while the display or the expander is selected. So U11 is selected only while GP5 is low **and** the bus is free, as the knob sensor and the TMP122 are.

Add a third device to `ui_qual.c`:

- `UI_QUAL_FOOD`, bit `UI_BIT_FOOD_CS`.
- Its frames are 16, 24 or 32 bits: register address, then one to three bytes. The table has one fixed length for each device; this one needs the length as an argument.
- Never pull GP3, GP5 and GP7 low together. `ui_qual_olat_select()` already clears one bit only.
- Every select write must carry the buzzer's bit as it stands, as `ui_qual_olat_select()` does; else each reading clicks.
- Wait 2 us after the select write and before the release write, as now. U11 needs 0.4 us.

## 3. Serial settings, for U11 only

| | |
|---|---|
| Mode | **1** (clock idles low, data taken on the falling edge). The others on this bus use mode 0. Use a second ESP-IDF device handle with no hardware select |
| Speed | **500 kHz at most.** Its data line has 2.2 kOhm in series on purpose; faster, the last part of each bit is not settled at the controller |
| Bus lock | the same one as display, expander and knob |

## 4. Reading

Use `rtd_food_service`, second instance, with these four operations: `bus_lock`, `bus_unlock`, `select` (write OLAT) and `xfer`. One hold for each tick, nothing waited for inside a hold. **Tick it from the panel's task:** the buzzer's state belongs to that task, and the controller's own copy of the service runs in another.
- `RTD_FOOD_LINK_STUCK` lasts until a reset: clear it when the panel is found again.

- Two-wire setting (D4 = 0), 60 Hz filter (D0 = 0), as for U50.
- DRDY is **not** connected. Read on the timer, 5 times a second.
- Fault cycle by hand, in two steps 5.5 ms apart. The automatic cycle is too fast for the input filter and flags a good probe.
- A hold costs about 0.1 ms for the frame and two expander writes. The buttons are read 1000 times a second and must stay so.
- `r_ref_ohm` 4300, `r_pullup_ohm` 1e6, `r0_ohm` 1000: no change.
- Take off the probe cable's resistance: 0.16 Ohm for 1 m of 0.22 mm2 (0.04 C). One fixed number.
- `ice_offset_k`: one reading in stirred ice water, stored for this board and this probe. It removes most of the board's own error of 0.9 C at 100 C.

## 5. What a reading may be used for

| Reads | Cause | Do |
|---|---|---|
| D5 set | no probe | show "no probe"; heating by pan temperature goes on |
| code outside 6554 to 18022 | broken wire, short, Pt100, thermocouple, most grill probes | "wrong or broken probe"; stop a probe programme |
| steady, but the pan is hot and the probe does not rise | plug wet, or probe not in the food | **stop a probe programme** |
| over 250 C | the PTFE cable's limit; or a 100 k grill probe, which reads far too hot | stop |

**A wet plug reads cold and no electrical test sees it:** 100 kOhm across the plug is 5 C low at 100 C, 10 kOhm is 44 C low. Cold means "heat on". So:

- The food probe may only ask for **less** heat than the pan limit, the power limit and the time limit allow. It never replaces one of them.
- A probe programme needs a time limit, and a check that the probe rises when the pan does.

## 6. If U11 hangs

STOP must go on working, and does: U11 reaches the bus only through 1 kOhm and 2.2 kOhm. If its data line is stuck, the expander still pulls the bus to a clean low or high. If it is shorted, R40 passes 150 mA and the 3.3 V stays up. Test it at bring-up: hold U11 selected by a wire from ground to the end of R45 beside U11, and press STOP.

A failed U11 is "no reading". It is not a lost panel, and must not count toward `UI_LOST_STOP_MS`.

## 7. Buttons

- SW1 to SW3 now have silver contacts that want 1 mA. R4 to R6 are 1 kOhm and give 3.3 mA. The maker's bounce limit is under 1 ms; keep the 15 ms.
- J11 puts buttons in the case in parallel. The program cannot tell which of the two was pressed.
- **A broken wire to a STOP in the case is not seen**: the contact is open until it is pressed. A stuck or shorted STOP is seen, and stops. At power-up require START, STOP and BACK all released before the first START.
