/**
 * @file diag_console.c
 * @brief Bench bring-up console "diag ..." on the USB-Serial-JTAG console (ESP-IDF glue).
 *
 * Every decision (parse, bench gate, override expiry, actuator mapping) is components/platform/diag_cmd.c,
 * host-tested by test/test_diag_cmd.c; this file moves values. Lines arrive from rtd_cal_console.c's reader
 * (the only STDIN_FILENO reader). Task ownership: diag_console.h.
 *
 * Only BENCH builds accept the separate "bench" grammar. The control task owns
 * the interlock and pulse sequence. The "diag" commands cannot assert RUN_EN. The actuator overrides and
 * the I2C probes are refused unless RUN_EN provably reads low (ctrl_board_run_en_low()) and the state is
 * IDLE / FAULT / RUNAWAY_FAULT; an override is re-checked every monitor tick and at its point of use, and
 * ends at the first failed check or after DIAG_OVR_TIMEOUT_MS (diag_ovr_check()).
 */
#include "diag_console.h"

#include <math.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>

#include "sdkconfig.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#include "controller_board.h"
#include "diag_cmd.h"
#include "emc2301.h"
#include "food_rtd.h"
#include "knob.h"
#include "platform/platform_esp32.h"
#include "power_arm.h"
#include "rtd_cal.h"
#include "rtd_service.h"
#include "state_machine.h"
#include "tmag5170.h"
#include "ui_board_map.h"
#if CONFIG_TEMPER_POWER_HW_BINDING
#include "n21_hw.h"
#include "state_handlers.h"
#include "../components/safety/safety.h"
#endif

extern void buzzer_beep(uint32_t duration_ms);                          /* ui_esp32.c */
extern float read_heatsink_temperature(void);                           /* thermal_io.c */
extern float read_coil_temperature(void);                               /* thermal_io.c */
extern float read_heatsink_temperature_status(bool *cold_or_open);
extern float read_coil_temperature_status(bool *cold_or_open);
extern bool read_rim_temperature_status(float *temp_c, bool *cold_or_open); /* thermal_io.c */
extern bool read_bay_temperature(float *temp_c);                        /* thermal_io.c */

static const char *TAG = "diag";

/* Monitor task only. */
static diag_ovr_t s_blower, s_fan, s_screen;
static bool s_fan_changed;
static uint32_t s_live_log_ms;
static struct {
    bool active;
    uint8_t next;
    unsigned acks, unexpected, errors, err_run;
} s_scan;
#define DIAG_SCAN_PER_TICK   8u /* addresses per 100 ms monitor tick: ~1.4 s for the range */
#define DIAG_SCAN_MAX_ERRRUN 3u /* consecutive bus errors / timeouts that abort the scan */

/* Pan RTD sample, published by the control task (rtd_service's owner). */
static portMUX_TYPE s_rtd_mux = portMUX_INITIALIZER_UNLOCKED;
static rtd_sample_t s_rtd;
static bool s_rtd_ok, s_rtd_ready, s_rtd_converting;
static uint32_t s_rtd_ms;

