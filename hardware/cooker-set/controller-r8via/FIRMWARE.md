# What the firmware must do on controller R2

`controller_pins.h` already describes R2. It no longer has `CTRL_GPIO_FAN_PWM`, so **the firmware does not compile until item 1 is done.** That is on purpose: the old fan code would pulse relay K2.

Uses of the old name: `controller_board.c` line 57, `controller_board_esp32.c` `blower_create()`, `test_controller_pins.c` line 188. `tools/check_controller_pinmap.py` compares with the old source text of the controller; for R2 the board file itself is the reference (`hardware/cooker-set/pins.py`).

**Never flash an R1 program on R2.** It would switch K2 at the fan's pulse rate. (It could not heat: its MCP3202 frames read other inputs of U15 and return a quarter of the value.) R1's program belongs on an R1 board only, and this one on R2 only.

## 1. GPIO46 is EN_24V (was FAN_PWM)

High closes K2 on the power board, which lets 24 V reach the gate drivers. Low opens it. Plain output, preset low, then output enabled; no LEDC, no internal pull-up.

**What the read-backs do, and why the order matters.** With 24 V away the power board's hot 5 V dies, and its isolator then holds **BUS_FAULT high**. BUS_FAULT trips the latch, and `n21_request_interlock_reset()` refuses while it is high. BIAS_GOOD is gated by PERMIT on the power board: with PERMIT low it is low whatever K2 does. So K2 must close *before* the latch is reset, and BIAS_GOOD proves nothing about K2.

Start:

1. Gate pads low, RUN_EN low, EN_24V low.
2. Sensors good, mains there. (The fans are judged before START, not before K2: with K2 closed and RUN_EN low nothing heats.)
3. **Proof that K2 opens:** with EN_24V low, wait for the 24 V to run down; **BUS_FAULT must go high**. If it is still low at the time limit, K2 is stuck closed or 24 V comes in another way: a fault, no heat. The run-down time is the power board's and is not known here: measure it at bring-up, then set the limit.
4. EN_24V high. **Wait for BUS_FAULT low**, with a time limit. 60 ms covers only the relay; the 24 V filter and the isolated supply come on top. Not low in time: EN_24V low, a fault.
5. Reset the latch. PERMIT is still low.
6. At START raise RUN_EN, and check BIAS_GOOD 2 ms after PERMIT reads high.

**Overridden by the program as built (`relay24.h`, `n21_binding.h`):** EN_24V does *not* go low in standby, at an ordinary stop or for another fault. Opening K2 raises BUS_FAULT, which locks the power stage until a restart, and lets relay K1 go. It goes low only for a stage that stays on, 0.3 s after RUN_EN and the pads went low; before arming, when the proof fails; and when the pin does not follow. Every restart proves K2 again.

**Relay K1 (the soft start) hangs on the same 24 V and nothing reads it back.** Between step 4 and RUN_EN the program waits: 250 ms of BUS_FAULT low in the proof, never less than 200 ms at any other start, and 1.8 s of good mains after any gap in the line. Earlier heat would go through F3, 250 mA, soldered.

**While EN_24V is low, and until step 4 has ended, a high BUS_FAULT is no fault.** `power_bus_fault_tripped()` must not see it then (`state_machine.c`, two places), or every standby ends as FAULT_IGBT_SHORT, which only a power cycle clears. From step 5 on it counts as before. The red lamp D20 is lit in standby: that is normal.

A hardware trip drops PERMIT, not K2. Opening K2 is the program's second way of stopping; the self-test in step 3 is what keeps it proven.

K2 is fed from fan 2's 12 V: a dead fan 2 supply opens it. Remove the drive-voltage model of the left fan (`blower_aux.c`, duty to volts): `V_BLOWER` is now fixed, 12.0 V.

## 2. Both fans follow the EMC2301

