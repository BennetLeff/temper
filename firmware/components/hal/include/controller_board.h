#ifndef TEMPER_CONTROLLER_BOARD_H
#define TEMPER_CONTROLLER_BOARD_H
/*
 * Integrated SELV controller board layer (pure, host-tested by firmware/test/test_controller_pins.c).
 *
 *  - ctrl_pins[]: one row per used GPIO, built from controller_pins.h. It is both the documented
 *    map (no duplicates, strap rules, owners) and the input of ctrl_board_apply_pins(), so the
 *    tests check what the firmware actually applies at boot.
 *  - TCA9555 (U8) register plan and input decoding.
 *  - RUN_EN (GPIO14, DECISIONS C23): preset low before the pad becomes an output; the only
 *    firmware action on it is to remove or restore permission, never to bypass the latch.
 *
 * The ESP-IDF glue is components/hal/esp32/controller_board_esp32.c.
 */
#include "controller_pins.h"
#include "emc2301.h"
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

typedef enum { CTRL_PULL_NONE = 0, CTRL_PULL_UP, CTRL_PULL_DOWN } ctrl_pull_t;

typedef enum {
    CTRL_FN_GPIO_IN = 0, /* plain digital input */
    CTRL_FN_GPIO_OUT,    /* plain push-pull output */
    CTRL_FN_ADC,         /* ADC1 analog input */
    CTRL_FN_MCPWM,       /* bridge PWM output (n21 binding; loop-back captured) */
    CTRL_FN_CAPTURE,     /* MCPWM capture input */
    CTRL_FN_SPI,         /* SPI master signal (SCK/MOSI/MISO/CS) */
    CTRL_FN_I2C,         /* I2C master, open drain */
    CTRL_FN_PCNT,        /* pulse counter input (blower tach) */
    CTRL_FN_USB,         /* USB-Serial-JTAG pad */
    CTRL_FN_UART_TX,     /* UART0 TX, ROM log only */
} ctrl_fn_t;

typedef enum {
    CTRL_OWNER_BOARD = 0, /* ctrl_board_apply_pins() at boot */
    CTRL_OWNER_N21,       /* components/power/n21_hw_esp32.c */
    CTRL_OWNER_SAFETY,    /* components/safety (TPS3823 heartbeat) */
    CTRL_OWNER_RTD,       /* rtd_service on SPI2; U15 beside it */
    CTRL_OWNER_UI,        /* UI bus on SPI3 */
    CTRL_OWNER_I2C,       /* TCA9555 I2C master */
    CTRL_OWNER_THERMAL,   /* ADC1 thermal channels */
    CTRL_OWNER_BLOWER,    /* fan J10: PCNT (GPIO3) driver, not boot_apply */
    CTRL_OWNER_ROM,       /* console / ROM log: never reconfigured */
} ctrl_owner_t;

typedef struct {
    int gpio;
    const char *net;           /* ato net name (lower case) */
    ctrl_fn_t fn;
    ctrl_owner_t owner;
    ctrl_pull_t internal_pull; /* what firmware enables on the pad */
    ctrl_pull_t external_pull; /* what the board fits */
    int init_level;            /* outputs: level written before the pad is an output; else -1 */
    bool boot_apply;           /* configured by ctrl_board_apply_pins() */
} ctrl_pin_t;

extern const ctrl_pin_t ctrl_pins[];
extern const size_t ctrl_pins_count;

const ctrl_pin_t *ctrl_pin_find(int gpio);
const ctrl_pin_t *ctrl_pin_by_net(const char *net);

/* Minimal GPIO operations, so the boot sequence is host-testable. */
typedef struct {
    bool (*set_level)(void *ctx, int gpio, int level);
    bool (*config)(void *ctx, int gpio, bool output, ctrl_pull_t pull);
    void *ctx;
} ctrl_gpio_ops_t;

/* Applies every boot_apply row: for outputs the level is written first, then the pad is made an
 * output, so no row ever glitches (RUN_EN stays low throughout). Returns false if any call fails;
 * every row is still attempted. */
bool ctrl_board_apply_pins(const ctrl_gpio_ops_t *ops);

/* RUN_EN (C23). on=false removes permission; on=true only lets the interlock latch through.
 * ctrl_run_en_kill() is the firmware safety cut (runaway boundary, latched faults): it drives
 * RUN_EN low and refuses every later request for "on" until the MCU resets. It replaces the legacy
 * board's RUNAWAY_CUT output, which does not exist on this board (GPIO15 is PWM_HB here). */
typedef struct {
    bool on;
    bool killed;
} ctrl_run_en_t;
bool ctrl_run_en_request(ctrl_run_en_t *st, const ctrl_gpio_ops_t *ops, bool on);
bool ctrl_run_en_kill(ctrl_run_en_t *st, const ctrl_gpio_ops_t *ops);

