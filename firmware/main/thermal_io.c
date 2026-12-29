/**
 * @file thermal_io.c
 * @brief Target glue for the thermal inputs and the J10 blower (ESP-IDF only).
 *
 * Every decision is in components/control/thermal_mgmt.c (host-tested); this file only moves
 * values between the ADC frames, the expander, the LEDC / PCNT drivers and those functions.
 *
 * - NTC readings (HS, COIL, RIM): the native-21 binding's continuous ADC1 pattern keeps per-frame
 *   means (n21_hw_thermal_mv). Without CONFIG_TEMPER_POWER_HW_BINDING there is no reading: the
 *   heatsink and coil read NaN (the state machine's over-temperature interlock trips on NaN and
 *   the fan law runs full speed) and the rim reads invalid (no rim cap; the pan RTD still caps).
 *   A reading is used only after the C29 input RC has settled (ntc_input_settled(); the MCU runs
 *   from v3v3, so time since boot is a lower bound on time since the rail came up).
 * - Sensor plausibility (coordinator 2026-10-12): the state handlers latch rim / coil sensor faults
 *   (thermal_plaus_t) and hand them here; a coil-sensor fault clamps the native-21 tank ceiling to
 *   COIL_SENSOR_FAULT_TANK_MAX_A (17.5 A) and runs the blower at full speed.
 * - Blower (DECISIONS C28): thermal_blower_tick(), every MONITOR tick (100 ms): fan law -> FAN_OFF
 *   and the GPIO46 duty (duty 0 = full speed), FG tach -> rpm -> stall detector, and the tank
 *   power cap min(coil derate, stall derate) that thermal_power_cap_pct() hands the state
 *   handlers. is_fan_running() is false once the stall detector has stopped the tank (the blower
 *   failed and the sink or coil kept rising), which the state machine latches as FAULT_FAN_FAILURE.
 * - Blower supply inlet allowance (stage 16, power/blower_aux.h): between the fan law and the
 *   hardware, blower_aux_step() schedules PS3's inlet allowance from the commanded drive and hands
 *   it to the native-21 binding (n21_set_aux_allowance()) BEFORE the blower write; a speed-up is
 *   held until its allowance is in force, a fault or unknown state goes at once at the worst case.
 *   The stall detector runs on the state actually applied (blower_ctrl_finish()).
 * - Blower supply PS3 (stage 16, DECISIONS C33): BLW_PG on expander P16, debounced by the expander
 *   poll. blower_ctrl_supply() labels a stall "PS3 absent" (BLW_PG 0) or "blower failed" (BLW_PG 1)
 *   for thermal_blower_diag(), and thermal_blower_start_permitted() is false while PS3 is absent
 *   (the state handlers refuse to start heating). The derate is the stall path's either way.
 */
#include <math.h>
#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#include "sdkconfig.h"
#include "config.h"
#include "controller_board.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "../components/control/thermal_mgmt.h"
#include "../components/control/box_fans.h"
#include "blower_aux.h"
#include "platform_logic.h"
#include "platform/platform_esp32.h"
#include "diag_console.h"
#include "diag_cmd.h"
#if CONFIG_TEMPER_POWER_HW_BINDING
#include "n21_hw.h"
#endif

static const char *TAG = "thermal_io";

/* Two control ticks: the ADC task refreshes the thermal means every frame (< 1 ms). */
#define THERMAL_MAX_AGE_US 20000u
#define BLOWER_TICK_S      0.1f

static uint32_t ms_since_boot(void) { return (uint32_t)(esp_timer_get_time() / 1000); }

/* NTC_OK and (for HS / COIL) NTC_BELOW_RANGE give a temperature; the latter is the ADC range
 * floor (nominal: sink about -4 C, coil about 8 C). It cannot establish cooling or continuity.
 * Preserve the flag for the blower, plausibility check, recovery and BENCH interlocks. */
