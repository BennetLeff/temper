# Temper Induction Cooktop Firmware

**s57 / C53 commissioning is on hold.** See [controller-only checks and limits](components/power/COMMISSIONING-S57.md) before using any bench image.

ESP32-S3 based firmware for the Temper induction cooktop, implementing a state machine-driven control system with comprehensive safety features.

## Architecture

### State Machine

The firmware is organized around a central state machine (`main/state_machine.c`) with the following states:

| State | Description |
|-------|-------------|
| `INIT` | Power-on self-test (POST) |
| `IDLE` | Standby mode, awaiting user input |
| `PAN_DET` | Pan detection phase (5s timeout) |
| `PREHEAT` | Aggressive heating to approach target |
| `HEATING` | Precision PID temperature control |
| `NO_PAN` | Pan removed pause (3s window to replace) |
| `COOLDOWN` | Active cooling after stop |
| `FAULT` | Safety lockout (requires reset) |
| `RUNAWAY_FAULT` | Runaway-comparator lockout (`main/state_machine.h`) |

### Components

```
firmware/
├── main/
│   ├── state_machine.c    # Core state machine logic
│   ├── state_machine.h    # Public API and type definitions
│   └── main.c             # Application entry point
├── components/
│   ├── control/           # PID controller, PLL tracking
│   ├── hal/               # Hardware abstraction layer
│   └── safety/            # Safety monitoring and fault handling
└── test/                  # Host-based unit and integration tests
```

## Controller pin map (controller R2, hardware/cooker-set/controller-r8via)

The firmware targets the integrated SELV controller. Its single pin map is
`components/hal/include/controller_pins.h` (numbers) plus the table in
`components/hal/controller_board.c` (function, owner, pulls, boot level).
`tools/check_controller_pinmap.py` checks both against the controller ato
(snapshot in `test/fixtures/controller-layout/`, or `--git-ref controller-layout`),
and `test/test_controller_pins.c` pins the rules below. Every module GPIO is
used (GPIO35 is the J4.1 BIAS_GOOD input on the J13-merge controller; see "BIAS_GOOD read-back").

- **RUN_EN = GPIO14** (DECISIONS C23). PERMIT = interlock latch AND RUN_EN
  (U37). 4.7 k pull-down, no internal pull-up; preset low before the pad
  becomes an output. Firmware can only remove permission with it; the
  safety cut (`ctrl_board_run_en_kill()`) latches it low until MCU reset.
  There is no RUNAWAY_CUT output on this board (GPIO15 is PWM_HB).
- **IL_WDI = GPIO18** (TPS3823A-33DBVR heartbeat). SUP_RUN_OK and RTD_DRDY are
  TCA9555 P14 and P07, polled over I2C every control tick.
- **TCA9555 (U8) bits**: P07 RTD_DRDY (low = ready), P10 LATCHED_FAULT_RB,
  P11 RTD_FAULT_RB, P12 HS_FAULT_RB, P13 COIL_FAULT_RB, P14 SUP_RUN_OK_RB,
  P15 FAN_OFF (L3, the only output), **P16 BLW_PG** (stage 16, C33: high = PS3
  present; input only), P06 reserved (second MAX31865 CS). `CTRL_EXP_<NET>` =
  8 × port + bit.
- **I2C**: SDA GPIO37, SCL GPIO0 (SPI-boot strap, 4.7 k pull-up; never an
  internal pull-down).
- **UI bus (J7, SPI3)**: SCK 40, MOSI 41, MISO 44, CS_OLED# 47, D/C 45,
  CS_EXP# 48. GPIO44 is U0RXD, so the console is USB-Serial-JTAG
  (`sdkconfig.defaults`). GPIO45 is the VDD_SPI strap: never an internal
  pull-up. The sounder is a self-oscillating buzzer on a UI-board expander
  output; there is no sounder PWM.