static uint32_t now_ms(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

static diag_gate_t gate_now(bool *run_en_low, system_state_t *st)
{
    *run_en_low = ctrl_board_run_en_low();
    *st = state_machine_get_state();
    return diag_gate(*run_en_low, *st);
}

/* Re-checks one override against the live gate and its time; logs an end once. */
static diag_ovr_status_t check(diag_ovr_t *o, const char *what)
{
    bool run_en_low;
    system_state_t st;
    (void)gate_now(&run_en_low, &st);
    diag_ovr_status_t r = diag_ovr_check(o, now_ms(), run_en_low, st);
    if (r >= DIAG_OVR_END_RUN_EN)
        ESP_LOGW(TAG, "%s override %s (state %s): back to auto", what, diag_ovr_status_name(r),
                 state_machine_get_state_string(st));
    return r;
}

static void refused(const char *what, diag_gate_t g)
{
    ESP_LOGW(TAG, "%s %s (RUN_EN low %d, killed %d, state %s)", what, diag_gate_name(g), ctrl_board_run_en_low(),
             ctrl_board_run_en_killed(), state_machine_get_state_string(state_machine_get_state()));
}

/* ---------------------------------------------------------------- overrides (points of use) */
static bool cooling_required = true;
bool diag_console_blower_override(bool *on, bool demand, bool fault, float sink, float coil)
{
    cooling_required = !diag_cooling_allowed(&s_blower, state_machine_get_state(), demand, fault, sink, coil);
    if (cooling_required) return false;
    if (check(&s_blower, "blower") != DIAG_OVR_HELD) return false;
    *on = diag_blower_on(s_blower.pct);
    return true;
}

uint8_t diag_console_facefan_drive(bool *changed)
{
    diag_ovr_status_t r = check(&s_fan, "face fan");
    if (r >= DIAG_OVR_END_RUN_EN) s_fan_changed = true;
    if (changed) *changed = s_fan_changed;
    s_fan_changed = false;
    bool eligible = diag_cooling_allowed(&s_fan, state_machine_get_state(),
                     cooling_required || platform_fan_full_speed_requested(), false,
                     read_heatsink_temperature(), read_coil_temperature());
    if (r == DIAG_OVR_HELD && !eligible) {
        diag_ovr_release(&s_fan);
        if (changed) *changed = true;
        return EMC2301_DRIVE_FULL;
    }
    return r == DIAG_OVR_HELD ? diag_facefan_drive(s_fan.pct) : EMC2301_DRIVE_FULL;
}

/* BENCH requests cross cores through a single slot. Never queue a future start, retry a
 * refused request, or let a second command overwrite a stop. Only the control task owns PWM. */
#if CONFIG_TEMPER_POWER_MODE_BENCH
static portMUX_TYPE s_cmd_mux = portMUX_INITIALIZER_UNLOCKED;
static bench_cmd_t s_cmd;
static uint32_t s_cmd_at;
static bool s_inflight;
static atomic_bool s_qualified;
/* `bench count CONFIRM`: the qualification over and over, one each control tick, drivers off (RUN_EN low). It ends at the first look that does not
 * read as ordered, which latches the fault like any other: how often a sound bridge would have been locked. */
#define BENCH_COUNT_LOOKS 30000u         /* 5 minutes */
#define BENCH_COUNT_NIGHT_LOOKS 2880000u /* 8 hours: fewer than one failure in a million looks, 95 % sure */
static atomic_uint s_count_left;
static unsigned s_count_all;
#if CONFIG_TEMPER_BENCH_EDGE
static edge_order_t s_edge; /* with s_cmd == BENCH_EDGE, under s_cmd_mux */
#define EDGE_WORDS_SCREEN "EDGE TEST: NO COOKING" /* 21 characters, the panel's width */
#define EDGE_WORDS_USAGE "edge q2|q3|q5|q6 50 0|10|20 CONFIRM, then 100 0: one double pulse, one transistor, volts, amps in the 20 uH air coil. No other volts or amps. " \
                         "Before it, with the bus dead: bench qualify CONFIRM. To stop: bench stop"
extern void display_show_message(const char *msg);
#endif
extern bool thermal_bench_cooling_proven(void);
extern bool test_hardware_comparators(void);
extern bool test_rtd_sensor(void);
extern bool test_fan_operation(void);
extern bool thermal_blower_start_permitted(void);

static void submit_bench(bench_cmd_t cmd)
{
    if (cmd == BENCH_NONE) return;
    if (cmd != BENCH_STOP && (s_blower.active || s_fan.active || s_scan.active || s_screen.active ||
                            !ctrl_board_run_en_low())) {
        ESP_LOGW(TAG, "bench refused (busy or gate not low)");
        return;
    }
    uint32_t t = now_ms();
    portENTER_CRITICAL(&s_cmd_mux);
    bool accepted = cmd == BENCH_STOP || (!s_inflight && s_cmd == BENCH_NONE);
    if (accepted) { s_cmd = cmd; s_cmd_at = t; }
    portEXIT_CRITICAL(&s_cmd_mux);
    if (!accepted) ESP_LOGW(TAG, "bench busy, request dropped");
}

bool bench_pwm_qualified(void) { return s_qualified; }

static bool bench_reserved(void)
{
    portENTER_CRITICAL(&s_cmd_mux);
    bool busy = s_inflight || s_cmd != BENCH_NONE || s_qualified || s_count_left;
    portEXIT_CRITICAL(&s_cmd_mux);
    return busy;
}

/* The application proof can change while the start sequence yields with
 * RUN_EN high. In particular a queued stop must prevent pad release. */
bool bench_application_permit(void)
{
    portENTER_CRITICAL(&s_cmd_mux);
    bool stop = s_cmd == BENCH_STOP;
    portEXIT_CRITICAL(&s_cmd_mux);
    return !stop && s_qualified && state_machine_get_state() == STATE_IDLE &&
           !ctrl_board_run_en_killed() && !is_safe_mode_active() && !rtd_service_cal_busy() &&
           state_machine_get_fault() == FAULT_NONE && thermal_bench_cooling_proven() &&
           thermal_blower_start_permitted() && test_fan_operation() &&
           test_hardware_comparators() && test_rtd_sensor();
}

#if CONFIG_TEMPER_BENCH_EDGE
/* EDGE-TEST.md step 2: one typed line, one shot. Returns with everything off. */
static void edge_process(n21_binding_t *b, const edge_order_t *o)
{
    static const char *const Q[EDGE_PADS] = {"Q2", "Q3", "Q5", "Q6"};
    uint32_t cut = 0;
    const edge_result_t r = n21_edge_fire(b, o, true, &cut);
    ESP_LOGW(TAG, "EDGE %s, %u V, %u A: %s", Q[o->pad], (unsigned)EDGE_VOLT[o->volt], (unsigned)EDGE_AMP[o->amp], edge_result_name(r));
    if (r == EDGE_FIRED_CUT) ESP_LOGW(TAG, "EDGE PERMIT fell %lu ns after the first gate command; all off by then or later", (unsigned long)cut);
    if (r == EDGE_FIRED) ESP_LOGI(TAG, "EDGE all off. Read the current before the next shot; %u s at least", (unsigned)(EDGE_WAIT_US / 1000000u));
    if (b->fault) { s_qualified = false; ESP_LOGE(TAG, "EDGE fault: %s", n21_fault_name(b->fault)); }
}
/* Nobody may take this image for the cooker's: on the panel at every moment without a fault, on the console twice a minute. */
static void edge_words_tick(void)
{
    static uint32_t shown, said;
    static bool begun;
    const uint32_t t = now_ms();
    const system_state_t st = state_machine_get_state();
    if (!begun || t - shown >= 500u) {
        shown = t;
        const char *why = st == STATE_INIT && (t / 2000u & 1u) ? power_arm_reason() : NULL; /* STAGE NOT RELEASED and the like in turn with it */
        if (st == STATE_INIT || st == STATE_IDLE) display_show_message(why ? why : EDGE_WORDS_SCREEN);
    }
    if (!begun || t - said >= 30000u) {
        said = t;
        ESP_LOGW(TAG, "IMAGE bench-edge: single hard pulses into an air coil, NOT the cooker's program. No mains, no pan.");
    }
    begun = true;
}
#endif

#if !CONFIG_TEMPER_BENCH_EDGE
static void count_step(n21_binding_t *b, bool allowed)
{
    const unsigned left = s_count_left, done = s_count_all - left;
    const bool good = allowed && n21_bench_qualify(b, true);
    s_count_left = good ? left - 1u : 0u;
    const n21_hw_looks_t k = n21_hw_looks();
    if (!good) ESP_LOGE(TAG, "bench count: %s after %u good looks", allowed ? "a look FAILED" : "stopped, not allowed now", done);
    else if (left == 1u) ESP_LOGI(TAG, "bench count: %u looks, none failed", s_count_all);
    if (!good || left == 1u || done % 6000u == 5999u)
        ESP_LOGI(TAG, "bench count: %u left, slowest pass %lu ns since power-up", (unsigned)s_count_left, (unsigned long)k.slowest_ns);
}
#endif

static void bench_process(bench_cmd_t cmd, uint32_t issued)
{
    n21_binding_t *b = n21_hw_binding();
    if (!b || b->mode != N21_MODE_BENCH) { s_qualified = false; return; }
    if (cmd == BENCH_STOP) { s_qualified = false; s_count_left = 0u; n21_bench_stop(b); return; }
    system_state_t st = state_machine_get_state();
    if (!b->bench_active && cmd == BENCH_NONE && !s_qualified && !s_count_left) return;
    bool ok = (st == STATE_INIT || st == STATE_IDLE) && !ctrl_board_run_en_killed() &&
              !is_safe_mode_active() && !rtd_service_cal_busy() && !b->fault &&
              state_machine_get_fault() == FAULT_NONE && test_hardware_comparators() && test_rtd_sensor();
    if (b->bench_active) {
        /* Expiry lowers PERMIT independently. Retire the session before the generic
         * bus check can interpret that expected falling edge as a trip. */
        if (!ok || st != STATE_IDLE || !thermal_bench_cooling_proven() ||
            !thermal_blower_start_permitted() || !test_fan_operation() ||
            !n21_bench_poll(b) || check_safety_interlocks()) {
            s_qualified = false;
            if (b->bench_active) n21_bench_stop(b);
        }
        return;
    }
    if (s_count_left) { /* any other command ends it, and is not carried out */
#if !CONFIG_TEMPER_BENCH_EDGE
        count_step(b, ok && cmd == BENCH_NONE && ctrl_board_run_en_low());
#endif
        return;
    }
    if (cmd == BENCH_NONE) {
        if (!ok || !ctrl_board_run_en_low()) s_qualified = false;
        return;
    }
    ok = ok && now_ms() - issued <= 100u && ctrl_board_run_en_low();
    if (cmd == BENCH_QUALIFY) {
#if CONFIG_TEMPER_BENCH_EDGE
        if (ok) {
            edge_result_t why;
            ok = n21_edge_qualify(b, true, &why);
            if (!ok) ESP_LOGW(TAG, "EDGE %s", edge_result_name(why));
            ESP_LOGI(TAG, "EDGE read-back: slowest look %lu ns so far, %u allowed", (unsigned long)b->edge_look_ns, EDGE_LOOK_MAX_NS);
        }
#else
        ok = ok && n21_bench_qualify(b, true);
#endif
        s_qualified = ok;
#if !CONFIG_TEMPER_BENCH_EDGE
    } else if (cmd == BENCH_COUNT || cmd == BENCH_COUNT_NIGHT) {
        s_qualified = false;
        s_count_all = cmd == BENCH_COUNT ? BENCH_COUNT_LOOKS : BENCH_COUNT_NIGHT_LOOKS;
        s_count_left = ok ? s_count_all : 0u;
#endif
    } else {
        ok = ok && s_qualified && st == STATE_IDLE && thermal_blower_start_permitted() &&
             thermal_bench_cooling_proven() && test_fan_operation() && !check_safety_interlocks();
#if CONFIG_TEMPER_BENCH_EDGE
        if (cmd == BENCH_EDGE) {
            edge_order_t o = s_edge; /* s_inflight: nobody writes it now */
            if (ok) { edge_process(b, &o); return; }
            ESP_LOGW(TAG, "EDGE %s", edge_result_name(EDGE_NO_IMAGE_STATE));
        }
#endif
        if (cmd == BENCH_RESET) ok = ok && n21_request_interlock_reset(b, true);
        else if (cmd == BENCH_200MS || cmd == BENCH_2S)
            ok = ok && n21_bench_start(b, cmd == BENCH_200MS ? 200u : 2000u, true);
        else ok = false;
    }
    if (!ok) s_qualified = false;
    ESP_LOGI(TAG, "bench request %d %s", (int)cmd, ok ? "accepted" : "refused");
}

void bench_control_tick(void)
{
#if CONFIG_TEMPER_BENCH_EDGE
    edge_words_tick();
#endif
    portENTER_CRITICAL(&s_cmd_mux);
    bench_cmd_t cmd = s_cmd;
    uint32_t issued = s_cmd_at;
    s_cmd = BENCH_NONE;
    s_inflight = cmd != BENCH_NONE;
    portEXIT_CRITICAL(&s_cmd_mux);
    bench_process(cmd, issued);
    portENTER_CRITICAL(&s_cmd_mux);
    s_inflight = false;
    portEXIT_CRITICAL(&s_cmd_mux);
}
#endif

/* ---------------------------------------------------------------- control task */
void diag_console_control_tick(void)
{
    rtd_sample_t s;
    bool ok = rtd_service_latest_sample(&s);
    bool ready = rtd_service_is_ready(), conv = rtd_service_converting();
    uint32_t t = now_ms();
    portENTER_CRITICAL(&s_rtd_mux);
    s_rtd_ok = ok;
    s_rtd_ready = ready;
    s_rtd_converting = conv;
    if (ok) {
        /* A new control tick is not a new conversion. */
        if (s.seq != s_rtd.seq) s_rtd_ms = t;
        s_rtd = s;
    }
    portEXIT_CRITICAL(&s_rtd_mux);
}

/* ---------------------------------------------------------------- I2C */
static const char *i2c_expected(uint8_t a)
{
    return a == CTRL_TCA9555_ADDR ? "TCA9555 U8" : a == EMC2301_I2C_ADDR ? "EMC2301 U52" : NULL;
}

static const char *ack_name(int r) { return r > 0 ? "ACK" : r == 0 ? "NACK" : "bus error/timeout"; }

static void i2c_expected_probe(void)
{
    int r_exp = ctrl_board_i2c_probe(CTRL_TCA9555_ADDR, DIAG_I2C_TIMEOUT_MS);
    int r_fan = ctrl_board_i2c_probe(EMC2301_I2C_ADDR, DIAG_I2C_TIMEOUT_MS);
    ctrl_exp_cache_t c;
    bool valid = ctrl_board_expander(&c);
    uint64_t now = (uint64_t)esp_timer_get_time();
    ctrl_exp_keeper_t k;
    ctrl_board_expander_keeper(&k);
    uint8_t drive = 0;
    emc2301_poll_t fp;
    bool fan_ready = ctrl_board_face_fan_snapshot(&drive, &fp);
    ESP_LOGI(TAG, "i2c 0x%02X TCA9555: %s | cache %s raw 0x%04X age %lu ms | keeper latch_ok %d resets %lu "
                  "restores %lu errors %lu", CTRL_TCA9555_ADDR, ack_name(r_exp),
             valid ? (ctrl_exp_fresh(&c, now, CTRL_EXP_MAX_AGE_US) ? "fresh" : "STALE") : "never read",
             (unsigned)c.raw, valid ? (unsigned long)((now - c.t_us) / 1000u) : 0ul, k.latch_ok,
             (unsigned long)k.resets, (unsigned long)k.restores, (unsigned long)k.errors);
    ESP_LOGI(TAG, "i2c 0x%02X EMC2301: %s | %s, drive %u, read back %u, tach %u", EMC2301_I2C_ADDR, ack_name(r_fan),
             fan_ready ? "programmed" : "NOT programmed (its watchdog runs the fan at 100 %)", (unsigned)drive,
             (unsigned)fp.drive, (unsigned)fp.tach_count);
}

static void scan_start(void)
{
    memset(&s_scan, 0, sizeof s_scan);
    s_scan.active = true;
    s_scan.next = DIAG_I2C_SCAN_FIRST;
    ESP_LOGI(TAG, "i2c scan 0x%02X..0x%02X, %u per tick, %d ms per probe", DIAG_I2C_SCAN_FIRST,
             DIAG_I2C_SCAN_LAST, DIAG_SCAN_PER_TICK, DIAG_I2C_TIMEOUT_MS);
}

/* A slice per monitor tick, outside the food-probe hold, so no tick stalls and the control task's 10 ms
 * expander poll waits at most one probe (~0.1 ms at 100 kHz) for the bus. */
static void scan_step(void)
{
    if (!s_scan.active) return;
    bool run_en_low;
    system_state_t st;
    diag_gate_t g = gate_now(&run_en_low, &st);
    if (g != DIAG_GATE_OK) {
        s_scan.active = false;
        ESP_LOGW(TAG, "i2c scan aborted at 0x%02X: %s", s_scan.next, diag_gate_name(g));
        return;
    }
    for (unsigned i = 0; i < DIAG_SCAN_PER_TICK && s_scan.next <= DIAG_I2C_SCAN_LAST; i++, s_scan.next++) {
        uint8_t a = s_scan.next;
        int r = ctrl_board_i2c_probe(a, DIAG_I2C_TIMEOUT_MS);
        const char *exp = i2c_expected(a);
        if (r > 0) {
            s_scan.acks++;
            s_scan.err_run = 0;
            if (!exp) s_scan.unexpected++;
            ESP_LOGI(TAG, "i2c 0x%02X ACK %s", a, exp ? exp : "UNEXPECTED");
        } else if (r == 0) {
            s_scan.err_run = 0;
            if (exp) ESP_LOGW(TAG, "i2c 0x%02X NACK: expected %s MISSING", a, exp);
        } else {
            s_scan.errors++;
            ESP_LOGW(TAG, "i2c 0x%02X bus error/timeout%s%s", a, exp ? ": expected " : "", exp ? exp : "");
            if (++s_scan.err_run >= DIAG_SCAN_MAX_ERRRUN) {
                s_scan.active = false;
                ESP_LOGE(TAG, "i2c scan aborted: %u bus errors in a row (SDA/SCL stuck? pull-ups?)", s_scan.err_run);
                return;
            }
        }
    }
    if (s_scan.next > DIAG_I2C_SCAN_LAST) {
        s_scan.active = false;
        ESP_LOGI(TAG, "i2c scan done: %u ACK (%u unexpected), %u bus errors; expected 0x%02X TCA9555, 0x%02X EMC2301",
                 s_scan.acks, s_scan.unexpected, s_scan.errors, CTRL_TCA9555_ADDR, EMC2301_I2C_ADDR);
    }
}

/* ---------------------------------------------------------------- status */
static const char *food_name(rtd_food_state_t s)
{
    switch (s) {
    case RTD_FOOD_OK: return "ok";
    case RTD_FOOD_UNPLUGGED: return "unplugged";
    case RTD_FOOD_OPEN_LEAD: return "open lead";
    case RTD_FOOD_INPUT_FAULT: return "input fault";
    case RTD_FOOD_NO_READING: return "no reading";
    case RTD_FOOD_LINK_STUCK: return "link stuck";
    default: return "?";
    }
}

static const char *blw_pg_name(ctrl_blw_pg_t p)
{
    return p == CTRL_BLW_PG_PRESENT ? "present" : p == CTRL_BLW_PG_ABSENT ? "ABSENT" : "unknown";
}

static const char *blower_diag_name(blower_diag_t d)
{
    switch (d) {
    case BLOWER_DIAG_OK: return "ok";
    case BLOWER_DIAG_STALL: return "STALL";
    case BLOWER_DIAG_PS3_ABSENT: return "PS3 ABSENT";
    case BLOWER_DIAG_BLOWER_FAILED: return "BLOWER FAILED";
    default: return "?";
    }
}

static void print_ovr(const char *what, const diag_ovr_t *o, uint32_t now)
{
    if (o->active)
        ESP_LOGI(TAG, "  %s override %u %%, %lu s left", what, (unsigned)o->pct,
                 (unsigned long)(diag_ovr_remaining_ms(o, now) / 1000u));
}

static void status_dump(void)
{
    uint32_t now = now_ms();
    system_state_t st = state_machine_get_state();
    fault_code_t f = state_machine_get_fault();
#if CONFIG_TEMPER_POWER_HW_BINDING && CONFIG_TEMPER_POWER_MODE_INHIBITED
    const char *mode = "INHIBITED";
#else
    const char *mode = "OTHER";
#endif
    ESP_LOGI(TAG, "state %s, fault %s (%d) | RUN_EN low %d, killed %d | least free stack: monitor %u B, control %u B | mode %s",
             state_machine_get_state_string(st), state_machine_get_fault_string(f), (int)f, ctrl_board_run_en_low(),
             ctrl_board_run_en_killed(), (unsigned)uxTaskGetStackHighWaterMark(NULL), (unsigned)uxTaskGetStackHighWaterMark(xTaskGetHandle("control")), mode);

    /* TCA9555 U8 (0x20): the control task's cached input snapshot, decoded; F5 keeper counters. */
    ctrl_exp_cache_t c;
    bool valid = ctrl_board_expander(&c);
    uint64_t t_us = (uint64_t)esp_timer_get_time();
    ctrl_exp_inputs_t in = ctrl_exp_decode(c.raw);
    ctrl_exp_keeper_t k;
    ctrl_board_expander_keeper(&k);
    ESP_LOGI(TAG, "TCA9555 0x20 raw 0x%04X %s age %lu ms | rail_ok %d sup_run_ok %d rtd_drdy %d latched_fault %d "
                  "rtd_fault %d hs_fault %d coil_fault %d blw_pg %s",
             (unsigned)c.raw, valid ? (ctrl_exp_fresh(&c, t_us, CTRL_EXP_MAX_AGE_US) ? "fresh" : "STALE") : "NEVER READ",
             valid ? (unsigned long)((t_us - c.t_us) / 1000u) : 0ul, in.rail_ok, in.sup_run_ok, in.rtd_drdy,
             in.latched_fault, in.rtd_fault, in.hs_fault, in.coil_fault,
             blw_pg_name(ctrl_exp_blw_pg(&c, t_us, CTRL_EXP_MAX_AGE_US)));
    ESP_LOGI(TAG, "TCA9555 keeper (F5): latch_ok %d resets %lu restores %lu errors %lu fan_off %d", k.latch_ok,
             (unsigned long)k.resets, (unsigned long)k.restores, (unsigned long)k.errors, k.fan_off);

    /* Pan RTD (MAX31865, control task's sample) and its CR-2 calibration. */
    rtd_sample_t r;
    bool r_ok, r_ready, r_conv;
    uint32_t r_ms;
    portENTER_CRITICAL(&s_rtd_mux);
    r = s_rtd;
    r_ok = s_rtd_ok;
    r_ready = s_rtd_ready;
    r_conv = s_rtd_converting;
    r_ms = s_rtd_ms;
    portEXIT_CRITICAL(&s_rtd_mux);
    float gain = 1.0f;
    rtd_cal_reject_t why = RTD_CAL_REJECT_NONE;
    rtd_cal_state_t cs = rtd_service_cal_state(RTD_CAL_CH_PAN, &gain, &why);
    ESP_LOGI(TAG, "pan RTD: %s%s, %.2f C, %.3f ohm, code %u, 07h 0x%02X, spi %d, seq %lu, age %lu ms | cal %s%s%s gain "
                  "%.7f",
             r_ok ? "sample" : "NO SAMPLE", r_ready ? (r_conv ? " (converting)" : " (fault cycle)") : " (service STOPPED)",
             (double)r.t_c, (double)r.r_ohm, (unsigned)r.code, (unsigned)r.fault_status, r.spi_ok,
             (unsigned long)r.seq, (unsigned long)(now - r_ms), rtd_cal_state_name(cs),
             cs == RTD_CAL_REJECTED ? " " : "", cs == RTD_CAL_REJECTED ? rtd_cal_reject_name(why) : "", (double)gain);

    float food_c = NAN;
    rtd_food_state_t food = food_rtd_read(&food_c);
    float rim_c = NAN, bay_c = NAN;
    bool rim_cold_or_open = false;
    bool rim_ok = read_rim_temperature_status(&rim_c, &rim_cold_or_open);
    bool bay_ok = read_bay_temperature(&bay_c);
    float fascia_c = NAN;
    bool fascia_ok = platform_ui_fascia_temperature(&fascia_c);
    bool sink_low = false, coil_low = false;
    float sink_c = read_heatsink_temperature_status(&sink_low);
    float coil_c = read_coil_temperature_status(&coil_low);
    float probe_c = NAN;
    rtd_food_state_t probe = platform_ui_food_state(&probe_c);
    ESP_LOGI(TAG, "food probe (panel): %s %.2f C", food_name(probe), (double)probe_c);
    ESP_LOGI(TAG, "controller J9 (kept free): %s %.2f C | sink %s %.1f C, coil %s %.1f C, rim %s %.1f C, bay %s %.1f C | fascia TMP122 "
                  "%s %.2f C",
             food_name(food), (double)food_c,
             sink_low ? "cold/open" : (isfinite(sink_c) ? "ok" : "invalid"), (double)sink_c,
             coil_low ? "cold/open" : (isfinite(coil_c) ? "ok" : "invalid"), (double)coil_c,
             rim_ok ? "ok" : (rim_cold_or_open ? "cold/open" : "no reading"), (double)rim_c,
             bay_ok ? "ok" : "no reading", (double)bay_c, fascia_ok ? "ok" : "no reading", (double)fascia_c);
#if CONFIG_TEMPER_POWER_HW_BINDING
    float mv[N21_THERMAL_COUNT];
    if (n21_hw_thermal_mv(mv, 50000u))
        ESP_LOGI(TAG, "NTC ADC mV: hs %.1f, coil %.1f, bay %.1f, rim %.1f", (double)mv[N21_THERMAL_HS],
                 (double)mv[N21_THERMAL_COIL], (double)mv[N21_THERMAL_BAY], (double)mv[N21_THERMAL_RIM]);
    else
        ESP_LOGW(TAG, "NTC ADC mV: no fresh ADC frame (n21_hw not running?)");
#else
    ESP_LOGI(TAG, "NTC ADC mV: n/a (CONFIG_TEMPER_POWER_HW_BINDING off: sink/coil/rim/bay have no reading)");
#endif

    board_watch_out_t w;
    thermal_board_watch_snapshot(&w);
    ESP_LOGI(TAG, "U15: supply %.0f mV, 15 V input %.2f V, air over the board %.1f C (power cap %u %%), heatsink %.1f C%s, coil %.1f C%s, box %s",
             (double)w.supply_mv, (double)w.v15_v, (double)w.air_c, (unsigned)w.cap_pct, (double)w.sink.temp_c, w.sink.differ ? " DIFFERS" : "",
             (double)w.coil.temp_c, w.coil.differ ? " DIFFERS" : "", board_watch_stop(&w) ? board_watch_stop(&w) : "ok");

    /* L3 blower (J10) as the last monitor tick applied it; C51 face fan (J15, EMC2301). */
    diag_blower_snap_t b;
    thermal_blower_snapshot(&b);
    ESP_LOGI(TAG, "fan J10: %s, supply %s, write %s, tach %s %.0f rpm, %s, power cap %u %%%s%s",
             b.valid ? "ticking" : "NO TICK YET", b.on ? "on" : "OFF (FAN_OFF)", b.write_ok ? "ok" : "FAILED", b.tach_ok ? "ok" : "FAILED", (double)b.rpm,
             blower_diag_name(b.diag), (unsigned)b.power_cap_pct, b.full_speed_floor ? ", SM full-speed floor" : "",
             b.override ? ", DIAG OVERRIDE" : "");
    print_ovr("blower", &s_blower, now);
    uint8_t drive_cmd = 0;
    emc2301_poll_t fp;
    bool fan_ready = ctrl_board_face_fan_snapshot(&drive_cmd, &fp);
    ESP_LOGI(TAG, "face fan J15: %s, drive cmd %u, read back %u, tach %u, wd_expired %d drive_fail %d spin_fail %d%s",
             fan_ready ? "programmed" : "NOT PROGRAMMED", (unsigned)drive_cmd, (unsigned)fp.drive,
             (unsigned)fp.tach_count, fp.watchdog_expired, fp.drive_fail, fp.spin_fail,
             s_fan.active ? ", DIAG OVERRIDE" : "");
    print_ovr("face fan", &s_fan, now);

    platform_ui_diag_t u;
    bool present = platform_ui_diag(&u);
    ESP_LOGI(TAG, "UI: %s, knob %s%s, buttons (1 = pressed) START %d STOP %d BACK %d", present ? "present" : "ABSENT",
             knob_state_name(u.knob), u.pushed ? " pushed" : "", (u.inputs & UI_BIT_BTN_START) == 0,
             (u.inputs & UI_BIT_BTN_STOP) == 0, (u.inputs & UI_BIT_BTN_BACK) == 0);
}

/* Bring-up readings (components/power/BENCH-S57.md). Read-only; allowed during a bench session. */
static void power_dump(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) {
        ESP_LOGW(TAG, "power: binding not started");
        return;
    }
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    uint64_t now = (uint64_t)esp_timer_get_time();
    n21_status_rb_t s = {0};
    bool ok = b->ops.read_status != NULL && b->ops.read_status(b->ops.ctx, &s);
    bool bias = false;
    bool bias_ok = b->ops.read_bias_good != NULL && b->ops.read_bias_good(b->ops.ctx, &bias);
    ESP_LOGI(TAG, "power: %s, fault %s, reading %s age %lu ms | VBUS %.1f mV = %.1f V | CT_MON %.1f mV = %.2f A | tank "
                  "%.2f A rms | v3v3 %.3f V",
             b->mode == N21_MODE_INHIBITED ? "INHIBITED" : (b->mode == N21_MODE_BENCH ? "BENCH" : "COMMISSIONED"),
             n21_fault_name(t.fault), t.sample_us == 0 ? "NONE" : (t.sample_invalid ? "INVALID" : "ok"),
             t.sample_us == 0 || now < t.sample_us ? 0ul : (unsigned long)((now - t.sample_us) / 1000u),
             (double)t.vbus_mv, (double)t.bus_v, (double)t.ct_mon_mv, (double)t.ct_mon_a, (double)t.tank_rms_a,
             (double)t.v3v3);
    if (b->cfg.wall_sensor) {
        static const char *const WALL[] = {"no data", "ok", "unplugged or shorted", "off the scale"};
        ESP_LOGI(TAG, "power: wall current %.2f A rms (%s), before trim %.2f A, own estimate at most %.2f A", (double)t.wall_a,
                 WALL[t.wall_state], (double)t.wall_raw_a, (double)t.last_half.est.inlet_bound_a);
    }
    if (t.phase_meas_us == 0 || now < t.phase_meas_us)
        ESP_LOGI(TAG, "power: phase n/a (never measured: needs a session and %.1f A rms)", (double)b->cfg.cos_phi_min_current_a);
    else
        ESP_LOGI(TAG, "power: phase %.1f deg, measured %lu ms ago", (double)(t.phase_meas_rad * 57.29578f),
                 (unsigned long)((now - t.phase_meas_us) / 1000u));
    ESP_LOGI(TAG, "power: status %s | PERMIT %d BUS_FAULT %d latch_ok %d rail_ok %d sup_run_ok %d trip_input %d BIAS_GOOD %s"
                  " | RUN_EN %d pads %d session %d | VBUS record %s",
             ok ? "fresh" : "STALE", s.permit_rb, s.bus_fault, s.latch_ok, s.rail_ok, s.sup_run_ok, s.trip_input,
             bias_ok ? (bias ? "1" : "0") : "?", t.gate_on, t.pads_live, t.bench_active,
             n21_vbus_qualified(&b->cfg) ? "entered" : "NOT ENTERED");
    unsigned cm = n21_hw_cm_seen();
    ESP_LOGI(TAG, "power: current-direction trips since power-up: A high %s, A low %s", cm & 1u ? "YES" : "none seen",
             cm & 2u ? "YES" : "none seen");
    const n21_hw_looks_t k = n21_hw_looks();
    ESP_LOGI(TAG, "power: bridge read-back since power-up: %lu looks at the pads, %lu without their edges; %lu at the tank current's zero, %lu "
                  "without one; slowest pass %lu ns (over a half period, 8300 at 60 kHz, edges are lost)",
             (unsigned long)k.pads, (unsigned long)k.pads_lost, (unsigned long)k.ct, (unsigned long)k.ct_lost, (unsigned long)k.slowest_ns);
#if CONFIG_TEMPER_POWER_MODE_BENCH
    ESP_LOGI(TAG, "power: bench qualified %d, cooling proven %d, start frequency %lu Hz", bench_pwm_qualified(),
             thermal_bench_cooling_proven(), (unsigned long)b->cfg.freq.f_max_hz);
#endif
#else
    ESP_LOGI(TAG, "power: n/a (CONFIG_TEMPER_POWER_HW_BINDING off)");
#endif
}

