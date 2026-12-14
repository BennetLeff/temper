# RFQ 03 UI driver and inhibited diagnostic

**December 14, 2026 · engineering trial only.** The separate root `hardware/CURRENT.tsv` identifies stage15b, board SHA-256 `9a9c43c63f63d383c89b9dc1d4d03a34d4390cfa1c26bbe802d71e169c6ddf94`. No power board is part of this test. [The order record](README.md) identifies the low-voltage boards and the exact quote.

## What the firmware now does

**Protect sensor traffic at the pins.** In the previous U24 trial, three silently lost writes could leave either GP3 or GP7 low. On UI-K3 the U9 and U10 gates pass a low request only when *both* J7 chip selects are high. This means a readback after an ordinary write would itself risk reselecting the sensor as the expander releases the data line.

The [ESP32 transport](../../firmware/main/platform/ui_esp32.c) now controls GPIO47 and GPIO48 directly. Between expander transactions it parks CS_OLED# low and CS_EXP# high with no clocks. To transfer to the expander, assert its select before raising the OLED select. Reverse the sequence after the last clock. The overlap lasts at least one programmed microsecond and carries no clocks. During a sensor request the [transaction code](../../firmware/components/platform/ui_qual.c) checks direction and the requested latch value behind that mask. Only the sensor frame then exposes the request. After 16 or 32 clocks it masks again before attempting release. Three idle writes and an idle readback must succeed before normal work resumes. A reported chip-select GPIO failure stops further SPI clocks until reset. A failed SPI operation enters recovery if idle cannot be confirmed.

This changes the waveform on two existing nets. Verify at the devices. The software cannot confirm a pin level, detect every corrupt read, cover independent stuck lines or control either select before initialization during a CPU-only reset. Check that an OLED select pulse with no clocks does not disturb the physical module. No link may be treated as proven from a successful SPI call.

**Latch a sampled Stop.** A low Stop bit from a successful GPIO read immediately disarms Start and latches a request, even if the follow-up configuration reads fail. The released level requires 15 trusted high polls. A delayed control read still sees the latched request. When IDLE polls only Start, an accepted new press after confirmed release retires the request. The tradeoff is possible nuisance stops. A pulse entirely between samples can still escape detection.

**Treat each button independently.** Changes on any of the other seven inputs can no longer restart a switch's debounce. A missed sample breaks pending runs. The confirmed Stop state survives. Initial high defaults do not count toward a release. Start consumes the release, and a competing Stop, Back, knob push, invalid poll or IDLE entry disarms it. Expander polarity is checked at each poll. An inverted input triggers a Stop request and reconfiguration.

**Reserve sensor passes.** The display retries incomplete initialization, addressing and redraws. No display work is scheduled on a knob or temperature poll. The payload cap fell from 512 to 128 bytes, or 128 µs of wire time at the requested 8 MHz. A full 8,192-byte frame takes at least 64 eligible payload passes, plus addressing. A busy bus can slow the display. Neither the requested 1 ms poll period nor a measured worst-case Stop latency follows from the host simulation.

**Keep full timestamps for long outages.** The saved TMP122 patch is integrated with all readers. The UI link now also uses 64-bit boot milliseconds. An outage spanning a complete 32-bit cycle cannot make a stale reading or control input fresh. The displayed Hall sample age saturates at the 32-bit reporting limit. Short display deadlines still use modular differences. The existing 3,500 ms TMP122 limit and thermal fallback are unchanged.

**Age the evidence on read.** Compute Hall age and the link deadline when the consumer reads them. A stalled producer cannot keep old inputs and knob seating valid. A link gap resets seating acquisition. A capture from the test double paused 101 ms and reported 5 → 106 ms. Link, raw input validity and seating all dropped. A full 32-bit interval also invalidated the stale evidence and saturated its age.

**End the request before a message.** In the [state machine](../../firmware/main/state_machine.c), entering a delay for NO PAN or COMPLETE withdraws the request before the display call. A transition cancels the pending message transition. The [state handlers](../../firmware/main/state_handlers.c) check interlocks and Stop before normal preheat and heating progression. The timer API now accounts from the setter, including replacement between updates, and handles clock zero as a valid tick. This assumes successive updates less than one 32-bit clock period apart. The timer setter was exercised directly in tests. No application caller was identified.