Its PWM output drives both speed inputs through U54, one output each. **After power-up it stands at 0 %, for up to 4 s:** its fan setting is 00h, and only its own 4 s watchdog takes it to 100 % if nobody writes to it ([Microchip DS20006532A](https://ww1.microchip.com/downloads/en/DeviceDoc/EMC2301-2-3-5-Data-Sheet-DS20006532A.pdf), 4.11.1). So write the fan setting first thing, and never count on air in the first seconds. Writing it also stops that watchdog: turn on the continuous one if the fans are to go to full by themselves when the program hangs.

If U52 dies with its output low, both fans idle together. Each fan has its own speed reading (J10 on GPIO3, J15 on the EMC2301): judge both, as now (stop after 5.5 s). FAN_OFF (P15) still switches the left fan's supply only.

The 12 V supplies start in 14.5 ms, not 1.45 ms. 15 V arrives 26 to 49 ms after plugging in, then rises at about 2 V/ms.

## 3. U15 is an MCP3208

Other command bits, same clock (0.8 MHz), same mode 3, same 24 bits:

    tx[0] = 0x06 | (ch >> 2);  tx[1] = (ch & 3) << 6;  tx[2] = 0;
    ok = !(rx[1] & 0x10);      code = (rx[1] & 0x0F) << 8 | rx[2];

An MCP3202 frame gives wrong readings, so the RMS check fails and heating stays off.

| Input | Signal | Use |
|---|---|---|
| 0 | tank rms | as before |
| 1 | 2.500 V reference | as before; supply = 2.5 x 4096 / code |
| 2 | air bead J2.4, pull-up 10.0 k | open above 0.985, short below 0.05 |
| 3 | 15 V x 0.10794 | volts = code / 4096 x supply / 0.10794; normal **13.5 to 16.0**: it is measured behind D9, so a good 15 V +-3 % adapter reads 13.7 to 15.4 |
| 4 | heatsink bead, pull-up 30.0 k | open above 0.967 |
| 5 | coil bead, pull-up 16.5 k | open above 0.967 |
| 6 | rim bead, pull-up 1.00 k, through R173 | present or open only, but **read it always**: see below |

For the beads, x = code / 4096 needs no supply value: R = pull-up x x / (1 - x).

- **Coil and heatsink: judge "open" and "cold" by inputs 5 and 4, not by the fixed limit in millivolts.** Coldest good bead then accepted, worst case: coil -3.2 C, heatsink -13.3 C, air -7.1 C. Before, coil: 22.8 C. The trip in hardware is unchanged. Keep the processor's own readings for control, and compare the two: over 5 C apart above 40 C is a fault (my figure, to be settled).
- **Rim: open if the mean of 16 readings is above 4068.** An open wire reads 4070 or more, a good bead at 25 C 4067 or less, but 4081 if 1 uA leaks the other way. **So do not refuse heat on it while the sink and coil beads read under 35 C;** repeat the check once it is warm.
- **Rim, a duty while heating.** If U15 breaks inside with input 6 at 3.3 V, the rim's hardware trip moves from 275.5 C (267.4 to 284.2) to 281.8 (273.4 to 290.8). That same fault makes input 6 read "open". So above 35 C, input 6 "open" for 16 readings, or U15 not answering, means stop and refuse heat until it reads right. This is what makes R173 acceptable; do not leave it out.

## 4. The wall-current filter

R94 is 100 k and C72 10 nF, C0G. New constants, proved with `tank/wall_wave.py` in a scratch copy (all its checks pass; `wall_wave.txt` is that run):

| File | Name | Old | New |
|---|---|---|---|
| `wall_current.h` | WALL_FILTER_S | 1.103e-3 | **1.0103e-3** |
| | WALL_MV_PER_A | 45.0 | **45.69** |
| | WALL_UNFILTER_60 | 1.08295 | **1.07003** |
| `thermal_mgmt.c`, THERMAL_NTC_BAY | filt_r_ohm | 10000 | **100000** |
| | filt_c_f | 100e-9 | **10e-9** |

The buffer U7 stands between filter and processor, so the converter does not load the filter.

## 5. Sounder

Expander P03, `CTRL_EXP_SOUNDER`: high = on. Write the output register 0 first, then make the pin an output. It pulses by itself. It is on 15 V, so it works without fans. It is silent after power-up. **A reset of the processor alone does not silence it:** the expander keeps its outputs, so after a crash while sounding it goes on until P03 is written. Write P03 low early in every start.

## 6. The red lamp

D20 lights from the latch itself (P10), with or without the program: after a trip, and in every standby with K2 open.

## 7. At bring-up

**Warm each bead by hand and see the right reading move.** Heatsink and air bead share plug J2. Crossed, they look normal when cold, and the heatsink has lost its hardware trip.