static void stage_dump(void)
{
    static const char *const K2[] = {"open, waiting", "closed, 24 V rising", "closed", "closed, judging the stage", "open for good"};
    static const char *const WHY[] = {"-", "24 V with K2 open", "no 24 V", "24 V there, BUS_FAULT stands"};
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) { ESP_LOGI(TAG, "stage: n/a (binding not started)"); return; }
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    ESP_LOGI(TAG, "stage: %s | K2 %s, last failure %s, closed %lu times | verdict writes %lu", n21_fault_name(t.fault), K2[t.k2],
             WHY[t.k2_why], (unsigned long)t.k2_closings, (unsigned long)t.stage_writes);
}

static void ui_dump(void)
{
    platform_ui_diag_t u;
    bool present = platform_ui_diag(&u);
    ESP_LOGI(TAG, "UI board: %s | MCP23S08 raw %s0x%02X debounced 0x%02X: START %d STOP %d BACK %d (1 = pressed), "
                  "TMAG ALERT %d | resets %lu",
             present ? "present" : "ABSENT", u.raw_ok ? "" : "(no read) ", (unsigned)u.raw_inputs, (unsigned)u.inputs,
             (u.inputs & UI_BIT_BTN_START) == 0, (u.inputs & UI_BIT_BTN_STOP) == 0, (u.inputs & UI_BIT_BTN_BACK) == 0,
             (u.raw_inputs & UI_BIT_TMAG_ALERT) == 0, (unsigned long)u.exp_resets);
    float mag = sqrtf(u.x_mt * u.x_mt + u.y_mt * u.y_mt + u.z_mt * u.z_mt);
    ESP_LOGI(TAG, "TMAG5170: %s, last set %s x %.2f y %.2f z %.2f mT |B| %.2f mT SET_COUNT %u age %lu ms | init %lu "
                  "sets %lu bad %lu retry %lu last err %s",
             u.tmag_ready ? "ready" : "NOT READY", u.tmag_have_set ? "" : "(none)", (double)u.x_mt, (double)u.y_mt,
             (double)u.z_mt, (double)mag, (unsigned)u.set_count, (unsigned long)u.set_age_ms,
             (unsigned long)u.tmag_n_init, (unsigned long)u.tmag_n_sets, (unsigned long)u.tmag_n_bad,
             (unsigned long)u.tmag_n_retry, tmag5170_err_name((tmag5170_err_t)u.tmag_last_err));
    ESP_LOGI(TAG, "knob %s%s, pending steps %d | TMP122 %s %.2f C%s (ok %lu fail %lu) | test screen %s",
             knob_state_name(u.knob), u.pushed ? " pushed" : "", (int)u.enc_steps,
             u.fascia_valid ? "ok" : "no reading", (double)u.fascia_c,
             (u.fascia_have && !u.fascia_valid) ? " STALE" : "", (unsigned long)u.fascia_n_ok,
             (unsigned long)u.fascia_n_fail, u.test_screen ? "up" : "off");
}