- **Rim NTC = GPIO9 / ADC1_CH8** (R36, C27, C31), tenth slot of the ADC1 pattern;
  Semitec 104GT-2 on a 1.00 k pull-up (0.489 V, 7.0 mV/K at 250 °C). It feeds
  the 250 °C pan cap with the pan RTD (`components/control/thermal_mgmt.h`).
- **Left fan (J10, controller R2)**: 12 V fixed, 4-wire. Its speed input and the
  right fan's (J15) both follow the EMC2301 (`components/control/box_fans.h`);
  there is no PWM from the ESP32 and no buck trim any more. On/off: expander
  P15 FAN_OFF (latch written 0 = on before it becomes an output). Tach: GPIO3
  PCNT, `BLOWER_TACH_PULSES_PER_REV` in `config.yaml`.
- **GPIO46 is EN_24V** (relay K2 on the power board): low in reset and until
  the firmware has proven that K2 opens (`components/power/include/relay24.h`).
- **U15 is an MCP3208**: its eight inputs, read between the RMS samples, repeat
  the heatsink, coil and rim beads and add the 15 V input, the 3.3 V and the air
  bead over relay K1 (`components/control/board_watch.h`).
- **Sounder J17 = expander P03**: on only in faults (`state_machine_sounder()`).
- **Blower supply and the inlet limit (stage 16)**: the blower runs from PS3
  (MPM-65-15ST, power-board tap F2 / J11, also the controller logic since
  s38; PS1 is deleted), so the inlet estimate's auxiliary allowance is PS2 +
  PS3 logic (0.26 A) + the PS3 blower term scheduled from the commanded drive
  (`components/power/blower_aux.h`), each counted by its worst-corner increment
  to the inlet RMS: 0.31 A off, 0.60-0.66 A at blower duty 0.5-0.4 (a curve; 0.597 / 0.663 A), 0.887 A at full speed or
  whenever the drive is unknown. A speed-up takes the allowance first
  and moves the blower 300 ms later; a fault goes to full speed at once. The
  regulated inlet total stays 13.5 A (COMMISSIONING.md step 8c).
- **BLW_PG, PS3 present (expander P16, controller C33)**: 20 k / 4.7 k from
  V15_BLW at J13, ≥ 2.74 V with PS3 on, ≤ 0.30 V without it. Debounced in the
  expander poll: 3 equal reads at 10 ms before it is "present" or "absent"; a
  failed or stale expander read is **unknown**, never "present"
  (`ctrl_blw_pg_update()`, `ctrl_exp_blw_pg()`). Use (`blower_ctrl_supply()`):
  - FG at 0 Hz while driven (the stall path) is labelled for the UI / log:
    BLW_PG 0 → **PS3 absent**, BLW_PG 1 → **blower failed**, unknown → the
    plain stall. All three take the same C28 derate (and stop on a rising sink).
  - **Start interlock**: PS3 absent before heating starts → no start (IDLE
    shows "NO BLOWER PWR"; PAN_DET, which every start path enters, applies no
    power and returns to IDLE). Unknown does not block: the stall path still
    protects.
  - **Plausibility**: BLW_PG 0 while the tach shows the blower turning for
    > 3 s (`BLW_PG_PLAUS_TIME_MS`, provisional) latches a BLW_PG sense fault
    until reset; BLW_PG is then ignored (stall-only behaviour). No derate on
    that alone.
  - The PS3 inlet allowance never drops on BLW_PG 0: PS3's AC side may still
    draw with a failed output (`blower_aux.h`).

## BIAS_GOOD read-back (power board s48/s50, J4.1; power-stage OPEN-ITEMS B13 H2)

