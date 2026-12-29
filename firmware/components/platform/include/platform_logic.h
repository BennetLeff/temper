#ifndef TEMPER_PLATFORM_LOGIC_H
#define TEMPER_PLATFORM_LOGIC_H
/*
 * Pure logic behind the ESP32 platform layer (main/platform/platform_esp32.c, main/platform/ui_esp32.c),
 * host-tested by firmware/test/test_platform_logic.c. No ESP-IDF here; the target files only move
 * values between the drivers and these functions.
 *
 * Fail-safe sentinels (they preserve what state_machine.c / safety.c already treat as a fault):
 *  - resistance / current: +INFINITY. state_machine.c compares with ">" ("> RTD_GROSS_OPEN_DIAGNOSTIC_OHM"
 *    -> FAULT_PROBE_OPEN, "> IGBT_SHORT_CURRENT_THRESHOLD" -> FAULT_IGBT_SHORT) and safety.c checks
 *    !isfinite(). NaN would pass every ordered comparison in state_machine.c, so it is never used for
 *    these two.
 *  - temperature: NaN. check_runaway_boundary() treats !isfinite(pan) as an immediate breach, the
 *    state handlers pass isfinite(pan) as "valid" to the pan cap.
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* ---------------------------------------------------------------- native-21 stage power */
/* Stage power for the pan loop, from the binding's last closed half line cycle. *halves_seen is the
 * caller's memory of halves_ok: no new half since the last call is stale (false). Below
 * PLATFORM_STAGE_MIN_TANK_A the binding has no phase and takes cos(phi) = 1 on a bus held at the line
 * peak, so an offset of the RMS channel would read as power: the tank dissipates at most
 * I^2 R = 14 W there (3.5 ohm), and it is reported as 0. */
#define PLATFORM_STAGE_MIN_TANK_A 2.0f
bool platform_stage_power(bool have_half, uint32_t halves_ok, uint32_t *halves_seen, float tank_rms_a,
                          float p_inv_w, float *p_w);

/* ---------------------------------------------------------------- native-21 over-current sources */
/* Design lead decision 2026-10-12: DC bus current is not measured on this hardware; the state
 * machine's over-current interlocks read these instead.
 * FAULT_IGBT_SHORT: status_known = the read-back could be taken (n21 hardware binding started);
 * bus_fault = BUS_FAULT read-back high (GPIO21); permit = PERMIT read-back high (GPIO36);
 * bridge_running = the binding has the bridge live (pads live and run gate on). Unknown status,
 * BUS_FAULT, or PERMIT low while running: tripped. */
bool platform_power_bus_trip(bool status_known, bool bus_fault, bool permit, bool bridge_running);
/* FAULT_OVER_CURRENT: known = the n21 binding exists; n21_fault = its latched n21_fault_t. Tripped
 * for N21_FAULT_TANK_PEAK / N21_FAULT_TANK_RMS (CT peak / RMS trips) and for a failed current
 * channel (N21_FAULT_CT_MON, N21_FAULT_RMS_CHANNEL: the current is unknown), or when unknown. */
bool platform_power_tank_trip(bool known, int n21_fault);

/* ---------------------------------------------------------------- which plug, or the mains */
/* Words for the panel, at most 21 characters, in place of a fault's general name: a plug that came off trips the same latches as a
 * burnt stage. They change no stop and no latch. NULL: nothing better is known, the general name stays. */
typedef enum { PLATFORM_FAULT_HEAT, PLATFORM_FAULT_BUS, PLATFORM_FAULT_STAGE, PLATFORM_FAULT_FAN } platform_fault_kind_t;
typedef enum { PLATFORM_LINE_OK = 0, PLATFORM_LINE_LOST /* no timing */, PLATFORM_LINE_LOW /* timing, but under 100 V */ } platform_line_t;
typedef struct {
    bool trips_known;                   /* a fresh expander snapshot: the next three mean something */
    bool hs_trip, coil_trip, rtd_trip;  /* the hardware's trips, open sensor included */
    bool hs_read, coil_read;            /* a temperature, not cold or open */
    bool bus_fault, binding_fault;      /* the power board's fault line; any latched fault of the binding */
    bool left_fan, right_fan;           /* turning */
    bool k1_open;                       /* the binding's fault is N21_FAULT_K1_OPEN */
    platform_line_t line;               /* why the binding gave up on the line */
    const char *v15;                    /* board_watch_v15(): the adapter is out; both fans stop with it */
    const char *board;                  /* board_watch_stop(): the air over the board, or the rim bead */
} platform_fault_seen_t;
const char *platform_fault_word(platform_fault_kind_t kind, const platform_fault_seen_t *s);