/* ---------------------------------------------------------------- TCA9555 */
enum {
    TCA9555_REG_INPUT0 = 0, TCA9555_REG_INPUT1 = 1, TCA9555_REG_OUTPUT0 = 2, TCA9555_REG_OUTPUT1 = 3,
    TCA9555_REG_POLARITY0 = 4, TCA9555_REG_POLARITY1 = 5, TCA9555_REG_CONFIG0 = 6, TCA9555_REG_CONFIG1 = 7,
};
#define CTRL_EXP_BIT(n) ((uint16_t)(1u << (n)))

typedef struct { uint8_t reg, value; } ctrl_i2c_write_t;

/* Register writes, in order, for the expander. With fan_off_output=true (L3) OUTPUT1 is written
 * with FAN_OFF = 0 (blower on) BEFORE CONFIG1 makes P15 an output: the TCA9555 output register
 * powers up as 1s, so the reverse order would switch the blower off. With false every pin stays an
 * input, as at power-up (the 10 k gate pull-down keeps the blower running). Every other pin,
 * including BLW_PG (P16, driven by the V15_BLW divider), stays an input either way. Returns the
 * count. */
size_t ctrl_exp_init_writes(bool fan_off_output, ctrl_i2c_write_t out[6]);
/* OUTPUT1 value for a FAN_OFF request: only P15 is an output, the other port-1 bits stay 1. */
uint8_t ctrl_exp_output1(bool fan_off);
/* CONFIG0 value: P03 (sounder J17, R2) an output, the other port-0 pins inputs (the init plan's), or P06 (food-probe
 * CS#, C51) an output as well to select U50. OUTPUT0 value: P06 latch 0 and P03 = sounding, kept by
 * ctrl_exp_keeper_service() below; the other port-0 pins are inputs, so their latches do nothing. OUTPUT0 is always written
 * before CONFIG0: the latch powers up as 1. */
uint8_t ctrl_exp_config0(bool food_cs_selected);
uint8_t ctrl_exp_output0(bool sounder);

/* ---- Expander latch keeper (F5, C52/C53 firmware review) ----------------------------------------------
 * A TCA9555 reset (power-on reset: a dip of its 3.3 V; the part has no reset pin) returns every register
 * to its power-up value: OUTPUT0/1 = 0xFF, CONFIG0/1 = 0xFF (all inputs), POLARITY0/1 = 0. CONFIG0 = 0xFF
 * is "deselected", so the reset itself is safe, but the P06 latch is now 1: the next select would make P06
 * an output driving HIGH and U50 would never see CS# asserted. The select runs inside the RTD SPI hold (the
 * RMS ADC drops a half-cycle after a 1.5 ms gap), so it stays one CONFIG0 write and the latch is kept from
 * outside the hold. (Writing OUTPUT0 on every select would add a second 2-byte write in the hold: 27 SCL
 * clocks + START/STOP = ~73 us of wire at CTRL_I2C_HZ 400 kHz, plus the i2c_master synchronous-path cost,
 * plus a second wait on the I2C bus semaphore, which the control task on the other core holds for every
 * 10 ms INPUT poll (~0.12 ms wire) and, on a bus fault, for up to its 2 ms timeout. That worst case is not
 * bounded below 1.5 ms, so the latch is not written in the hold.)
 *  - ctrl_exp_keeper_service(): once per monitor tick, in the task that owns the food-probe hold and just
 *    before it (never concurrent with a hold). Reads OUTPUT0 back. A wrong value (a reset), or any
 *    expander error reported since the last good service, re-applies the whole register plan
 *    (ctrl_exp_restore_writes) and confirms it by reading OUTPUT0 back again.
 *  - ctrl_exp_keeper_select(): one CONFIG0 write. A select is refused (nothing written, returns false)
 *    while the latch is unconfirmed: after an expander error and until the next good service. A deselect
 *    is always written. A reset that lands between a service and the select cannot be seen by the select:
 *    then P06 drives high, U50 hears nothing, rtd_food_service drops that reading (U50's config does not
 *    read back "converting", so it is never a temperature) and the next service restores the latch.
 *  - ctrl_exp_keeper_error(): every failed expander transfer, from any path (poll, FAN_OFF, select).
 * The keeper also owns the FAN_OFF latch value (fan_off), so a restore puts the blower back where the
 * last request left it. */
typedef struct {
    bool (*read)(void *ctx, uint8_t reg, uint8_t *value);
    bool (*write)(void *ctx, uint8_t reg, uint8_t value);
    void *ctx;
} ctrl_exp_ops_t;