Stage 48 (power-stage DECISIONS 67) routes the power board's BIAS_GOOD (U40, the
heartbeat hold node: high only while the LS / HS-A / HS-B bias monitors are all
good and the heartbeat runs) to J4 pin 1 through R146 220 k. The power board
already holds both drivers' DIS high while it is low. Under option P (power-stage
candidate c50, stage 50) U46.A is driven from PERMIT through R135 100 k, so
**BIAS_GOOD = bias_ok AND PERMIT**: it is low whenever PERMIT is low and rises
≤ 0.53 ms after PERMIT at GPIO35 (falls ≤ 0.36 ms after it). Every check is
therefore keyed to PERMIT_RB (GPIO36, the final PERMIT after U37), not to the
state. Coverage of the H2 chain rows: 36.9 % (c50 §3, `fmea-s47-2026-10-15` §4 H2;
13.8 % as built), proved on every start instead of once per power-on.

| Check | When | Pass | Fail |
|---|---|---|---|
| 1. Low with PERMIT low | every control tick, every state (INIT included), once PERMIT_RB has been low ≥ `BIAS_GOOD_PERMIT_FALL_MS` (2 ms) | low | high or unreadable on `BIAS_GOOD_IDLE_TRIP_SAMPLES` (3) of the last `BIAS_GOOD_IDLE_WINDOW_SAMPLES` (8) judged ticks → `FAULT_BIAS_GOOD_STUCK` (`EVENT_BIAS_GOOD_STUCK`; U40 stuck high / Y–VCC, a U46 A–hb_rx short, R135 open floating high) through `enter_hardware_latched_fault()`, cleared only by a power cycle |
| 2. High after PERMIT | every start (every RUN_EN rise), in the binding: RUN_EN is raised with the pads forced low, BIAS_GOOD is read `BIAS_GOOD_PERMIT_RISE_MS` (2 ms) later, and only then are the pads released | high | low or unreadable → RUN_EN dropped, the request held refused (no retry), "NO POWER BIAS" (`EVENT_BIAS_GOOD_LOW_AT_START`): back to IDLE from PAN_DET, to COOLDOWN from a PREHEAT / HEATING restart; not a fault |
| 3. High throughout | every control tick while PERMIT_RB is high and has been for ≥ `BIAS_GOOD_PERMIT_RISE_MS` | high | low or unreadable for ≥ `BIAS_GOOD_DROP_DEBOUNCE_MS` (20 ms, three 10 ms samples) → `FAULT_BIAS_GOOD_LOST` (`EVENT_BIAS_GOOD_LOST`) through `enter_hardware_latched_fault()` (RUN_EN kill + shutdown), cleared only by a power cycle |