/* ---------------------------------------------------------------- line dispatch (monitor task) */
static void set_override(diag_ovr_t *o, const diag_cmd_t *c, const char *what)
{
    uint32_t now = now_ms();
    if (c->release) {
        bool was = o->active;
        diag_ovr_release(o);
        ESP_LOGI(TAG, "%s: auto%s", what, was ? " (override released)" : "");
        return;
    }
    bool run_en_low;
    system_state_t st;
    (void)gate_now(&run_en_low, &st);
    if (st != STATE_IDLE || cooling_required || platform_fan_full_speed_requested()) {
        diag_ovr_release(o);
        ESP_LOGW(TAG, "%s override refused, automatic cooling required", what);
        return;
    }
    diag_gate_t g = diag_ovr_start(o, c->pct, DIAG_OVR_TIMEOUT_MS, now, run_en_low, st);
    if (g != DIAG_GATE_OK) {
        refused(what, g);
        return;
    }
    s_live_log_ms = now; /* first live line a second from now */
    ESP_LOGI(TAG, "%s override %u %% for %lu s (\"diag %s auto\" ends it)", what, (unsigned)o->pct,
             (unsigned long)(DIAG_OVR_TIMEOUT_MS / 1000u), o == &s_blower ? "blower" : "facefan");
}