static bool read_ntc(unsigned idx, const ntc_channel_t *ch, bool below_range_ok, float *temp_c,
                     bool *below_range)
{
    *temp_c = NAN;
    if (below_range) *below_range = false;
#if CONFIG_TEMPER_POWER_HW_BINDING
    if (!ntc_input_settled(ch, ms_since_boot())) return false;
    float mv[N21_THERMAL_COUNT];
    if (!n21_hw_thermal_mv(mv, THERMAL_MAX_AGE_US)) return false;
    float t = NAN;
    ntc_status_t st = ntc_channel_temp_c(ch, mv[idx], &t);
    if (below_range) *below_range = st == NTC_BELOW_RANGE || st == NTC_OPEN; /* cold or open */
    if (st == NTC_OK || (below_range_ok && st == NTC_BELOW_RANGE)) {
        *temp_c = t;
        return true;
    }
    return false;
#else
    (void)idx;
    (void)ch;
    (void)below_range_ok;
    return false;
#endif
}

#if CONFIG_TEMPER_POWER_HW_BINDING
#define IDX_HS   N21_THERMAL_HS
#define IDX_COIL N21_THERMAL_COIL
#define IDX_RIM  N21_THERMAL_RIM
#define IDX_BAY  N21_THERMAL_BAY
#else
#define IDX_HS   0u
#define IDX_COIL 0u
#define IDX_RIM  0u
#define IDX_BAY  0u
#endif

/* The rim has no hardware open detect: below range (cold, or open) is "no rim reading", and the
 * state handlers' plausibility check (thermal_plaus_t) latches a rim-sensor fault when it lasts
 * while the pan RTD reads hot. */
bool read_rim_temperature_status(float *temp_c, bool *cold_or_open)
{
    return read_ntc(IDX_RIM, &THERMAL_NTC_RIM, false, temp_c, cold_or_open);
}

bool read_rim_temperature(float *temp_c)
{
    return read_rim_temperature_status(temp_c, NULL);
}

float read_heatsink_temperature_status(bool *below_range)
{
    float t;
    (void)read_ntc(IDX_HS, &THERMAL_NTC_SINK, true, &t, below_range);
    return t;
}

float read_coil_temperature_status(bool *below_range)
{
    float t;
    (void)read_ntc(IDX_COIL, &THERMAL_NTC_COIL, true, &t, below_range);
    return t;
}

/* C51 bay NTC (J14). No hardware open detect: false (open, shorted, below range or no ADC frame) is
 * "no bay reading", which a consumer must treat as a hot bay. */
bool read_bay_temperature(float *temp_c)
{
#if CONFIG_TEMPER_POWER_WALL_SENSOR
    *temp_c = NAN; /* s59: J14 carries the wall-current sensor */
    return false;
#else
    return read_ntc(IDX_BAY, &THERMAL_NTC_BAY, false, temp_c, NULL);
#endif
}

float read_heatsink_temperature(void) { return read_heatsink_temperature_status(NULL); }
float read_coil_temperature(void) { return read_coil_temperature_status(NULL); }

/* ---------------------------------------------------------------- blower */
static blower_ctrl_t s_blower;
static bool s_blower_init;
static blower_aux_cfg_t s_aux_cfg;
static blower_aux_t s_aux;
static bool s_blower_write_ok; /* last LEDC / FAN_OFF write took effect; false until the first */
/* Cross-core handoff. Until the first tick the cap is zero. */
static _Atomic uint8_t s_power_cap_pct;
static atomic_bool s_blower_failed;
#if CONFIG_TEMPER_BENCH_COOKER
static box_fan_watch_t s_right_fan, s_left_fan; /* J15 and J10: no good reading, no start; a stale one ends heating */
static bool both_fans(bool (*ok)(const box_fan_watch_t *, int64_t))
{
    int64_t now = esp_timer_get_time() / 1000;
    return ok(&s_right_fan, now) && ok(&s_left_fan, now);
}
static box_fans_t s_box_fans = {.speed = 1.0f, .judged = BOX_FAN_MIN};

float thermal_box_fan_speed(void) { return s_box_fans.speed; }   /* both: monitor task only */
float thermal_box_fan_judged(void) { return s_box_fans.judged; }