/* ---------------------------------------------------------------- BIAS_GOOD read-back (B13 H2) */
/* Power board BIAS_GOOD (U40, the heartbeat hold node) reaches J4.1 through R146 220 k (stage 48,
 * DECISIONS 67). Under option P (power-stage validation-results/11-candidates/c50-permit-gate) the
 * heartbeat NAND's A input U46.A is driven from PERMIT through R135 100 k, so
 * BIAS_GOOD = bias_ok AND PERMIT: high only while PERMIT is high and the LS / HS-A / HS-B bias
 * monitors are all good. The power board already holds both drivers' DIS high while it is low
 * (DIS = NOT(PERMIT AND bias_ok)). The firmware checks (config.yaml BIAS_GOOD_*):
 *   1. low with PERMIT low: whenever PERMIT_RB has been low >= BIAS_GOOD_PERMIT_FALL_MS, BIAS_GOOD
 *      must read low (U40 stuck high / Y-VCC, U46.A or hsb_good shorts). Every control tick, every
 *      state. platform_bias_idle_step().
 *   2. high after PERMIT: the binding's start sequence (n21_binding.c), not here.
 *   3. high throughout: while PERMIT_RB has been high >= BIAS_GOOD_PERMIT_RISE_MS, a low lasting
 *      BIAS_GOOD_DROP_DEBOUNCE_MS latches. platform_bias_lost_step().
 * NOT_FITTED: the controller has no J4.1 input (no CTRL_GPIO_BIAS_GOOD_RB in controller_pins.h):
 * every check passes and nothing is claimed. UNKNOWN: the input could not be read (fail closed:
 * it counts against checks 1 and 3). */
typedef enum {
    PLATFORM_BIAS_NOT_FITTED = 0,
    PLATFORM_BIAS_UNKNOWN,
    PLATFORM_BIAS_LOW,
    PLATFORM_BIAS_HIGH,
} platform_bias_level_t;

/* The PERMIT read-back's level history, one sample per control tick. edge_us: the binding's last
 * RUN_EN change (n21 telemetry gate_edge_us; 0 = none or no binding). PERMIT = latch AND RUN_EN
 * (controller C23), and while RUN_EN is high the latch cannot be re-granted (the binding refuses
 * the reset request then), so between two samples PERMIT can only change at a RUN_EN edge or by a
 * latch trip. An edge between the samples dates the level exactly (it ended a refused start's
 * RUN_EN pulse, or it is the rise or fall itself); a change with no edge (a latch trip) is dated
 * at the sample that sees it, which can only shorten the time claimed. Returns how long PERMIT_RB
 * has been at its present level, in us (0 on the first sample). Wrap-free: 64-bit time. */
typedef struct {
    bool known, high;
    uint64_t since_us, last_us;
} platform_permit_t;
uint64_t platform_permit_step(platform_permit_t *p, bool permit_high, uint64_t now_us,
                              uint64_t edge_us);

/* Check 1, one call per control tick. A sample is judged only while PERMIT_RB reads low and has
 * been low >= fall_us; any other sample clears the window (a new PERMIT-low period starts a new
 * judgement). A judged sample fails unless BIAS_GOOD reads low (high and unknown fail). Tripped
 * once trip of the last window judged samples failed; then it stays tripped (the caller's fault
 * is cleared only by a power cycle). window <= 8. NOT_FITTED never fails. */
typedef struct {
    uint8_t history; /* bit 0 = latest judged sample, set = failed */
    bool tripped;
} platform_bias_idle_t;
void platform_bias_idle_reset(platform_bias_idle_t *s);
bool platform_bias_idle_step(platform_bias_idle_t *s, platform_bias_level_t level, bool permit_high,
                             uint64_t permit_us, uint32_t fall_us, unsigned trip, unsigned window);