bool diag_console_line(const char *line, bool overflow)
{
#if CONFIG_TEMPER_BENCH_EDGE
    if (strncmp(line, "edge", 4) == 0) {
        edge_order_t o;
        if (!edge_parse(line, overflow, &o)) {
            ESP_LOGW(TAG, "%s", EDGE_WORDS_USAGE);
        } else {
            portENTER_CRITICAL(&s_cmd_mux);
            const bool free_now = !s_inflight && s_cmd == BENCH_NONE;
            if (free_now) s_edge = o;
            portEXIT_CRITICAL(&s_cmd_mux);
            if (free_now) submit_bench(BENCH_EDGE);
            else ESP_LOGW(TAG, "bench busy, request dropped");
        }
        return true;
    }
    if (strncmp(line, "bench start", 11) == 0) {
        ESP_LOGW(TAG, "bench-edge has no running bridge. %s", EDGE_WORDS_USAGE);
        return true;
    }
#endif
#if CONFIG_TEMPER_POWER_MODE_BENCH
    if (strncmp(line, "bench ", 6) == 0) {
        submit_bench(bench_parse(line, overflow));
        return true;
    }
#endif
    diag_cmd_t c;
    diag_cmd_kind_t k = diag_cmd_parse(line, &c);
    if (k == DIAG_CMD_NONE) return false;
    if (overflow) k = DIAG_CMD_INVALID; /* a truncated line never runs */
#if CONFIG_TEMPER_POWER_MODE_BENCH
    if (diag_cmd_gated(&c) && bench_reserved()) {
        ESP_LOGW(TAG, "diagnostic drive refused while BENCH is pending or qualified");
        return true;
    }
#endif
    bool run_en_low;
    system_state_t st;
    diag_gate_t g;
    switch (k) {
    case DIAG_CMD_HELP: ESP_LOGI(TAG, "%s", diag_cmd_usage()); break;
    case DIAG_CMD_STATUS: status_dump(); break;
    case DIAG_CMD_POWER: power_dump(); break;
    case DIAG_CMD_UI: ui_dump(); break;
    case DIAG_CMD_I2C:
    case DIAG_CMD_I2C_SCAN:
        if ((g = gate_now(&run_en_low, &st)) != DIAG_GATE_OK) {
            refused(k == DIAG_CMD_I2C ? "i2c" : "i2c scan", g);
        } else if (k == DIAG_CMD_I2C) {
            i2c_expected_probe();
        } else if (s_scan.active) {
            ESP_LOGW(TAG, "i2c scan already running (at 0x%02X)", s_scan.next);
        } else {
            scan_start();
        }
        break;
    case DIAG_CMD_UI_TEST:
        (void)gate_now(&run_en_low, &st);
        g = diag_ovr_start(&s_screen, 0, DIAG_UI_TEST_MS, now_ms(), run_en_low, st);
        if (g != DIAG_GATE_OK) {
            refused("ui test", g);
            break;
        }
        buzzer_beep(DIAG_UI_TEST_BEEP_MS);
        platform_ui_diag_screen(DIAG_UI_TEST_MS);
        ESP_LOGI(TAG, "ui test: %u ms beep, test screen for %lu s%s", (unsigned)DIAG_UI_TEST_BEEP_MS,
                 (unsigned long)(DIAG_UI_TEST_MS / 1000u), platform_ui_present() ? "" : " (UI board ABSENT)");
        break;
    case DIAG_CMD_FOOD_ICE:
    case DIAG_CMD_FOOD_CLEAR:
        if ((g = gate_now(&run_en_low, &st)) != DIAG_GATE_OK) refused("food", g);
        else if (power_stage_armed()) ESP_LOGW(TAG, "food: REFUSED: it is written to flash. Switch off and on, and do it before START or BACK");
        else platform_ui_food_ice(k == DIAG_CMD_FOOD_ICE); /* the UI task answers */
        break;
    case DIAG_CMD_BLOWER: set_override(&s_blower, &c, "blower"); break;
    case DIAG_CMD_FACEFAN:
        set_override(&s_fan, &c, "face fan");
        s_fan_changed = true; /* apply (or release) at once, not at the next 1 s service */
        break;
    case DIAG_CMD_STAGE: stage_dump(); break;
    case DIAG_CMD_STAGE_REPAIRED:
        if ((g = gate_now(&run_en_low, &st)) != DIAG_GATE_OK) refused("stage repaired", g);
        else if (n21_stage_repaired(n21_hw_binding(), c.replaced))
            ESP_LOGW(TAG, "stage: stored as sound. Switch off and on: K2 stays open until then");
        else
            ESP_LOGW(TAG, "stage: REFUSED. Not stored, or the stage was on in this session: unplug and repair first. After POWER STAGE FAILED, "
                          "once Q2, Q3, Q5, Q6 were measured and the bad ones replaced: diag stage repaired REPLACED");
        break;
    case DIAG_CMD_INVALID:
    default: ESP_LOGW(TAG, "usage: %s", diag_cmd_usage()); break;
    }
    return true;
}

