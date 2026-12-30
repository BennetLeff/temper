# C53 controller checks for native-21 s57

[Mac status logger and J11 adapter](../../tools/home-lab/README.md) · use only on the isolated controller.

**HOLD for energized power-stage work.** This supplement covers the isolated
controller only. It supersedes the stage 55 procedure for this pairing.

| Hardware | Routed PCB SHA-256 |
|---|---|
| Controller C53 | 5ed55782a28631ff10f23f5fa0d06f6706ad128939a9c447940dc30afedf9de7 |
| Power stage s57 | 609c901d49151b26596b3a9f9eb6ba9d0b2f416e20076969d5b949a664dcac19 |

Keep the power board disconnected. Record board IDs, fitted parts, harness
continuity, firmware revision and configuration, instruments and scope captures.
The old stage 55 table and the pre-silk scorecard cannot establish s57 limits.

## Controller-only first inspection

1. Follow controller ORDER §6. With J10 unplugged, verify J13 polarity before
   connection. J13.1 takes +15 V. Limit first inspection to 0.3 A. Stop on a
   current-limit event, wrong rail or unexpected heating. The historical 1 A
   setup is for a separately qualified functional fixture after inspection.
   J4.1 is a logic input for BIAS_GOOD. Never apply 15 V there.
2. Use the hardware binding in INHIBITED mode. Confirm all four PWM pads and
   RUN_EN stay low through reset, ROM, peripheral setup and fault handling.
   Leave J4.10 open for the initial negative test. BUS_FAULT must read high
   and PERMIT low. A missing sensor or an unverified PWM POST can leave a
   diagnostic fault. Use the USB console for diagnostic status and UI checks.
   This build offers no interlock reset or start.
3. For standalone input checks use the C53 fixture values in ORDER §6.
   J1 and J2 take the test loads below. J3 uses a four-wire PT100
   or a four-wire 100 Ω reference. The pre-mortem PT1000 suggestion is wrong.
   Check all other fitted thermal sensors and fresh comparator, rail, latch,
   supervisor, fan supply and tach feedback. Keep all simulated signals on
   the isolated controller fixture. Remove stand-ins before any board pairing.