/* Check 3's low run, one call per judged sample. Tripped once the input has read anything but
 * high on consecutive samples spanning at least debounce_ms; a sample more than debounce_ms after
 * the previous one starts a new run (the samples were not continuous). A single sample can never
 * trip. reset() starts a new run. */
typedef struct {
    bool in_low;
    uint32_t first_low_ms;
    uint32_t last_ms;
} platform_bias_run_t;
void platform_bias_run_reset(platform_bias_run_t *r);
bool platform_bias_run_step(platform_bias_run_t *r, platform_bias_level_t level, uint32_t now_ms,
                            uint32_t debounce_ms);
/* Check 3, one call per control tick: judged only while PERMIT_RB reads high and has been high
 * >= rise_us (the J4.1 RC needs <= 0.53 ms after each PERMIT rise); otherwise the run restarts. */
bool platform_bias_lost_step(platform_bias_run_t *r, platform_bias_level_t level, bool permit_high,
                             uint64_t permit_us, uint32_t rise_us, uint32_t now_ms,
                             uint32_t debounce_ms);

/* ---------------------------------------------------------------- blower request (C28) */
/* The state machine's fan_set_speed()/fan_set_auto_mode() requests. The fan law in thermal_mgmt.c
 * owns the blower (DECISIONS C28). The only thing a request can do is put a full-speed floor under
 * the fan law's command, never lower it: FAN_SPEED_MAX sets the floor; any other speed and
 * fan_set_auto_mode(true) clear it (the fan law alone then decides). */
typedef struct {
    bool full_speed_floor;
} platform_fan_req_t;

/* speed_is_max: the requested fan_speed_t is FAN_SPEED_MAX. */
void platform_fan_request_speed(platform_fan_req_t *r, bool speed_is_max);
void platform_fan_request_auto(platform_fan_req_t *r, bool auto_mode);
/* Applied to blower_ctrl_decide()'s command before the PS3 inlet schedule (thermal_io.c). With the
 * floor: on. Without: unchanged. */
void platform_blower_apply_floor(bool full_speed_floor, bool *on);

/* ---------------------------------------------------------------- fault log (NVS) */
#define PLATFORM_FAULT_LOG_MAGIC 0x544C4631u /* "TLF1" */
#define PLATFORM_FAULT_LOG_LEN   16u

typedef struct {
    uint32_t seq;   /* 1, 2, 3 ... (0 = empty slot) */
    uint32_t t_ms;  /* get_time_ms() at the fault (time since that boot) */
    uint16_t code;  /* fault_code_t */
    uint16_t boot;  /* boot counter at the fault */
} platform_fault_rec_t;

typedef struct {
    uint32_t magic;
    uint32_t next_seq; /* seq of the next record */
    uint16_t boot;     /* incremented once per boot by platform_fault_log_new_boot() */
    uint16_t reserved;
    platform_fault_rec_t rec[PLATFORM_FAULT_LOG_LEN];
} platform_fault_log_t;

void platform_fault_log_init(platform_fault_log_t *log);
/* A blob read back from storage: right magic and a consistent sequence. */
bool platform_fault_log_valid(const platform_fault_log_t *log);
void platform_fault_log_new_boot(platform_fault_log_t *log);
void platform_fault_log_append(platform_fault_log_t *log, uint16_t code, uint32_t t_ms);
size_t platform_fault_log_count(const platform_fault_log_t *log);
/* k = 0 is the newest record; NULL past the end. */
const platform_fault_rec_t *platform_fault_log_get(const platform_fault_log_t *log, size_t k);

/* ---------------------------------------------------------------- display text */
/* "123 C"; "--- C" for a non-finite value. Always NUL-terminated. */
void platform_fmt_temperature(char *out, size_t n, float temp_c, bool fahrenheit);
/* "m:ss" (minutes unbounded). */
void platform_fmt_countdown(char *out, size_t n, uint16_t seconds);

/* SSD1322 256 x 64, 4 bit grey, two pixels per byte (left pixel in the high nibble), rows top down. */
#define PLATFORM_OLED_W 256u
#define PLATFORM_OLED_H 64u
#define PLATFORM_OLED_FB_BYTES (PLATFORM_OLED_W * PLATFORM_OLED_H / 2u)
void platform_oled_clear(uint8_t *fb);
void platform_oled_set_pixel(uint8_t *fb, unsigned x, unsigned y, uint8_t grey);
uint8_t platform_oled_get_pixel(const uint8_t *fb, unsigned x, unsigned y);
/* 5 x 7 font, ASCII 0x20..0x5F (lower case is drawn as upper case, anything else as '?'), each
 * glyph in a 6 x 8 cell times scale. Clipped at the panel edge. Returns the x after the text. */