/* ---------------------------------------------------------------- monitor tick */
void diag_console_tick(void)
{
    (void)check(&s_blower, "blower");
    if (check(&s_fan, "face fan") >= DIAG_OVR_END_RUN_EN) s_fan_changed = true;
    if (check(&s_screen, "ui test screen") >= DIAG_OVR_END_RUN_EN) platform_ui_diag_screen(0);
    scan_step();

    uint32_t now = now_ms();
    if ((s_blower.active || s_fan.active) && now - s_live_log_ms >= 1000u) {
        s_live_log_ms = now;
        if (s_blower.active) {
            diag_blower_snap_t b;
            thermal_blower_snapshot(&b);
            ESP_LOGI(TAG, "blower override %u %%: supply %s, tach %.0f rpm, %s, %lu s left",
                     (unsigned)s_blower.pct, b.on ? "on" : "OFF",
                     (double)b.rpm, blower_diag_name(b.diag),
                     (unsigned long)(diag_ovr_remaining_ms(&s_blower, now) / 1000u));
        }
        if (s_fan.active) {
            uint8_t drive_cmd = 0;
            emc2301_poll_t fp;
            bool ready = ctrl_board_face_fan_snapshot(&drive_cmd, &fp);
            ESP_LOGI(TAG, "face fan override %u %%: drive %u (read back %u), tach %u, %s, %lu s left",
                     (unsigned)s_fan.pct, (unsigned)drive_cmd, (unsigned)fp.drive, (unsigned)fp.tach_count,
                     ready ? "programmed" : "NOT PROGRAMMED", (unsigned long)(diag_ovr_remaining_ms(&s_fan, now) / 1000u));
        }
    }
}