4. Confirm WDI edges require completed control and monitor passes and a fresh,
   healthy pan conversion. Test loss of each source separately and capture
   SUP_RUN_OK at P14. Require U21 to be MAX823SEUK+T or TPS3823A-33DBVR, never TPS3823-33. Each two
   qualifying WDI toggles give one falling edge. Measure the interval between
   falling edges, including startup and stalls. The minimum timeout is 0.9 s.
   Measure timeout from the last falling edge (0.9–2.5 s) and record the
   separate RESET delay (120–300 ms). A low P14 alone cannot identify why
   RESET asserted. See the [TI datasheet](https://www.ti.com/lit/ds/symlink/tps3823.pdf).
   A latch reset may clear P10 while GPIO36 PERMIT remains low.
   Final permission requires both a healthy latch and RUN_EN.
5. Verify the ADC1 common 12 dB setting and 10-slot stream on hardware. At
   80 kS/s the nominal CT_MON and VBUS rates are each 24 kS/s. Measure actual
   frame gaps, clipping, calibration, noise and trip accuracy before accepting
   thresholds. Scope both sides of the driver separately when authorized.
   Pad capture alone cannot qualify dead time at the switches.

## Isolated controller temperature checks

J1 uses a Semitec 104GT-2 coil sensor. J2 uses a Vishay NTCALUG01A104GA
heatsink sensor. Both are 100 kΩ at 25 °C. These are calculated firmware
indications at 3.304 V with nominal resistors. No board has been measured here.

| Load across each input | J1 coil | J2 heatsink | Purpose |
|---|---|---|---|
| 33.0 kΩ ±1% | 50.1 °C | 51.0 °C | Moderate fixture point for controller diagnostics |
| 10 kΩ | 82.2 °C | 83.5 °C | Warm comparator check only. J2 exceeds the 70 °C recovery threshold |
| 100 kΩ | 25 °C | 25 °C | Room-temperature point |

On R8-VIA both inputs have the same 1 kΩ / 5.9 kΩ divider, with a 16.5 kΩ pull-up at J1 and 30 kΩ at J2. The firmware
uses those values since 2026-12-22; `hardware/cooker-set/analog.py` checks them against the board. A room-temperature coil
now reads normally. **On controller R2 the program reads both through U15, by ratio:** the limits are then −3 °C (coil) and −13 °C (heatsink) at worst (`controller-r8via/beads.txt`). What follows is for the processor's own inputs alone, as on R1. Below about 8 °C (coil) or −4 °C (heatsink) a reading is reported as `cold/open`, because it cannot be told
from a disconnected wire, and the self-test refuses to start. Those are nominal: with the highest rail and a +50 mV ADC error the coil limit
rises to roughly 17 to 22 °C, so a cold kitchen could stop a worst-case unit from starting. Never use fixture loads in place of real sensors on a
paired system.

The [four-snapshot check](../../tools/home-lab/README.md#check-the-sensor-wiring-with-three-resistors)
compares the raw and decoded comparator feedback for known loads. P13 combines
the hot and open indications. A cold or open ADC reading cannot prove either
sensor continuity or recovery. A failed conversion, low rail code, full-scale
code converted below the channel limit, or mixed in-range and high samples
invalidates that channel for the frame. A stable high frame retains the
cold/open indication. POST requires both J1 and J2 inside their conversion
ranges.

## Qualification records under hold

- Keep `TEMPER_POWER_TANK_CEILING_DA` at **175** (17.5 A). The s57 H bank
  limits configuration to 240 (24 A). The old 26 A and 28 A steps are
  invalid. No setting authorizes powered operation.
- Leave `TEMPER_POWER_VBUS_ERROR_BOUND_UV` at **0** (unknown) and
  `TEMPER_POWER_VBUS_TRIPS_VERIFIED` off. Both inhibit reset and RUN_EN,
  even if the general calibration flag is set. INHIBITED always blocks both.
  BENCH can still evaluate pad timing with RUN_EN low on a reviewed fixture.
- The [ESP32-S3 datasheet, table 5-6](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf#page=66)
  lists ±50 mV DC error at ATTEN3. At 4.167 mV per bus volt that corresponds
  to about ±12 V before accounting for the receiver. D-11 allows ±5 V at zero.
  A raw reading in range cannot establish accuracy.
- The one exception is the current-limited, no-mains work in [BENCH-S57.md](BENCH-S57.md) E and F: the record comes from its
  step D1, the qualified reviewer agrees to the numbers first, and both settings go back to 0 / off afterwards.
- For anything else a qualified lab must record the worst residual after calibration across
  the working range, temperature, drift and reference uncertainty, expressed
  as ADC input µV before gain trim. Round the measured bound up. The largest
  accepted value at unity is 20,835 µV. Divide this limit by any gain above
  unity. A smaller gain gives no extra allowance. Zero gain setting means
  unity. Explicit trims must be 0.90–1.10. These limits are firmware checks,
  never substitute measurement values.
- Verify the independent raw thresholds below 100 mV and at or above 1210 mV
  before digital trims, loaded D-11 accuracy within ±6%, and actual trip
  behavior on the fitted assembly. Firmware checks individual VBUS samples
  before averaging. It retains excursions until acquisition and carries an
  invalid sample through the next control check. Verify capture timing and
  transient response physically. Reset both records on any change to the
  assembly, trims, acquisition pattern or analog path. Firmware cannot verify
  the provenance of a manually entered record.

## BENCH interface under hold

The native-21 power binding owns frequency control. The legacy PLL is excluded
from these builds. Check the two binaries with `bash tools/home-lab/verify-images.sh`
in an ESP-IDF 5.3.6 environment. The script only builds and inspects images.

BENCH stops at **80 °C heatsink or 145 °C coil**. The original 95 °C and
165 °C limits remain in the general protection logic. The earlier limits buy
room for static errors. They do not establish the true temperature or shutdown
time. An expired cooling proof (over 200 ms), an old tach window, a bad sensor
or a cold/open flag blocks permission. Changes in those conditions during a
session withdraw permission. Record timing under injected failures before use.

Only a separately reviewed, isolated fixture may exercise BENCH. The console
accepts exact lines. Qualification measures the pads with RUN_EN low. Reset
and timed starts require IDLE, POST, fresh ADC data, healthy inputs, VBUS
qualification and proven blower operation.
A reset never starts PWM. Each start needs a fresh explicit request.

| Input | Intended behavior |
|---|---|
| `bench qualify CONFIRM` | Measure pad timing in INIT or IDLE and restore low outputs |
| `bench count CONFIRM` | The same measurement 30,000 times, 100 a second, RUN_EN low; ends at the first that fails, which locks like any other fault |
| `bench reset CONFIRM` | Request one interlock reset with the gate low |
| `bench start 200 CONFIRM` or `bench start 2000 CONFIRM` | Request a bounded session in milliseconds including the gate-rise check |
| `bench stop` | Remove permission and cancel the session |

With the power board joined, every start of the controller, in the INHIBITED image too, closes relay K2 by itself after 3.3 s. Bring the 24 V supply's
input up only after that click: [BENCH-S57.md](BENCH-S57.md), "Rule P".

A stop, expiry or failed control request clears qualification. The independent
cutoff runs on the ESP timer task. It shares the MCU and requires measured
latency and fault-injection tests. It cannot replace a hardware cutoff.

## Remaining holds

The fitted board cannot use historical steps 2–3. [BENCH-S57.md](BENCH-S57.md) is the replacement for low-voltage work. It
has not been run on hardware. [MAINS-S57.md](MAINS-S57.md) covers first mains on the bench cooker with controller R8-VIA, under the same hold.
The COMMISSIONED path has no approved automatic reset or start. Host tests and
target builds provide no hardware evidence.