unsigned platform_oled_text(uint8_t *fb, unsigned x, unsigned y, unsigned scale, const char *s,
                            uint8_t grey);
/* The two-line screen: line1 (state message) at the top, line2 (value) below, both scale 2. */
void platform_oled_render(uint8_t *fb, const char *line1, const char *line2);

/* ---------------------------------------------------------------- UI board inputs */
/* Debounce over consecutive polls: a bit changes only after `polls` identical reads. */
typedef struct {
    uint8_t stable;
    uint8_t candidate;
    uint8_t run;
    bool primed;
} platform_debounce_t;
void platform_debounce_init(platform_debounce_t *d);
uint8_t platform_debounce_step(platform_debounce_t *d, uint8_t raw, uint8_t polls);

/* Quadrature decoder: +1 / -1 per full Gray cycle (four valid transitions in one direction); an
 * invalid (double) transition resets the partial count. Unused since UI board Rev 2 (the encoder became
 * the TMAG5170 knob, components/sensors/knob.c); kept with its tests. */
typedef struct {
    uint8_t prev; /* (a << 1) | b */
    int8_t acc;
    bool primed;
} platform_quad_t;
void platform_quad_init(platform_quad_t *q);
int platform_quad_step(platform_quad_t *q, bool a, bool b);

/* UI link supervision (UI board DECISIONS U14.2 / U15: a UI that cannot be read is a STOP).
 * poll(): ok = this poll got a valid expander read (GPIO read worked and the IODIR read-back matched).
 * Once MORE than lost_ms has passed since the last valid read, a STOP is latched (returns true while
 * lost). The latch is only released by take_stop() after the link is valid again, and is reported at
 * least once, so a loss that ends before the control task samples still stops the cooker. A recovery
 * never produces a START: it only keeps/clears the STOP request. */
typedef struct {
    uint32_t last_good_ms;
    bool ok;
    bool stop_latched;
} platform_ui_link_t;
void platform_ui_link_init(platform_ui_link_t *l, uint32_t now_ms);
bool platform_ui_link_poll(platform_ui_link_t *l, uint32_t now_ms, bool ok, uint32_t lost_ms);
/* The board answered again (re-configured): link valid, a latched STOP is kept. */
void platform_ui_link_reacquired(platform_ui_link_t *l, uint32_t now_ms);
/* A confirmed expander reset (U21 item 8): the board lost power, so it is a UI loss NOW: STOP latches
 * and the link counts as bad until platform_ui_link_reacquired(). */
void platform_ui_link_reset_seen(platform_ui_link_t *l);
/* BUTTON_STOP request: true while latched; the latch clears on the first call made while the link is ok. */
bool platform_ui_link_take_stop(platform_ui_link_t *l);
/* Milliseconds still to wait so that `wait_ms` have passed since `since_ms` (wrap-safe, 0 = done). */
uint32_t platform_ui_powerup_wait_remaining_ms(uint32_t now_ms, uint32_t since_ms, uint32_t wait_ms);

/* Buzzer (self-oscillating, on an expander output: on/off only). */
typedef enum { PLATFORM_BUZZ_OFF = 0, PLATFORM_BUZZ_TIMED, PLATFORM_BUZZ_CONTINUOUS } platform_buzz_mode_t;
typedef struct {
    platform_buzz_mode_t mode;
    uint32_t until_ms;
} platform_buzzer_t;
void platform_buzzer_beep(platform_buzzer_t *b, uint32_t now_ms, uint32_t duration_ms);
void platform_buzzer_continuous(platform_buzzer_t *b);
void platform_buzzer_stop(platform_buzzer_t *b);
/* Output level now; a timed beep ends (mode -> OFF) once now_ms reaches until_ms (wrap-safe). */
bool platform_buzzer_output(platform_buzzer_t *b, uint32_t now_ms);

#ifdef __cplusplus
}
#endif

#endif
