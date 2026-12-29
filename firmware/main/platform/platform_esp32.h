#ifndef TEMPER_PLATFORM_ESP32_H
#define TEMPER_PLATFORM_ESP32_H
/*
 * ESP32-S3 platform layer for the integrated SELV controller (zapote/controller): the production
 * implementations of the platform functions state_machine.c / state_handlers.c declare extern
 * (host doubles: firmware/test/state_machine_stubs.c). ESP-IDF only. Decisions live in
 * components/platform/platform_logic.c (host-tested); see firmware/build-evidence/esp-idf/PLATFORM.md.
 *
 *   platform_esp32.c : time, peripherals_*, sensors (RTD, DC bus current), blower request, NVS
 *                      fault log, POST self-tests.
 *   ui_esp32.c       : UI board Rev 2 on J7 / SPI3 (DECISIONS C26, ui-board U19-U25): SSD1322 OLED,
 *                      MCP23S08 buttons and buzzer, TMAG5170 magnetic knob, TMP122 fascia
 *                      temperature; led_set_pattern.
 */
#include <stdbool.h>
#include <stdint.h>

#include "knob.h"
#include "rtd_food.h"

/* Blower full-speed floor requested by the state machine (fan_set_speed(FAN_SPEED_MAX)), read by
 * thermal_blower_tick() (thermal_io.c) and applied on top of the fan law (never below it). */
bool platform_fan_full_speed_requested(void);

/* UI board (ui_esp32.c). platform_ui_init(): SPI3 devices, MCP23S08 configuration and presence
 * check, SSD1322 init, UI I/O task; idempotent. platform_ui_present(): the MCP23S08 answered its
 * last configuration read-back. */
bool platform_ui_init(void);
bool platform_ui_present(void);
/* Fascia temperature from the TMP122 (U10, 1 Hz): false and NaN with no reading younger than
 * TMP122_STALE_MS. A derate must use platform_ui_fascia_derate_temp_c(), which fails closed (hot). */
bool platform_ui_fascia_temperature(float *temp_c);
float platform_ui_fascia_derate_temp_c(void);
/* Food probe on panel R2 (U11): state, and the temperature while it is RTD_FOOD_OK. read_food_probe() is the one for control. */
rtd_food_state_t platform_ui_food_state(float *t_c);
/* The probe stands in stirred ice water now: store its error for this board and probe; false: forget it. */
void platform_ui_food_ice(bool set);
/* Magnetic knob (U25): seated / acquiring / absent, and pushed. */
knob_state_t platform_ui_knob_state(bool *pushed);

/* Bench console (main/diag_console.c): a copy of the UI I/O task's view, taken under its lock; no SPI3
 * transfer happens in the caller. */
typedef struct {
    bool present;
    bool raw_ok;            /* the last MCP23S08 GPIO read succeeded */
    uint8_t raw_inputs;     /* MCP23S08 GPIO as last read (0 = pressed for START/STOP/BACK) */
    uint8_t inputs;         /* debounced, 0xFF with no board */
    bool tmag_ready;
    bool tmag_have_set;     /* an accepted set since boot */
    float x_mt, y_mt, z_mt; /* last accepted set */
    uint8_t set_count;      /* its SET_COUNT */
    uint32_t set_age_ms;
    uint32_t tmag_n_init, tmag_n_sets, tmag_n_bad, tmag_n_retry;
    int tmag_last_err;      /* tmag5170_err_t */
    knob_state_t knob;
    bool pushed;
    int16_t enc_steps;      /* pending, not yet consumed by the state machine */
    bool fascia_have;       /* a TMP122 reading exists */
    bool fascia_valid;      /* younger than TMP122_STALE_MS */
    float fascia_c;
    uint32_t fascia_n_ok, fascia_n_fail;
    uint32_t exp_resets;    /* ui_exp_watch RESET verdicts (MCP23S08 lost its configuration) */
    bool test_screen;       /* the bring-up test screen is up */
} platform_ui_diag_t;
bool platform_ui_diag(platform_ui_diag_t *out);
/* Bring-up test screen ("DIAG UI OK", board rev, live buttons and knob) for duration_ms, then the normal
 * display again; 0 takes it down now. The UI I/O task also ends it on its own after duration_ms. */
void platform_ui_diag_screen(uint32_t duration_ms);

#endif