- **Start order (controller DECISIONS C39, "raise RUN_EN only with the PWM idle
  (RUN_EN rising re-arms the detector)").** `n21_binding.c` `start_sequence()`
  forces the pads low, raises RUN_EN, waits `start_check_us` (=
  `BIAS_GOOD_PERMIT_RISE_MS`; the drivers enable ≤ 13.6 µs after PERMIT plus the
  unpublished 2EDR8259X DIS-to-output delay, both inside it), checks that PERMIT_RB
  followed RUN_EN and that the interlock is healthy, reads BIAS_GOOD, and only then
  releases the pads. Before this the binding raised RUN_EN with the pads already
  live (the PWM captures are qualified at idle). Bench sessions use the same order
  without the BIAS_GOOD read.
- **Once per start, not per detection ping.** PAN_DET holds a 5 % request, so the
  bridge and PERMIT stay up for the whole detection (the legacy
  `power_service_pan_pulse` ping is disabled). RUN_EN toggles only when the request
  goes to zero and back (e.g. the PID at target) or at `pwm_disable_all()`; each
  re-raise is a fresh start and runs check 2 again. A future ping must pulse the
  PWM with PERMIT held high, not pulse PERMIT.
- **PERMIT_RB must follow RUN_EN** (C23: PERMIT = latch Q AND RUN_EN). The binding
  takes interlock health from the expander's LATCHED_FAULT_RB (P10) and requires
  PERMIT_RB == RUN_EN; PERMIT_RB high with RUN_EN low is `N21_FAULT_HW` (the gate
  can no longer remove permission).
- **Debounce basis** (`config.yaml`). The 2 ms waits are 5.6× / 3.8× the worst
  fall / rise. Check 1 is 3-of-8 rather than three in a row: an hsb_good–hb_rx
  short toggles U46.A at line frequency, which 100 Hz sampling never sees three
  times in a row but which trips 3 of 8 within the first 8 judged ticks for duties
  of 42–60 % at 59.5–60.5 Hz. No debounce has a safety-time role: the power board
  cuts the drivers within the hold-node bleed (TP19 ≤ 90 µs after PERMIT falls,
  123 µs with one pump cap shorted).
- The decisions and the debounces are `platform_permit_step()`,
  `platform_bias_idle_step()` and `platform_bias_lost_step()` in
  `components/platform/platform_logic.c` (host tests in
  `test/test_platform_logic.c`); `power_bias_step()` in
  `main/platform/platform_esp32.c` runs checks 1 and 3 at the top of every
  `state_machine_update()` (host double in `test/state_machine_stubs.c`), and
  `power_bias_start_refused()` reports check 2 from the binding's telemetry
  (`test/test_n21_binding.c` pins the order, the wait and the refusal). The
  PERMIT edge is timestamped by the binding's RUN_EN change when it has one.
- Bus fault keeps priority: BUS_FAULT drops PERMIT in hardware, so a bias collapse that also raises BUS_FAULT at once latches
  `FAULT_IGBT_SHORT`. **A thermostat or F4 does not do that.** They cut the 24 V supply's mains; the 24 V sinks, U41 and U42 stop at
  17 to 19 V, the coil current ends, and the binding's "CT_ZC stale" comes first: `FAULT_POWER_STAGE`. BUS_FAULT follows up to 3.6 s later.
  The panel then says `24 V LOST: TOO HOT?` (`main/platform/power_watch.h`; four cases on the real binding in `test/test_power_watch.c`).
- Not implemented: the c50 optional checks (d) (GPIO35 high 50–406 µs after RUN_EN
  rises = read-back bypassed) and (e) (high ~0.5 ms after a PERMIT fall = slow hold
  decay, warning only); both need sub-tick sampling.
- **Fitted (2026-10-18; J13 rail merge).** `controller_pins.h` now defines `CTRL_GPIO_BIAS_GOOD_RB` = 35, so
  `platform_esp32.c` and the binding read J4.1 and checks 1 and 3 run. This firmware **targets the controller on branch
  `controller-j13-merge`** (J4.1 → 10 k → GPIO35, RAIL_OK_RB on expander P02). It does **not** match the C48 controller
  (`controller-c1-crs`), where GPIO35 is RAIL_OK_RB and J4.1 is the 15 V input. It also needs a power board with stage 50
  (U46.A drives BIAS_GOOD from PERMIT); on a board without it BIAS_GOOD is high at idle and check 1 would latch.
  RAIL_OK is read from the expander cache (freshness-checked like SUP_RUN_OK); it is hardware-latched (RAIL_FAULT), so no
  protection moves. Guard: `tools/check_controller_pinmap.py` against `test/fixtures/controller-layout/`.
- **Proposed pin: GPIO35**, freed by moving RAIL_OK_RB (U9 Y1_4, push-pull) to
  the spare TCA9555 **P02**, as C27 moved SUP_RUN_OK to P14. GPIO35 is
  input-capable, not a strap (0, 3, 45, 46), has no ADC (so no ADC2 / Wi-Fi
  conflict) and is free of flash / PSRAM on the WROOM-1-N8 (only the octal-PSRAM
  R8 parts take 35–37); 35–37 are already plain inputs on this board. RAIL_OK
  is hardware-latched (RAIL_FAULT), and the binding already reads SUP_RUN_OK
  from the expander cache with a freshness check, so the move costs no
  protection. A direct GPIO meets the high-Z requirement; a TCA9555 bit would
  not (its 100 k pull-up against R146 220 k holds a BIAS_GOOD low near 2.2 V, far above its VIL).
  Board parts: J4.1 → 10 k series → GPIO35, 1 MΩ 1 % to selv_gnd and 1 nF C0G at
  the pin. High reads ≥ 0.81 × V3V3 at 1 % corners (VIH 0.75 × VDD); U40 open reads
  ≤ 50 mV (50 nA leakage × 1 MΩ); τ ≈ 190 µs filters harness transients; the 10 k
  lets U37 win if a GPIO misconfigured as an output meets a J4.1–J4.9 short.
  Never an internal pull (45 k would hold 220 k at ≤ 0.6 V).
- **When the controller lands it:** `CTRL_GPIO_BIAS_GOOD_RB 35` and
  `CTRL_EXP_RAIL_OK_RB 2` in `controller_pins.h`, the GPIO35 row in
  `controller_board.c` (input, no internal pull, external pull DOWN), RAIL_OK
  from the expander cache in `n21_hw_esp32.c` `hw_read_status()`, the fixture
  refresh, then COMMISSIONING.md H2. The `#ifdef CTRL_GPIO_BIAS_GOOD_RB` blocks in
  `platform_esp32.c` and `n21_hw_esp32.c` have been built into an ESP-IDF 5.3.6
  image only with the define forced temporarily (never committed or flashed).

## Thermal trip ladder (L3, DECISIONS C32)

The hardware column is for R8-VIA. Sensor and ADC errors can
reverse the nominal trip order. Native-21 BENCH uses earlier software stops at
80 °C sink and 145 °C coil. It rejects clipped or invalid sensor evidence.
Physical margins and cold startup remain unqualified.

| | Fan law | Firmware derate | Firmware trip | Hardware trip (band) |
|---|---|---|---|---|
| Heatsink (Vishay NTCALUG01A104GA) | 88.6 °C | — | 95 °C (`OVER_TEMP_THRESHOLD`) | 101.8 °C (97.4–104.9) |
| Coil (Semitec 104GT-2, 100 k / 300 °C) | 140 °C | 150–160 °C | 165 °C (`COIL_FW_TRIP_C`) | 176.7 °C (165.8–185.1) |

Source: `docs/evidence/2026-10-12-thermal-trip-ladder-l3.md`, which supersedes
the IGBT-era 80 °C trip of `2026-08-15-thermal-threshold-decision.md`.
`test/test_thermal_mgmt.c` fails if any rung is reordered. Every NTC input has
a 10 k / 100 nF filter (30 k / 33 nF for coil and heatsink on R8-VIA; C29): readings are used only after it has settled
(`ntc_input_settled()`, ≤ 28 ms from power-up), and its ≤ 3.3 ms lag is
negligible next to the 100 ms thermal ticks. The calibrated 12 dB ADC range ends at 2.9 V.
Both the coil and heatsink channels have a divider that keeps them inside it.
Read through U15 by ratio (controller R2), a coil bead reads down to −3 °C and a heatsink bead down to −13 °C at worst
(`hardware/cooker-set/controller-r8via/beads.txt`); colder reads as cold/open. Either condition requests full blower speed and prevents
BENCH cooling proof. The rim has no usable reading below about 92 °C and
the bay below about 1 °C at nominal supply. See the
[isolated fixture checks](components/power/COMMISSIONING-S57.md).

Because cold and open read alike, a plausibility check (`thermal_plaus_t`,
run on every heating tick) latches a **rim-sensor fault** when the rim stays
below range for > 30 s while the pan RTD reads > 150 °C (rim dropped from the
cap; the pan RTD alone caps), and a **coil-sensor fault** when the coil is
flagged cold/open or reads below 25 °C for over five cumulative minutes above 50 % power (tank clamped to 17.5 A, blower full
speed). Both are shown on the display and held until MCU reset; the
constants are bench-tunable (`components/power/COMMISSIONING.md` step 8b).

`components/hal/include/temper_pins.h` is the legacy `elec/` board map, kept
unchanged for the tools that read it; controller firmware must not include it.

## Bench bring-up console (`diag`, controller C53 + UI board)

USB-Serial-JTAG console, one command per line. Same reader as `rtdcal pan ...` (`main/rtd_cal_console.c`,
the only `STDIN_FILENO` reader); `diag` lines run in the monitor task (`main/diag_console.c`). Parser, gate
and override expiry are pure and host-tested: `components/platform/diag_cmd.c`, `test/test_diag_cmd.c`,
fault injection `python3 test/mutants_diag_cmd.py`.

| Command | Gated | What it does |
|---|---|---|
| `diag help` | no | one-line summary |
| `diag status` | no | state + fault, RUN_EN low / killed, monitor stack; TCA9555 raw + decoded flags + snapshot age, F5 keeper counters; pan RTD (sample, 07h, cal state, gain), food probe, sink / coil / rim / bay NTC (+ raw ADC mV with `CONFIG_TEMPER_POWER_HW_BINDING`), fascia TMP122; blower J10 (duty, LEDC, rpm, diag, power cap, override); face fan J15 (programmed, drive, tach, override); UI summary |
| `diag ui` | no | MCP23S08 raw / debounced buttons, TMAG5170 last set x/y/z, \|B\|, SET_COUNT, error counters, knob, pending steps, TMP122 (ok / stale / counts), MCP23S08 resets |
| `diag i2c` | yes | probe 0x20 (TCA9555) and 0x2F (EMC2301), <= 10 ms each, plus their cached health |
| `diag i2c scan` | yes | probe 0x08..0x77, 8 addresses per 100 ms tick; flags missing expected and unexpected ACKs |
| `diag ui test` | yes | 100 ms beep and a 3 s "DIAG UI OK" screen with live buttons / knob, then the normal display |
| `diag blower <0..100\|auto>` | yes (not `auto`) | replaces the fan law: 0 = off (FAN_OFF), 1..100 = drive %, through the inlet schedule and stall detector; logs rpm each second |
| `diag facefan <0..100\|auto>` | yes (not `auto`) | EMC2301 drive pct * 255 / 100, applied at once; logs tach each second |

Gate: RUN_EN provably low (`ctrl_board_run_en_low()`) AND state IDLE, FAULT or RUNAWAY_FAULT. An override
ends (back to `auto`) on the first monitor tick or point of use where the gate fails, and after 60 s. The
console never changes a state, asserts RUN_EN or touches an interlock.

First-flash order (about 10 minutes): `diag status` (RUN_EN low, TCA9555 fresh, rail_ok / sup_run_ok, keeper
latch_ok, pan RTD converting, temperatures plausible) -> `diag i2c` -> `diag i2c scan` -> `diag ui` (press
START / STOP / BACK, turn and push the knob, re-run) -> `diag ui test` -> `diag blower 100`, `diag blower 30`,
`diag blower 0`, `diag blower auto` (rpm follows) -> `diag facefan 100`, `diag facefan 30`, `diag facefan
auto` (tach follows) -> `diag status`.

## Building

### Prerequisites

- ESP-IDF v5.0+ (for target builds)
- CMake 3.16+
- GCC (for host-based tests)

### Target Build (ESP32-S3)

```bash
cd firmware
idf.py set-target esp32s3
idf.py build
idf.py flash monitor
```

### Host Build (Tests Only)

```bash
cd firmware/test
mkdir -p build && cd build
cmake ..
make
```

## Testing

The firmware includes comprehensive test coverage with:
- **37 unit tests** for state machine transitions
- **30 integration tests** for complete operational sequences

### Running Tests

```bash
cd firmware/test

# Build all test targets
mkdir -p build && cd build
cmake ..
make

# Run state machine unit tests
./test_state_machine_only

# Run integration tests
./test_integration_only

# Run all tests via CTest
ctest --output-on-failure
```

### Test Categories

#### Unit Tests (`test_state_machine.c`)
- State initialization and defaults
- Individual state transitions
- Self-test pass/fail scenarios
- Fault detection (OCP, OVP, thermal, probe)
- Fault recovery conditions
- API boundary testing

#### Integration Tests (`test_integration.c`)
- **Startup Sequence**: INIT → IDLE → PAN_DET → PREHEAT → HEATING
- **Normal Operation**: Temperature regulation, timer countdown, manual stop
- **Fault Injection**: Over-current, over-temp, fan failure, probe faults
- **Power Cycle**: Recovery from idle, heating, fault states
- **Stress Tests**: Rapid state changes, long duration, sensor noise

### Test Infrastructure

Tests use the [Unity](http://www.throwtheswitch.org/unity) test framework with mock HAL implementations:

- `state_machine_stubs.c` - Mock implementations for all HAL functions
- `mock_sm_*()` functions - Control mock behavior (temperatures, currents, buttons)
- Time simulation via `mock_sm_advance_time()`

Example test setup:
```c
void test_fault_over_current(void) {
    setup_test();  // Resets mocks and state machine
    
    /* Reach HEATING state */
    state_machine_update();  /* INIT -> IDLE */
    state_machine_set_target_temp(100.0f);
    mock_sm_press_button(BUTTON_START);
    // ... setup to reach HEATING ...
    
    /* Inject fault condition */
    mock_sm_set_dc_bus_current(45.0f);  // > 40A threshold
    state_machine_update();
    
    /* Verify fault handling */
    TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
    TEST_ASSERT_EQUAL(FAULT_OVER_CURRENT, state_machine_get_fault());
}
```

## Safety Features

The firmware implements multiple layers of safety:

1. **Hardware watchdog (TPS3823A-33DBVR at U21)** requires a WDI falling edge before the 0.9–2.5 s timeout. Every two eligible control passes produce one falling edge. Monitor progress and a fresh healthy RTD reading are required.
2. **Software Watchdog**: State-specific timeouts (1-10s depending on state)
3. **Over-Current Protection**: DC bus current >40A triggers immediate shutdown
4. **Over-temperature protection** uses the 95 °C heatsink threshold and the thermal trip ladder above.
5. **Fan Failure Detection**: Tachometer monitoring during operation
6. **RTD Probe Monitoring**: Open circuit (>10kΩ) and short circuit (<10Ω) detection
7. **Thermal Runaway Detection**: Pan temp exceeding target by >10°C
8. **Pan Detection**: Impedance-based detection with confidence threshold
9. **Power-board bias read-back (B13 H2)**: BIAS_GOOD on J4.1 low whenever PERMIT is
   low, high 2 ms after each start's RUN_EN rise (before the pads are released), high
   while PERMIT stays up; see "BIAS_GOOD read-back" (inert until the controller routes
   J4.1 to GPIO35)

## Configuration

Tunable parameters are declared in `firmware/config.yaml` and rendered into
`firmware/config.h` by `firmware/tools/gen_config.py`. See the manifest for
current values.

## API Reference

### Core Functions

```c
void state_machine_init(void);           // Initialize/reset state machine
void state_machine_update(void);         // Call from main loop (10-100Hz)
system_state_t state_machine_get_state(void);  // Get current state
fault_code_t state_machine_get_fault(void);    // Get active fault code
```

### User Control

```c
void state_machine_set_target_temp(float temp_celsius);  // Set target (50-250°C)
void state_machine_set_timer(bool enabled, uint32_t time_ms);  // Cooking timer
```

### Debug/Test

```c
const char* state_machine_get_state_string(system_state_t state);
const char* state_machine_get_fault_string(fault_code_t code);
void state_machine_force_state(system_state_t new_state);  // Testing only
```

## Contributing

1. All state machine changes require corresponding test updates
2. Run full test suite before committing: `ctest --output-on-failure`
3. Follow existing code style (K&R braces, 4-space indent)
4. Update this README for any API changes