typedef struct {
    bool fan_off_output; /* P15 FAN_OFF is an output in the plan (L3, C28) */
    bool fan_off;        /* FAN_OFF latch last requested (false = blower on) */
    bool sounder;        /* last asked for (false = quiet) */
    bool latch_ok;       /* OUTPUT0 confirmed = ctrl_exp_output0(sounder) since the last expander error */
    uint32_t resets;     /* OUTPUT0 read back wrong: the expander lost its registers */
    uint32_t restores;   /* register plan re-applied and confirmed */
    uint32_t errors;     /* expander errors reported */
} ctrl_exp_keeper_t;

/* latch_ok starts false: the first service writes the plan (with OUTPUT0) before any select. */
void ctrl_exp_keeper_init(ctrl_exp_keeper_t *k, bool fan_off_output);
void ctrl_exp_keeper_error(ctrl_exp_keeper_t *k);
/* The restore plan, latches before directions: POLARITY0/1 = 0, OUTPUT0 (P06 latch 0, P03 = sounder), OUTPUT1
 * (FAN_OFF = fan_off), CONFIG0 (P06 deselected), CONFIG1 (P15 an output only with fan_off_output). Returns the
 * count (6). */
size_t ctrl_exp_restore_writes(bool fan_off_output, bool fan_off, bool sounder, ctrl_i2c_write_t out[6]);
/* Outside any RTD SPI hold. Returns latch_ok afterwards. */
bool ctrl_exp_keeper_service(ctrl_exp_keeper_t *k, const ctrl_exp_ops_t *ops);
/* The sounder on or off. In the service's task, outside any hold. One OUTPUT0 write on a change; a failed one is made good by
 * the next service. */
bool ctrl_exp_keeper_sounder(ctrl_exp_keeper_t *k, const ctrl_exp_ops_t *ops, bool on);
/* Inside the RTD SPI hold only. */
bool ctrl_exp_keeper_select(ctrl_exp_keeper_t *k, const ctrl_exp_ops_t *ops, bool selected);

typedef struct {
    bool rtd_drdy;      /* P07 low: a MAX31865 conversion is ready */
    bool latched_fault; /* P10 high */
    bool rtd_fault;     /* P11 high */
    bool hs_fault;      /* P12 high */
    bool coil_fault;    /* P13 high */
    bool sup_run_ok;    /* P14 high */
    bool rail_ok;       /* P02 high: 3.3 V window supervisor (TPS3703) in range */
    bool blw_pg;        /* P16 high: PS3 present (raw level, one read; use the debounced cache) */
} ctrl_exp_inputs_t;

/* raw = INPUT0 | INPUT1 << 8 */
ctrl_exp_inputs_t ctrl_exp_decode(uint16_t raw);

/* BLW_PG (P16, DECISIONS C33): the blower supply PS3 as the firmware believes it. UNKNOWN is never
 * "present" and never "absent": the expander read failed, the snapshot is stale, or the level has
 * not been the same for CTRL_BLW_PG_DEBOUNCE_POLLS polls yet since boot or since a failed read. */
typedef enum {
    CTRL_BLW_PG_UNKNOWN = 0,
    CTRL_BLW_PG_ABSENT,  /* P16 low on every one of the last CTRL_BLW_PG_DEBOUNCE_POLLS polls */
    CTRL_BLW_PG_PRESENT, /* P16 high on every one of the last CTRL_BLW_PG_DEBOUNCE_POLLS polls */
} ctrl_blw_pg_t;

/* Consecutive identical reads before the debounced state changes: 3 x the 10 ms poll = 30 ms. */
#define CTRL_BLW_PG_DEBOUNCE_POLLS 3u

typedef struct {
    ctrl_blw_pg_t state; /* debounced */
    bool last_level;     /* level of the current run */
    uint8_t run;         /* consecutive reads at last_level (saturates) */
} ctrl_blw_pg_debounce_t;

void ctrl_blw_pg_init(ctrl_blw_pg_debounce_t *d);
/* One expander poll. read_ok=false (failed I2C read) drops the state to UNKNOWN at once and restarts
 * the count, so a recovered bus needs CTRL_BLW_PG_DEBOUNCE_POLLS good reads before it reports
 * either level. A changed level holds the previous debounced state until it has repeated
 * CTRL_BLW_PG_DEBOUNCE_POLLS times. Returns the debounced state. */
ctrl_blw_pg_t ctrl_blw_pg_update(ctrl_blw_pg_debounce_t *d, bool read_ok, uint16_t raw);

/* A cached snapshot of the input port, refreshed by the control task. */
typedef struct {
    uint16_t raw;
    uint64_t t_us;
    bool valid;
    ctrl_blw_pg_t blw_pg; /* debounced P16, updated on every poll (UNKNOWN after a failed read) */
} ctrl_exp_cache_t;

/* True only for a valid snapshot no older than max_age_us. A stale or failed read must be treated
 * as "not ok" by every consumer (SUP_RUN_OK false, DRDY not seen). */