/* Coil and wall current for the fans: 0 with the gates off, NaN when heating and no half cycle has closed since the last tick. */
static void box_fan_currents(float *tank_a, float *wall_a)
{
    *tank_a = *wall_a = NAN;
#if CONFIG_TEMPER_POWER_HW_BINDING
    static uint32_t seen;
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    bool fresh = t.have_half && t.halves_ok != seen;
    seen = t.halves_ok;
    if (!t.gate_on) {
        *tank_a = *wall_a = 0.0f;
    } else if (fresh) {
        *tank_a = t.last_half.est.tank_rms_a;
        *wall_a = t.last_half.est.i_ps_a;
    }
#endif
}
#endif
/* Stage 16 (C33): BLW_PG diagnosis and the heating start interlock. Single words, as above. Until
 * the first tick BLW_PG is UNKNOWN, which does not block a start (the 0 % cap above holds the tank
 * off until then anyway). */
static _Atomic blower_diag_t s_blower_diag = BLOWER_DIAG_OK;
static atomic_bool s_start_permitted = true;
/* Latched by the state handlers' plausibility check (control task). */
static atomic_bool s_rim_sensor_fault, s_coil_sensor_fault;
static diag_blower_snap_t s_snap; /* bench console (diag status), monitor task only */

void thermal_set_sensor_faults(bool rim_fault, bool coil_fault)
{
    s_rim_sensor_fault = rim_fault;
    s_coil_sensor_fault = coil_fault;
}

#if CONFIG_TEMPER_POWER_MODE_BENCH
/* Cross-core proof expires after two monitor periods, including a stuck monitor. */
static atomic_uint s_cooling_ms;
bool thermal_bench_cooling_proven(void)
{
    /* The last blower proof cannot qualify a later bad ADC frame. The
     * legacy temperature getter alone maps a cold/open input to a finite floor. */
    bool sink_low, coil_low;
    float sink = read_heatsink_temperature_status(&sink_low);
    float coil = read_coil_temperature_status(&coil_low);
    uint32_t at = atomic_load(&s_cooling_ms);
    return at && ms_since_boot() - at <= BENCH_COOLING_MAX_AGE_MS &&
           !s_rim_sensor_fault && !s_coil_sensor_fault && !sink_low && !coil_low &&
           !thermal_pilot_stop_required(sink, coil);
}
#endif

