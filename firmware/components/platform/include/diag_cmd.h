#ifndef TEMPER_DIAG_CMD_H
#define TEMPER_DIAG_CMD_H
/*
 * Bench bring-up console, pure part ("diag ..." lines; ESP-IDF glue: main/diag_console.c), host-tested by
 * firmware/test/test_diag_cmd.c and fault-injected by firmware/test/mutants_diag_cmd.py.
 *
 * The line reader is rtd_cal_console.c's (the only STDIN_FILENO reader): a line that diag_cmd_parse() says
 * is not a diag line (DIAG_CMD_NONE) goes on to rtd_cal_parse() unchanged.
 *
 * Commands (one per line, tokens separated by spaces or tabs, lower case):
 *     diag help | diag status | diag power | diag i2c | diag i2c scan | diag ui | diag ui test
 *     diag blower <0..100|auto> | diag facefan <0..100|auto>
 *
 * Bench gate (diag_gate): every command that drives an actuator or the I2C bus beyond the normal polls
 * (i2c, i2c scan, ui test, blower <pct>, facefan <pct>) is refused unless RUN_EN provably reads low
 * (ctrl_board_run_en_low()) AND the state machine is in IDLE, FAULT or RUNAWAY_FAULT. Any other state,
 * including one this file does not know, is refused. "auto" (release) is never refused.
 *
 * Overrides (diag_ovr_t): blower, face fan and the UI test screen. One is checked on every monitor tick and
 * at every point of use (diag_ovr_check): it ends at once when the gate fails or its time limit
 * (DIAG_OVR_TIMEOUT_MS for the fans, DIAG_UI_TEST_MS for the test screen) has run out. Nothing here sets a
 * state, asserts RUN_EN or touches an interlock.
 */
#include <stdbool.h>
#include <stdint.h>
#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#endif

#include "state_machine.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Separate, exact commands. Only the BENCH image connects them to the power path. */
typedef enum { BENCH_NONE, BENCH_QUALIFY, BENCH_RESET, BENCH_STOP, BENCH_200MS, BENCH_2S, BENCH_COUNT, BENCH_COUNT_NIGHT,
               BENCH_EDGE /* never from bench_parse(): image "bench-edge", edge_parse() */ } bench_cmd_t;
bench_cmd_t bench_parse(const char *line, bool overflow);

/* The fan tach can report its previous window for several monitor ticks.
 * Require a new full-drive window after every fault or monitoring gap. */
#define BENCH_COOLING_MAX_AGE_MS 200u
typedef struct {
    uint32_t since, last_tick, window;
    bool tracking, proven;
} bench_cooling_t;
bool bench_cooling_update(bench_cooling_t *, uint32_t now_ms, uint32_t window_start_ms,
                          bool drive_healthy, bool speed_ok);

#define DIAG_BOARD_REV      "C53"
#define DIAG_PCT_MAX        100u
#define DIAG_OVR_TIMEOUT_MS 60000u /* bench timeout of a fan override */
#define DIAG_UI_TEST_MS     3000u  /* UI test screen, then the normal display */
#define DIAG_UI_TEST_BEEP_MS 100u
#define DIAG_I2C_TIMEOUT_MS 10     /* per probe; i2c_master_probe() at 100 kHz */
#define DIAG_I2C_SCAN_FIRST 0x08u
#define DIAG_I2C_SCAN_LAST  0x77u

typedef enum {
    DIAG_CMD_NONE = 0, /* not a diag line: hand it to the next parser */
    DIAG_CMD_INVALID,  /* a diag line that does not parse: print the usage */
    DIAG_CMD_HELP,
    DIAG_CMD_STATUS,
    DIAG_CMD_POWER, /* read-only: bus, tank current, interlock levels, latched binding fault */
    DIAG_CMD_I2C,
    DIAG_CMD_I2C_SCAN,
    DIAG_CMD_UI,
    DIAG_CMD_UI_TEST,
    DIAG_CMD_FOOD_ICE,   /* the food probe stands in stirred ice water: store its error */
    DIAG_CMD_FOOD_CLEAR,
    DIAG_CMD_BLOWER,
    DIAG_CMD_FACEFAN,
    DIAG_CMD_STAGE,          /* read-only: K2 and the stored verdict on the power stage */
    DIAG_CMD_STAGE_REPAIRED, /* gated: stores "sound". Counts from the next restart; drives nothing */
} diag_cmd_kind_t;

