/**
 * @file diag_console.h
 * @brief Bench bring-up console "diag ..." (ESP-IDF glue; parser, gate and overrides: diag_cmd.h).
 *
 * Task ownership (main.c):
 *  - monitor task: diag_console_line() (from rtd_cal_console_poll(), the only STDIN_FILENO reader),
 *    diag_console_tick(), diag_console_blower_override() (from thermal_blower_tick()),
 *    diag_console_facefan_drive(). Every override, the I2C probes and the status dump run there, in the
 *    task that already owns the blower, the face fan, the expander keeper and the food-probe hold.
 *  - control task: diag_console_control_tick() publishes the pan RTD sample (rtd_service is the control
 *    task's) under a lock for the status dump.
 *  - UI board: read through platform_ui_diag() (a copy under ui_esp32.c's s_mux); no SPI3 transfer here.
 */
#ifndef DIAG_CONSOLE_H
#define DIAG_CONSOLE_H

#include <stdbool.h>
#include <stdint.h>

#include "sdkconfig.h"
#include "blower_aux.h"
#include "../components/control/thermal_mgmt.h"
#include "../components/control/board_watch.h"

/* The image's name in app_main()'s first lines. */
#if CONFIG_TEMPER_BENCH_EDGE
#define BOOT_TITLE "  BENCH-EDGE: single hard pulses, NOT the cooker's program"
#else
#define BOOT_TITLE "  Induction Cooker Firmware"
#endif

/* One console line (NUL-terminated, no line ending). overflow: the line was longer than the reader's
 * buffer. Returns true if it was a diag line (handled here), false to hand it to the next parser. */
bool diag_console_line(const char *line, bool overflow);
/* Monitor task, first thing every tick: ends overrides whose gate or time ran out, logs live fan data. */
void diag_console_tick(void);
/* Control task, after rtd_service_control_tick(). */
void diag_console_control_tick(void);
bool bench_pwm_qualified(void);
bool bench_application_permit(void);
void bench_control_tick(void);

/* At the point of use, cancel both fan overrides on any mandatory cooling request. */
bool diag_console_blower_override(bool *on, bool demand, bool fault, float sink, float coil);
/* Face fan drive for ctrl_board_face_fan_service(): the override's, else EMC2301_DRIVE_FULL. *changed is
 * set (and the flag consumed) when an override started or ended since the last call, so the caller can
 * apply it now instead of at the next 1 s service. */
uint8_t diag_console_facefan_drive(bool *changed);

/* L3 blower state as thermal_blower_tick() last applied it (monitor task). */
typedef struct {
    bool valid;            /* a tick has run */
    bool on;               /* applied: false = FAN_OFF */
    bool write_ok;
    float rpm;             /* NaN until the first tach window */
    uint16_t tach_count;
    bool tach_ok;
    blower_diag_t diag;
    uint8_t power_cap_pct;
    bool stalled;
    bool full_speed_floor; /* state machine's fan_set_speed(FAN_SPEED_MAX) */
    bool override;         /* a diag override was applied this tick */
    float sink_c, coil_c;
} diag_blower_snap_t;
void thermal_board_watch_snapshot(board_watch_out_t *out); /* thermal_io.c */
void thermal_blower_snapshot(diag_blower_snap_t *out); /* thermal_io.c */

#endif