bool ctrl_exp_fresh(const ctrl_exp_cache_t *c, uint64_t now_us, uint64_t max_age_us);

/* Snapshot age limit for SUP_RUN_OK consumers: five 10 ms control ticks. */
#define CTRL_EXP_MAX_AGE_US 50000u

/* BLW_PG for a consumer: the cache's debounced state if the snapshot is fresh, else UNKNOWN. */
ctrl_blw_pg_t ctrl_exp_blw_pg(const ctrl_exp_cache_t *c, uint64_t now_us, uint64_t max_age_us);

/* PCNT glitch filter on the FG input (S3 maximum ~12.7 us); FG pulses are milliseconds long. */
#define CTRL_BLOWER_TACH_GLITCH_NS 10000u

/* ---------------------------------------------------------------- ESP32 glue (target only) */
#if defined(ESP_PLATFORM)
bool ctrl_board_init(void);                       /* pins, I2C + expander, UI SPI3 bus */
bool ctrl_board_set_run_en(bool on);              /* GPIO14; "on" refused after a kill */
bool ctrl_board_run_en_kill(void);                /* latched until MCU reset */
bool ctrl_board_run_en_killed(void);
/* True only when the power-stage permission is provably off: the GPIO setup succeeded, no "on" is held,
 * and the RUN_EN pad reads back low (PERMIT = latch AND RUN_EN, C23). Used to gate bench calibration. */
bool ctrl_board_run_en_low(void);
/* EN_24V: high closes relay K2 in the power board's 24 V. False if the pad does not read back as asked. The start order and the
 * proof that K2 opens belong to the power binding: nothing else may call this, and until the binding does, K2 stays open, the
 * drivers have no 24 V, BUS_FAULT holds the latch tripped, and nothing can heat. */
bool ctrl_board_set_en_24v(bool on);
bool ctrl_board_poll_expander(void);              /* control task, every tick; debounces BLW_PG */
bool ctrl_board_sounder(bool on);                /* monitor task: J17, for alarms only (platform_sounder_on()) */
bool ctrl_board_expander(ctrl_exp_cache_t *out);  /* copy of the cache (any task) */
/* L3 blower on J10 (DECISIONS C28). The decisions are blower_ctrl_step() (thermal_mgmt.c); these
 * only move bits.
 *  - ctrl_board_blower_apply(): expander P15 FAN_OFF, the left fan's 12 V. It is only ever set
 *    high on an explicit off request, and every reset leaves it an input (fan on).
 *  - ctrl_board_blower_tach_count(): GPIO3 PCNT rising edges, as a free-running 16-bit count. */
bool ctrl_board_blower_apply(bool on);
bool ctrl_board_blower_tach_count(uint16_t *count);
/* C51 face fan (J15, EMC2301 U52 at 0x2F, emc2301.h). Monitor task, at most EMC2301_SERVICE_PERIOD_MS
 * apart: (re)initialises the part until it answers, then services it. If this is not called, or the bus
 * fails, the part's continuous watchdog drives the fan to 100 % within 4 s. */
bool ctrl_board_face_fan_service(uint8_t drive, emc2301_poll_t *out);
/* Expander latch keeper (F5, ctrl_exp_keeper_service above). Monitor task, every tick, right before
 * food_rtd_tick(): never inside an RTD SPI hold. Also takes the control task's failed polls as errors. */
bool ctrl_board_expander_service(void);
/* C51 food-probe CS# (TCA9555 P06). prepare: one keeper service (OUTPUT0 with the P06 latch 0 confirmed),
 * outside any SPI hold. select: ctrl_exp_keeper_select(), one CONFIG0 write with a 2 ms limit; called
 * only while the caller holds the RTD SPI bus (rtd_food_service.h), in the monitor task. */
bool ctrl_board_food_cs_prepare(void);
bool ctrl_board_food_cs(bool selected);
/* Bench console (main/diag_console.c), monitor task only (the task that owns the keeper and the face fan).
 *  - ctrl_board_i2c_probe(): one address-only probe (i2c_master_probe() on the bus handle, 100 kHz, at most
 *    timeout_ms including the wait for the bus); the TCA9555 / EMC2301 device handles are not touched.
 *    1 = ACK, 0 = NACK, -1 = no bus, bus error or timeout.
 *  - ctrl_board_expander_keeper(): a copy of the F5 keeper (latch_ok and its counters).
 *  - ctrl_board_face_fan_snapshot(): the drive last passed to ctrl_board_face_fan_service() and its last
 *    successful poll; returns the part's ready flag. */
int ctrl_board_i2c_probe(uint8_t addr, int timeout_ms);
void ctrl_board_expander_keeper(ctrl_exp_keeper_t *out);
bool ctrl_board_face_fan_snapshot(uint8_t *drive_cmd, emc2301_poll_t *last);
#endif

#endif