typedef struct {
    diag_cmd_kind_t kind;
    bool release; /* blower / facefan "auto" */
    bool replaced; /* stage repaired: with the second word, needed after a recorded POWER STAGE FAILED */
    uint8_t pct;  /* blower / facefan 0..100 (release: 0) */
} diag_cmd_t;

/* NULL or a line whose first token is not exactly "diag" -> NONE. out may be NULL. */
diag_cmd_kind_t diag_cmd_parse(const char *line, diag_cmd_t *out);
const char *diag_cmd_usage(void);
/* True for the commands the bench gate applies to (a release is not one). */
bool diag_cmd_gated(const diag_cmd_t *c);

/* ---------------------------------------------------------------- bench gate */
typedef enum {
    DIAG_GATE_OK = 0,
    DIAG_GATE_RUN_EN, /* RUN_EN not provably low */
    DIAG_GATE_STATE,  /* state machine not in IDLE / FAULT / RUNAWAY_FAULT */
} diag_gate_t;

bool diag_state_non_heating(system_state_t s);
diag_gate_t diag_gate(bool run_en_low, system_state_t s);
const char *diag_gate_name(diag_gate_t g);

/* ---------------------------------------------------------------- self-expiring override */
typedef struct {
    bool active;
    uint8_t pct;
    uint32_t since_ms;
    uint32_t limit_ms;
} diag_ovr_t;

typedef enum {
    DIAG_OVR_IDLE = 0,    /* no override */
    DIAG_OVR_HELD,        /* override in force: use pct */
    DIAG_OVR_END_RUN_EN,  /* ended now: RUN_EN not provably low */
    DIAG_OVR_END_STATE,   /* ended now: state left IDLE / FAULT / RUNAWAY_FAULT */
    DIAG_OVR_END_TIMEOUT, /* ended now: limit_ms ran out */
} diag_ovr_status_t;

/* A cooling demand permanently cancels a pending request, even in IDLE. */
bool diag_cooling_allowed(diag_ovr_t *o, system_state_t state, bool demand, bool fault,
                          float sink_c, float coil_c);
void diag_ovr_init(diag_ovr_t *o);
/* Gate first; on DIAG_GATE_OK the override starts (or restarts, with a fresh limit) at now_ms. A refused
 * start leaves an existing override as it was. pct above DIAG_PCT_MAX is clamped. */
diag_gate_t diag_ovr_start(diag_ovr_t *o, uint8_t pct, uint32_t limit_ms, uint32_t now_ms, bool run_en_low,
                           system_state_t s);
void diag_ovr_release(diag_ovr_t *o);
/* Every tick and at every use. HELD only while the gate holds and now_ms - since_ms < limit_ms
 * (wrap-safe); otherwise the override is cleared and the reason returned once. */
diag_ovr_status_t diag_ovr_check(diag_ovr_t *o, uint32_t now_ms, bool run_en_low, system_state_t s);
uint32_t diag_ovr_remaining_ms(const diag_ovr_t *o, uint32_t now_ms);
const char *diag_ovr_status_name(diag_ovr_status_t st);

/* ---------------------------------------------------------------- actuator mapping */
/* Face fan (EMC2301 Fan Setting): pct * 255 / 100, 100 -> 255 (EMC2301_DRIVE_FULL). */
uint8_t diag_facefan_drive(uint8_t pct);
/* Left fan J10: 0 -> its supply off (expander P15 FAN_OFF); 1..100 -> on. Its speed is the EMC2301's, as the right one's:
 * diag facefan. */
bool diag_blower_on(uint8_t pct);

#ifdef __cplusplus
}
#endif

#endif