void thermal_blower_tick(void)
{
    if (!s_blower_init) {
        blower_ctrl_init(&s_blower);
        s_aux_cfg = blower_aux_native21();
        blower_aux_init(&s_aux, &s_aux_cfg);
        s_blower_write_ok = false;
        s_blower_init = true;
    }
    bool sink_low = false, coil_low = false;
    float sink_c = read_heatsink_temperature_status(&sink_low), coil_c = read_coil_temperature_status(&coil_low);
    /* Any hardware thermal trip, the interlock latch, a stale expander snapshot, or a sink / coil
     * reading above the usable range requests full speed. A room-temperature coil
     * can exceed 2.9 V. Reject it for BENCH cooling proof until resolved. */
    ctrl_exp_cache_t c;
    bool exp_ok = ctrl_board_expander(&c) && ctrl_exp_fresh(&c, (uint64_t)esp_timer_get_time(),
                                                            CTRL_EXP_MAX_AGE_US);
    ctrl_exp_inputs_t in = ctrl_exp_decode(c.raw);
    bool coil_sensor_fault = s_coil_sensor_fault;
    bool fault = !exp_ok || in.hs_fault || in.coil_fault || in.latched_fault || sink_low || coil_low ||
                 coil_sensor_fault;
#if CONFIG_TEMPER_POWER_HW_BINDING
    /* Coil-sensor fault: the tank RMS ceiling is clamped to <= 17.5 A (n21 frequency loop). */
    n21_binding_t *b = n21_hw_binding();
    if (b &&
        !n21_set_thermal_tank_limit(b, coil_sensor_fault, COIL_SENSOR_FAULT_TANK_MAX_A))
        ESP_LOGE(TAG, "coil-sensor tank clamp not applied");
#endif

    uint16_t count = 0;
    bool tach_ok = ctrl_board_blower_tach_count(&count);
    uint32_t now_ms = ms_since_boot();
    blower_cmd_t cmd = blower_ctrl_decide(&s_blower, sink_c, coil_c, fault, BLOWER_TICK_S);
    /* State-machine request (fan_set_speed(FAN_SPEED_MAX), platform/platform_esp32.c): a full-speed
     * floor under the fan law's command, before the inlet schedule below; it never lowers it. */
    bool floor_req = platform_fan_full_speed_requested() || COOK_FULL_BLOWER;
#if CONFIG_TEMPER_POWER_MODE_BENCH
    floor_req |= bench_pwm_qualified();
#endif
    platform_blower_apply_floor(floor_req, &cmd.on, &cmd.duty);
    /* A live fan-law request (including hot IDLE), the state-machine floor, invalid
     * data or any fault permanently releases both diagnostic overrides. */
    bool ovr_on = true;
    float ovr_duty = 0.0f;
    bool ovr = diag_console_blower_override(&ovr_on, &ovr_duty, floor_req || cmd.on,
                    fault || !tach_ok || s_blower.stall.stalled || !s_blower_write_ok, sink_c, coil_c);
    if (ovr) {
        cmd.on = ovr_on;
        cmd.duty = ovr_duty;
    }
    /* Inlet allowance first, then the blower (blower_aux.h). The fan law's fault path (any fault
     * or an invalid sink / coil reading) is urgent: full speed at once. */
    blower_aux_in_t ai = {.on = cmd.on, .duty = cmd.duty,
                          .urgent = floor_req || fault || !isfinite(sink_c) || !isfinite(coil_c),
                          .known = s_blower_write_ok && !s_blower.stall.stalled,
                          .tach_rpm = s_blower.tach.rpm};
    blower_aux_out_t ao = blower_aux_step(&s_aux, &s_aux_cfg, &ai, now_ms);
#if CONFIG_TEMPER_POWER_HW_BINDING
    if (b && !n21_set_aux_allowance(b, ao.allowance_a))
        ESP_LOGE(TAG, "aux allowance not applied: binding stays at the worst case");
#endif
    uint32_t ledc_counts = blower_ledc_counts(ao.duty, CTRL_BLOWER_LEDC_RES_BITS);
    s_blower_write_ok = ctrl_board_blower_apply(ao.on, ledc_counts);
    if (!s_blower_write_ok)
        ESP_LOGW(TAG, "blower drive not applied (LEDC / FAN_OFF): blower at its full-speed default");
#if CONFIG_TEMPER_BENCH_COOKER
    float tank_a, wall_a;
    box_fan_currents(&tank_a, &wall_a);
    (void)box_fans_step(&s_box_fans, tank_a, wall_a, sink_c, coil_c, COOK_COIL_TRIP_C, fault, BLOWER_TICK_S);
    s_blower.stall.min_rpm = box_fans_min_rpm(s_box_fans.judged);
#endif
    blower_ctrl_finish(&s_blower, &cmd, ao.on, sink_c, coil_c, tach_ok, count, now_ms,
                       BLOWER_TACH_PULSES_PER_REV);
#if CONFIG_TEMPER_BENCH_COOKER
    box_fan_note(&s_left_fan, tach_ok && box_fans_rpm_ok(s_blower.tach.rpm, s_box_fans.judged), esp_timer_get_time() / 1000);
#endif
    /* BLW_PG (C33): debounced by the expander poll; a failed or stale read is UNKNOWN. */
    ctrl_blw_pg_t pg = ctrl_exp_blw_pg(&c, (uint64_t)esp_timer_get_time(), CTRL_EXP_MAX_AGE_US);
    blower_supply_t supply = pg == CTRL_BLW_PG_PRESENT ? BLOWER_SUPPLY_PRESENT
                           : pg == CTRL_BLW_PG_ABSENT  ? BLOWER_SUPPLY_ABSENT
                                                       : BLOWER_SUPPLY_UNKNOWN;
    bool sense_was = s_blower.pg.sense_fault;
    blower_ctrl_supply(&s_blower, &cmd, supply, now_ms);
    if (cmd.blw_pg_sense_fault && !sense_was)
        ESP_LOGE(TAG, "BLW_PG reads 0 with the blower turning: BLW_PG sense fault, ignored until reset");
    if (cmd.diag != s_blower_diag) {
        static const char *const names[] = {"ok", "stall (BLW_PG unknown)", "PS3 absent",
                                            "blower failed (PS3 present)"};
        if (cmd.diag != BLOWER_DIAG_OK) ESP_LOGW(TAG, "blower: %s", names[cmd.diag]);
    }
#if CONFIG_TEMPER_POWER_MODE_BENCH
    /* The startup latch itself requests cooling. Its intentional low state must
     * not block the fan proof needed before a manual reset. */
    static bench_cooling_t proof;
    bool healthy = bench_pwm_qualified() && floor_req && !ovr && ao.on && ledc_counts == 0 &&
                   s_blower_write_ok && exp_ok && !in.hs_fault && !in.coil_fault && !in.rtd_fault &&
                   !sink_low && !coil_low && !coil_sensor_fault && !s_rim_sensor_fault &&
                   !thermal_pilot_stop_required(sink_c, coil_c) && tach_ok && !s_blower.stall.stalled &&
                   supply == BLOWER_SUPPLY_PRESENT && !cmd.blw_pg_sense_fault &&
                   cmd.diag == BLOWER_DIAG_OK;
    bool proven = bench_cooling_update(&proof, now_ms, s_blower.tach.window_start_ms,
                                       healthy, s_blower.tach.rpm >= fmaxf(BLOWER_STALL_RPM, s_blower.stall.min_rpm));
    atomic_store(&s_cooling_ms, proven ? now_ms : 0);
#endif
    s_power_cap_pct = cmd.power_cap_pct;
    s_blower_failed = cmd.blower_failed;
    s_blower_diag = cmd.diag;
    s_start_permitted = cmd.start_permitted;
    s_snap = (diag_blower_snap_t){.valid = true, .on = ao.on, .duty = ao.duty, .ledc_counts = ledc_counts,
                                  .write_ok = s_blower_write_ok, .rpm = s_blower.tach.rpm, .tach_count = count,
                                  .tach_ok = tach_ok, .diag = cmd.diag, .power_cap_pct = cmd.power_cap_pct,
                                  .stalled = s_blower.stall.stalled, .full_speed_floor = floor_req,
                                  .override = ovr, .sink_c = sink_c, .coil_c = coil_c};
}