**Separate feedback periods.** The [U47 readback tests](pairing/README.md#firmware-regression) reproduce U41 timing failures against the archived implementation. The revised monitor records an intervening gate edge even when two consecutive polls see the same PERMIT level. It measures the existing 20 ms threshold in microseconds and discards stale running evidence across long gaps. The [U41 image hashes](u41/images.sha256) are historical. The UI v2 startup string is shared by both builds.

## Verification and reproduction

The original worktrees and their uncommitted inputs remain in place. Run from the integration checkout. The host tests exercise the branch on its own. The second command rebuilds the actual RFQ 03 diagnostic with the Mac worktrees, including the R6 freshness fix, R7 and R8 changes and diagnostic status-age correction. It applies this branch's complete firmware diff once. Do not stack `next-rfq03/ui-combined.patch` or the separate TMP122 patch on top.

```sh
cmake -S firmware/test -B /tmp/temper-ui-build
cmake --build /tmp/temper-ui-build -j4
ctest --test-dir /tmp/temper-ui-build --output-on-failure
RFQ03_SANITIZE=1 sh docs/rfq03/verify-ui.sh /Users/bennet/Desktop/temper
```

For the target replay, activate ESP-IDF 5.3.6 with Python 3.12 and Xtensa esp-13.2.0_20250707, then append `--images` to the last command. The script checks the [input pins](inputs.sha256), [branch files](firmware.sha256), [integrated files](integrated.sha256), build mode, linked symbols, and [four output hashes](images.sha256). The branch alone lacks the local R8 preparation. Only the combined build was checked as the R8 diagnostic. The trial adds the startup log marker **RFQ03 UI v2 INHIBITED**. Use full hashes for identity.

| Scope | Observed result |
|---|---|
| Previous evidence | Both original review scripts passed. Their printed violations reproduce intentionally broken historical controls. |
| U30 fault controls | The [historical tree](u30/integrated.sha256) with the new tests reproduces [eight state failures, three C1 failures, missed Stops and frozen Hall age](u30/expected.txt). Use the full history of this branch to re-create that control. |
| Integrated host run | All 46 CTest targets passed both normally and with AddressSanitizer and UndefinedBehaviorSanitizer. The suites include 103 state tests, 40 C1 tests, 43 platform checks and 40 binding checks. The R8 mode check refused BENCH and COMMISSIONED. |
| [Actual driver with host doubles](../../firmware/test/test_ui_transport.c) | 2,400 lost release writes in eight 300-loss bursts, bad readback, dropped select, failed frame, 132 setup interruptions and 30 reported select errors. The model counted sensor edges and clocks, including between transactions. |
| [Inputs](../../firmware/test/test_platform_logic.c) | All 21 combinations of three buttons with seven independent noise sources, including the release direction. Confirmed behavior across a 32-bit time boundary and a full missing cycle. |
| Stop samples | Five knob polling phases × 21 consumption delays gave zero missed samples in 105 cases. U30 missed all 105. |
| Message timing and events | The NO PAN and COMPLETE message tests now see zero request. Three injected faults at each of three message ages remain latched past the original deadline. Stop won over pan and temperature handoffs. The simultaneous overtemperature case entered FAULT. |
| Display and controls together | All 37 initialization, five window and 64 payload injection points recovered. Persistent display failure still allowed Stop, link loss, recovery, held Start refusal and polarity reset. |
| Target | Two independent INHIBITED builds matched byte for byte. No image installed. |

The host model advances one task iteration at a time. The Stop sweep varies the phase of the low sample relative to the knob poll. The 132 cases assume complete bytes take effect and an in-frame expander reset discards the remaining bits. This is a digital stress test. It does not model jitter, edge slew, supply ramps, partial-bit behavior or analog contention.

## Saved logic traces

[ui_trace.rs](ui_trace.rs) reads a complete, contiguous CSV of digital changes in the following exact column order. The first field is strictly increasing integer nanoseconds. All five other fields are 0 or 1. Use actual active-low sensor selects downstream of the gates, not the GP requests. Each row gives the state immediately after a change, coalescing simultaneous edges. Trim the trace at parked boundaries and include normal clocked activity from all four devices.

```csv
ns,sck,exp_n,oled_n,tmag_n,tmp_n
0,0,1,0,1,1
```

```sh
rustc --edition=2021 -Dwarnings --test docs/rfq03/ui_trace.rs -o /tmp/temper-trace-tests
/tmp/temper-trace-tests
rustc --edition=2021 -Dwarnings docs/rfq03/ui_trace.rs -o /tmp/temper-trace
/tmp/temper-trace capture.csv
```

The checker requires a clock-free interval with both selects low for at least 1,000 ns on each expander entry and return. Tests reject a missing interval and a 999 ns interval in each direction. An unchanged sample inside a valid interval preserves its start time. This screen rejects simultaneous sensor selects, clocks during overlap, ambiguous high-clock transitions, incorrect counts, short holds, short sensor setup and incomplete captures. It checks 24 or 32 expander clocks, 32 Hall clocks, 16 temperature clocks and up to 1,024 OLED clocks in complete bytes. The minimum rising-edge intervals are 200, 400, 400 and 125 ns respectively. The sensor setup and hold comparison is 1 µs, and the expander post-clock hold is 600 ns. These are project screening values. The actual sensor setting is 1 MHz. Inspect sample-rate uncertainty, analog signal quality and actual frequencies independently. A trace with a timing ambiguity needs investigation. The checker cannot prove the absence of pulses between samples or establish a Stop response limit.

Record actual button contact, firmware recognition and Stop response times separately, including display retries, heavy sensor traffic, restart, unplug and recovery. Keep captures, instrument settings, serial numbers and the full image hash together. Outstanding tests require a separately approved isolated fixture. There is no hardware release.

**Reference material** includes the local UI-K3 decisions U20–U23, the [Microchip MCP23S08 data sheet](https://ww1.microchip.com/downloads/en/DeviceDoc/MCP23008-MCP23S08-Data-Sheet-20001919F.pdf), the [SSD1322 serial interface](https://newhavendisplay.com/content/app_notes/SSD1322.pdf) and the [ESP-IDF 5.3.6 SPI master interface](https://docs.espressif.com/projects/esp-idf/en/v5.3.6/esp32s3/api-reference/peripherals/spi_master.html).
