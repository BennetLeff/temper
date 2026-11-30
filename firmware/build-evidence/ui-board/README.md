# UI board firmware changes (zapote/ui-board DECISIONS U1-U18, branch controller-layout)

> **Superseded in part by UI board Rev 2** (DECISIONS U19-U25): GP3-GP5 are now the TMAG5170 select, its ALERT and a
> spare; OLAT idle 0x88, IODIR 0x37; the TMAG5170 and TMP122 drivers exist. See `build-evidence/esp-idf/PLATFORM.md`
> (UI board section) and `test/mutants_ui_rev2.py`. Rows 4 and the IODIR value in row 6 below describe Rev 1.

Base: integration 93276ac80, branch fw/ui-board. Unchanged: `components/power/`. TMP122 driver and encoder handling are
deliberately not added (design lead: the encoder/buttons are being replaced, GP3-GP5 are pending the knob-sensor
redesign; see the comment in `ui_board_map.h`).

| # | Item | Source | Code | Tests (`test/test_platform_logic.c` unless noted) |
|---|------|--------|------|------|
| 1 | Expander (and TMP122) SPI at <= 5 MHz, OLED 8 MHz, separate constants | U13, U14.5 | `main/platform/ui_board_map.h:55-56` (`UI_OLED_SPI_CLOCK_HZ`, `UI_EXP_SPI_CLOCK_HZ`, derivation in the comment above); used in `main/platform/ui_esp32.c:278,281` | `test_ui_spi_clocks` |
| 2 | Debounce 15 polls (APEM bounce 10 ms) | U8, U14.1 | `ui_board_map.h:62` `UI_DEBOUNCE_POLLS 15u`; used `ui_esp32.c:210` | `test_ui_debounce_covers_contact_bounce` |
| 3 | >= 30 ms after UI power-up before the first OLED write | U12, U14.3 | `ui_board_map.h:70` `UI_OLED_POWERUP_WAIT_MS`; initial: `ui_esp32.c:296` (time since boot as lower bound, rail is up from controller power-on); re-acquire: `ui_esp32.c:162-190` (`oled_pending` gates init and frames); helper `platform_ui_powerup_wait_remaining_ms` in `components/platform/platform_logic.c` | `test_ui_oled_powerup_wait` |
| 4 | GP7 = TMP122 CS#: deselected output | U6, U10, U14.4 | `ui_board_map.h:39-47` (`UI_BIT_TMP_CS`, `UI_EXP_OLAT_IDLE` 0x80, `UI_EXP_IODIR` 0x3F, GPPU without bit 7); `ui_esp32.c:82-86` writes OLAT=0x80 before IODIR and reads OLAT back as part of presence; every buzzer write keeps bit 7 high (`ui_esp32.c` OLAT write). Reset default: pin is an input, the board's R17 10 k holds CS# high until the configure sequence, which never drives it low. | `test_ui_gp7_deselected_output` |
| 5 | RESET -> back naming (GP0 select/start, GP1 stop, GP2 back); fault reset stays on this button | U6 | `ui_board_map.h:29-31` `UI_BIT_BTN_BACK`; `main/state_machine.h:141-151` `BUTTON_BACK` (was `BUTTON_RESET`, documented); `main/state_handlers.c:693,750` (FAULT states, behaviour unchanged); `ui_esp32.c:413`; host doubles/tests renamed (`button_back_pressed`, generator `test/gen_transition_table.py`, regenerated file matches) | `test_ui_button_bits`; existing fault-reset tests in `test_state_machine.c`, `test_integration.c`, `test_transition_table_generated.c` use `BUTTON_BACK` |
| 6 | UI unreadable > 100 ms => stop | U14.2, U15 | Each 1 ms poll reads GPIO and IODIR read-back (`ui_esp32.c:200-215`); `platform_ui_link_poll` (`platform_logic.c:313`) latches STOP when no valid read for MORE than `UI_LOST_STOP_MS` (`ui_board_map.h:67`); `button_is_pressed(BUTTON_STOP)` returns true via `platform_ui_link_take_stop` (`platform_logic.c:334`, `ui_esp32.c:407`) so the existing STOP path runs (HEATING -> COOLDOWN, power 0); latch is reported at least once, cleared only after the link is valid again; no auto-restart because only STOP is asserted. Replaces the 1 s presence check as stop criterion (presence period now only re-acquires). Chosen over a new fault: U15 says "UI lost = stop"; a safe idle needs no fault-list/transition-table/SIL change (generators `--check` and all pytest suites green). | `test_ui_lost_50ms_does_not_stop`, `test_ui_lost_exactly_100ms_does_not_stop_101_does`, `test_ui_lost_over_100ms_stops_and_recovery_does_not_restart`, `test_ui_lost_short_outage_between_samples_still_reported`, `test_ui_lost_clock_wrap`; `test_sm_ui_lost_stop_ends_heating_and_does_not_restart` (`test/test_state_machine.c`) |

## Results
- Host: `ctest-summary.txt` (this directory): 29/29 pass (`platform_logic_tests` now 27 cases, `state_machine_tests` 76).
- Pytest: `test_codegen_tools.py` 20, `test_sil_coverage.py`, `test_mutation_sweep.py` 13 pass; `gen_transition_table.py --check` validates 34 rows.
- Strict `idf.py build` (ESP-IDF v5.3.6, `build-evidence/esp-idf/build.sh`): exit 0, `induction_cooker.bin` 410448 bytes (was 410000). Evidence files in `../esp-idf/` refreshed by the same script.
- Not verified on hardware: ESP32 input delay (U13 [UNVERIFIED]); the real UI-lost path in `ui_esp32.c` is ESP-only (compiled, not run); its decision logic is the host-tested `platform_ui_link_*`.