void thermal_blower_snapshot(diag_blower_snap_t *out)
{
    *out = s_snap;
}

blower_diag_t thermal_blower_diag(void)
{
    return s_blower_diag;
}

bool thermal_blower_start_permitted(void)
{
#if CONFIG_TEMPER_BENCH_COOKER
    if (!both_fans(box_fan_may_start) || thermal_blower_diag() != BLOWER_DIAG_OK) return false;
#endif
    return s_start_permitted;
}

const char *thermal_blower_refusal(void)
{
    return blower_refusal_text(s_start_permitted, s_blower_diag);
}

/* Bench cooker: J10 reads the left fan (heatsink), J15 the right one (power board and coil). Either one's stop ends heating as
 * FAN FAILED, so heating never resumes by itself. */
void thermal_board_fan_note(bool turning)
{
#if CONFIG_TEMPER_BENCH_COOKER
    static bool was = true;
    box_fan_note(&s_right_fan, turning, esp_timer_get_time() / 1000);
    if (turning != was) ESP_LOGW(TAG, "right fan (J15): %s", turning ? "turning" : "no good reading");
    was = turning;
#else
    (void)turning;
#endif
}

/* Which fan, for the panel's words. The product's one blower counts as the left. */
void thermal_box_fans_turning(bool *left, bool *right)
{
#if CONFIG_TEMPER_BENCH_COOKER
    int64_t now = esp_timer_get_time() / 1000;
    *left = box_fan_turning(&s_left_fan, now) && thermal_blower_diag() == BLOWER_DIAG_OK;
    *right = box_fan_turning(&s_right_fan, now);
#else
    *left = *right = true;
#endif
}

uint8_t thermal_power_cap_pct(void)
{
#if CONFIG_TEMPER_BENCH_COOKER
    if (!both_fans(box_fan_turning)) return 0u;
#endif
    return s_power_cap_pct;
}

bool is_fan_running(void)
{
#if CONFIG_TEMPER_BENCH_COOKER
    if (!both_fans(box_fan_turning) || thermal_blower_diag() != BLOWER_DIAG_OK) return false; /* any stop, not only a stop with heat rising */
#endif
    return !s_blower_failed;
}
