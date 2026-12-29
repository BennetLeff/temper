/*
 * ESP32-S3 platform layer, part 1 (see platform_esp32.h): time, peripherals_*, sensor reads, the
 * blower request, the NVS fault log and the POST self-tests. ESP-IDF only; the host doubles are in
 * firmware/test/state_machine_stubs.c. Hardware mapping and failure behaviour per function:
 * firmware/build-evidence/esp-idf/PLATFORM.md.
 *
 * Every read that cannot be performed returns the sentinel its caller already trips on, never a
 * plausible value: resistance / current +INFINITY, temperature NaN, self-test false.
 */
#if defined(ESP_PLATFORM)
#include <math.h>
#include <stdbool.h>
#include <stdint.h>

#include "driver/gpio.h"
#include "esp_err.h"
#include "esp_log.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "nvs.h"
#include "sdkconfig.h"

#include "config.h"
#include "controller_board.h"
#include "max31865.h"
#include "platform_esp32.h"
#include "platform_logic.h"
#include "power_watch.h"
#include "power_arm.h"
#include "rtd_convert.h"
#include "rtd_service.h"
#include "state_machine.h"
#include "../components/control/thermal_mgmt.h"
#if CONFIG_TEMPER_POWER_HW_BINDING
#include "n21_binding.h"
#include "n21_hw.h"
#endif

static const char *TAG = "platform";

/* thermal_io.c (no header) */
extern bool is_fan_running(void);
extern blower_diag_t thermal_blower_diag(void);
extern float read_heatsink_temperature_status(bool *cold_or_open);
extern float read_coil_temperature_status(bool *cold_or_open);
extern void thermal_box_fans_turning(bool *left, bool *right);
extern bool thermal_u15_ready(void);
extern const char *board_stop(void);
extern const char *board_v15(void);

/* ---------------------------------------------------------------- time */
uint32_t get_time_ms(void)
{
    /* esp_timer: 64-bit microseconds since boot. The 32-bit ms value wraps after 49.7 days; the
     * state machine only uses unsigned differences. */
    return (uint32_t)(esp_timer_get_time() / 1000);
}

/* ---------------------------------------------------------------- sensors */
/* Pan RTD: PT100 on the MAX31865 (RTDSensing "rtd_pan", SPI2 RTD_SCK 11 / SDI 13 / SDO 12 / CS 10,
 * DRDY on TCA9555 P07; DECISIONS C20, C23). The word comes from rtd_service, which reads it on each
 * DRDY completion in the control task (the only caller of these two functions). */
float read_rtd_resistance(void)
{
    rtd_sample_t s;
    return rtd_service_latest_sample(&s) ? s.r_ohm : INFINITY;
}

float read_pan_temperature(void)
{
    rtd_sample_t s;
    return rtd_service_latest_sample(&s) ? s.t_c : NAN;
}

rtd_sensor_fail_t read_pan_sensor_failure(void)
{
    rtd_sample_t s;
    return rtd_service_latest_sample(&s) ? rtd_convert_classify_failure(s.code, s.fault_status)
                                         : RTD_SENSOR_FAIL_OPEN;
}

bool rtd_reset_verified(void) { return rtd_service_fault_status_clean(); }

bool power_path_rearmable(void) { return !ctrl_board_run_en_killed(); }

/* DC bus current: this hardware has no DC-bus current measurement. Native-21's 1 mOhm DC-return
 * shunt feeds only a comparator (~61 A) whose output is ORed into BUS_FAULT (J4.10 -> GPIO21 and the
 * interlock latch, which drops PERMIT in hardware): zapote/power-stage-120v/README.md:79 and :113,
 * controller DECISIONS C5. UNUSED since the design lead's 2026-10-12 decision: the state machine
 * reads power_bus_fault_tripped() / power_tank_overcurrent_tripped() instead. The only remaining
 * callers are safety.c check_hardware_interlocks() / run_safety_check(), reached on target only
 * from safety.c's example task_control_loop(), which no task runs (main.c creates control_task).
 * Kept returning the "unavailable" sentinel +INFINITY so any future caller fails closed. */
float read_dc_bus_current(void)
{
    static bool s_logged;
    if (!s_logged) {
        s_logged = true;
        ESP_LOGE(TAG, "read_dc_bus_current: no DC-bus current measurement on this controller "
                      "(native-21 shunt -> comparator -> BUS_FAULT only); returning +inf (fault)");
    }
    return INFINITY;
}

/* ---------------------------------------------------------------- over-current sources */
/* FAULT_IGBT_SHORT source. BUS_FAULT_RB GPIO21 (controller_pins.h:45, high = fault: shunt OCP, bus
 * OVP, tank-CT comparators, HOT5; power-stage-120v/README.md:79) and PERMIT_RB GPIO36
 * (controller_pins.h:47, the final PERMIT after U37). Both pads are configured as inputs by the n21
 * binding (n21_hw_esp32.c:562) and read the same way as its own status read
 * (n21_hw_esp32.c:530-531). "Running": the binding has the bridge live (telemetry pads_live and
 * gate_on), so a PERMIT drop then is a hardware trip; before that PERMIT is normally low (latched
 * at power-up until the reset request). No binding: the read-back is unknown -> tripped. */
bool power_bus_fault_tripped(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return power_watch_bus_tripped(NULL, false, false);
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    bool bus_fault = gpio_get_level((gpio_num_t)CTRL_GPIO_BUS_FAULT_RB) == 1;
    return power_watch_bus_tripped(&t, bus_fault, gpio_get_level((gpio_num_t)CTRL_GPIO_PERMIT_RB) == 1);
#else
    return power_watch_bus_tripped(NULL, false, false);
#endif
}

/* FAULT_OVER_CURRENT source: the n21 binding's latched fault (n21_binding.c latch(): CT_MON peak
 * trip :227-229, half-cycle RMS trip :157 and :183, crest guard :242), read through
 * n21_telemetry() (n21_binding.c:522). No binding: unknown -> tripped. */
bool power_tank_overcurrent_tripped(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return platform_power_tank_trip(false, 0);
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return platform_power_tank_trip(true, (int)t.fault);
#else
    return platform_power_tank_trip(false, 0);
#endif
}

/* ---------------------------------------------------------------- BIAS_GOOD read-back (B13 H2) */
/* Power board BIAS_GOOD (U40) -> R146 220 k -> J4.1 (DECISIONS 67); under option P (c50) it is
 * bias_ok AND PERMIT. The controller input is high-Z: no internal pull (a 45 k internal pull-down
 * would hold 220 k at <= 0.6 V); the board fits >= 1 M to ground so an open U40 output reads low.
 * The GPIO is CTRL_GPIO_BIAS_GOOD_RB, which controller_pins.h defines only once the controller ato
 * routes J4.1 to an MCU pin (proposed: GPIO35, firmware/README.md "BIAS_GOOD read-back"). Until
 * then every check reads NOT_FITTED and passes. Checks 1 and 3 run here (platform_bias_*,
 * components/platform/platform_logic.c); check 2 is the binding's start sequence. */
static platform_permit_t s_permit;
static platform_bias_idle_t s_bias_idle;
static platform_bias_run_t s_bias_run;

#ifdef CTRL_GPIO_BIAS_GOOD_RB
/* J4.1 and PERMIT_RB (GPIO36, the final PERMIT after U37). The binding configures both as inputs
 * when it starts; without the binding they are configured here (same settings, idempotent). */
static bool bias_inputs_configured(void)
{
    static bool configured;
    if (configured) return true;
    gpio_config_t in = {.pin_bit_mask = (1ULL << CTRL_GPIO_BIAS_GOOD_RB) | (1ULL << CTRL_GPIO_PERMIT_RB),
                        .mode = GPIO_MODE_INPUT, .pull_up_en = GPIO_PULLUP_DISABLE,
                        .pull_down_en = GPIO_PULLDOWN_DISABLE, .intr_type = GPIO_INTR_DISABLE};
    configured = gpio_config(&in) == ESP_OK;
    return configured;
}
#endif

void power_bias_step(bool *stuck, bool *lost)
{
    *stuck = false;
    *lost = false;
#ifdef CTRL_GPIO_BIAS_GOOD_RB
    platform_bias_level_t level = PLATFORM_BIAS_UNKNOWN;
    bool permit = false;
    if (bias_inputs_configured()) {
        /* PERMIT first: a BIAS_GOOD read after it can only lag a PERMIT change, never lead it. */
        permit = gpio_get_level((gpio_num_t)CTRL_GPIO_PERMIT_RB) == 1;
        level = gpio_get_level((gpio_num_t)CTRL_GPIO_BIAS_GOOD_RB) ? PLATFORM_BIAS_HIGH : PLATFORM_BIAS_LOW;
    }
    uint64_t now = (uint64_t)esp_timer_get_time();
    uint64_t edge = 0;
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b != NULL) {
        n21_telemetry_t t;
        n21_telemetry(b, &t);
        edge = t.gate_edge_us;
    }
#endif
    uint64_t at_level = platform_permit_step(&s_permit, permit, now, edge);
    *stuck = platform_bias_idle_step(&s_bias_idle, level, permit, at_level,
                                     BIAS_GOOD_PERMIT_FALL_MS * 1000u, BIAS_GOOD_IDLE_TRIP_SAMPLES,
                                     BIAS_GOOD_IDLE_WINDOW_SAMPLES);
    *lost = platform_bias_lost_step(&s_bias_run, level, permit, at_level,
                                    BIAS_GOOD_PERMIT_RISE_MS * 1000u, (uint32_t)(now / 1000u),
                                    BIAS_GOOD_DROP_DEBOUNCE_MS);
#else
    (void)s_permit;
    (void)s_bias_idle;
    (void)s_bias_run;
#endif
}

/* The binding's latched pan refusal (telemetry pan_refusal); no binding: nothing was requested. */
bool power_pan_refused(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return false;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.pan_refusal != N21_PAN_OK;
#else
    return false;
#endif
}

const char *power_refusal_word(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return NULL;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.pan_refusal == N21_PAN_K1_OPEN ? N21_K1_AGAIN_WORDS : NULL;
#else
    return NULL;
#endif
}

bool power_stage_tripped(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    return power_service_tripped();
#else
    return false;
#endif
}

bool power_stage_rest(bool on) { return power_service_rest(on); }
bool power_stage_armed(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    return n21_arm_state(n21_hw_binding()) == N21_ARM_ARMED;
#else
    return false;
#endif
}

bool power_stage_still_on(void)
{
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return false;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.still_on;
}

bool power_stage_stuck(void)
{
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return false;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.fault == N21_FAULT_STUCK_ON;
}

bool power_stage_alarm(void)
{
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return false;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.still_on || n21_fault_is_alarm(t.fault);
}

static const char *s_24v_word;
void power_relay_tick(void)
{
    n21_binding_t *b = n21_hw_binding();
    n21_relay_tick(b);
    if (b == NULL) return;
    static power_watch_24v_t w;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    s_24v_word = power_watch_24v_step(&w, &t, gpio_get_level((gpio_num_t)CTRL_GPIO_BUS_FAULT_RB) == 1, get_time_ms());
}
const char *power_24v_word(void) { return s_24v_word; }

power_arm_t power_arm_state(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return POWER_ARM_READY; /* POST decides */
    n21_arm_t a = n21_arm_state(b);
    if (a == N21_ARM_NOT_USED) return POWER_ARM_READY;
    if (a == N21_ARM_BLOCKED || power_service_tripped()) return POWER_ARM_BLOCKED;
    if (a == N21_ARM_NEEDS_RESET) return POWER_ARM_NEEDS_RESET;
    if (a == N21_ARM_ARMED && test_pwm_generation()) return POWER_ARM_READY;
    return POWER_ARM_WAITING;
#else
    return POWER_ARM_READY;
#endif
}

static void fault_seen(platform_fault_seen_t *s)
{
    *s = (platform_fault_seen_t){0};
    ctrl_exp_cache_t c = {0};
    s->trips_known = ctrl_board_expander(&c) && ctrl_exp_fresh(&c, (uint64_t)esp_timer_get_time(), CTRL_EXP_MAX_AGE_US);
    ctrl_exp_inputs_t in = ctrl_exp_decode(c.raw);
    s->hs_trip = in.hs_fault;
    s->coil_trip = in.coil_fault;
    s->rtd_trip = in.rtd_fault;
    bool cold = false;
    s->hs_read = isfinite(read_heatsink_temperature_status(&cold)) && !cold;
    s->coil_read = isfinite(read_coil_temperature_status(&cold)) && !cold;
    thermal_box_fans_turning(&s->left_fan, &s->right_fan);
    s->v15 = board_v15();
    s->board = board_stop();
    power_watch_seen(s, NULL, true);
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    power_watch_seen(s, &t, gpio_get_level((gpio_num_t)CTRL_GPIO_BUS_FAULT_RB) == 1);
#endif
}

const char *power_fault_cause(int fault_code)
{
    platform_fault_seen_t s;
    fault_seen(&s);
    switch (fault_code) {
    case FAULT_OVER_TEMP:   return platform_fault_word(PLATFORM_FAULT_HEAT, &s);
    case FAULT_IGBT_SHORT:  return platform_fault_word(PLATFORM_FAULT_BUS, &s);
    case FAULT_POWER_STAGE: return platform_fault_word(PLATFORM_FAULT_STAGE, &s);
    case FAULT_FAN_FAILURE: return platform_fault_word(PLATFORM_FAULT_FAN, &s);
    default:                return NULL;
    }
}

#if CONFIG_TEMPER_POWER_HW_BINDING && !CONFIG_TEMPER_POWER_MODE_INHIBITED
static const char *trip_word(void)
{
    platform_fault_seen_t seen;
    fault_seen(&seen);
    const char *plug = platform_fault_word(PLATFORM_FAULT_BUS, &seen); /* only the sensor whose trip is up */
    return plug ? plug : "SENSOR OFF OR TOO HOT";
}
#endif
const char *power_arm_reason(void)
{
#if !CONFIG_TEMPER_POWER_HW_BINDING
    return NULL;
#elif CONFIG_TEMPER_POWER_MODE_INHIBITED
    n21_telemetry_t t = {0};
    n21_telemetry(n21_hw_binding(), &t);
    /* K2 stays open for these, so the 24 V that this image is to show never comes. */
    if (t.fault == N21_FAULT_STAGE_UNKNOWN || t.fault == N21_FAULT_STAGE_FAILED || t.fault == N21_FAULT_K2_WELDED) return n21_fault_name(t.fault);
    return "SETUP: NO HEATING";
#else
    n21_binding_t *b = n21_hw_binding();
    n21_status_rb_t s;
    if (b == NULL) {
#if CONFIG_TEMPER_POWER_CALIBRATED && CONFIG_TEMPER_POWER_VBUS_TRIPS_VERIFIED
        return CONFIG_TEMPER_POWER_VBUS_ERROR_BOUND_UV > 0 ? "SETTINGS REFUSED" : "NOT CALIBRATED";
#else
        return "NOT CALIBRATED";
#endif
    }
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    if (t.fault != N21_FAULT_NONE) return n21_fault_name(t.fault);
    if (!b->ops.read_status(b->ops.ctx, &s)) return "INPUTS UNREADABLE";
    if (t.k2 != RELAY24_ON) return power_watch_k2_word(&t, &s, b->wall_seen, s.trip_input ? trip_word() : NULL);
    if (s.bus_fault) return "MAINS OR POWER BOARD";
    if (!s.rail_ok) return "3.3 V OUT OF RANGE";
    if (s.trip_input) return trip_word();
    if (!s.sup_run_ok) return "NO PAN SENSOR READING";
    if (t.sample_invalid || t.sample_us == 0) return "NO BUS READING";
    if (!s.latch_ok) return NULL;
    if (t.bus_v < 141.0f || t.bus_v > 198.0f) return "MAINS NOT 100-140 V"; /* idle bus = line peak */
    if (!t.zc_locked) return "NO MAINS TIMING";
    return b->cfg.wall_sensor && !b->wall_seen ? "WAITING: WALL SENSOR" : "SELF TEST";
#endif
}

bool power_arm_request(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    return b != NULL && n21_request_interlock_reset(b, true);
#else
    return false;
#endif
}

#if CONFIG_TEMPER_POWER_HW_BINDING
/* Pan detection on native-21: read from the running loop, no pulse and no extra power (tank_freq.h
 * "Pan seen"). Replaces components/control/pan_detect.c in these images. Order matches state_handlers.c. */
typedef enum { PAN_ABSENT, PAN_PRESENT, PAN_UNKNOWN } pan_status_t;
pan_status_t detect_pan_presence(void)
{
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return PAN_UNKNOWN;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.pan_seen ? PAN_PRESENT : PAN_UNKNOWN;
}

float get_pan_impedance(void)
{
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return 0.0f;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.pan_r_ohm;
}
#endif

bool power_bias_start_refused(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    n21_binding_t *b = n21_hw_binding();
    if (b == NULL) return false;
    n21_telemetry_t t;
    n21_telemetry(b, &t);
    return t.bias_refused;
#else
    return false;
#endif
}

/* ---------------------------------------------------------------- blower request (C28) */
static portMUX_TYPE s_fan_mux = portMUX_INITIALIZER_UNLOCKED;
static platform_fan_req_t s_fan_req;

void fan_set_speed(fan_speed_t speed)
{
    portENTER_CRITICAL(&s_fan_mux);
    platform_fan_request_speed(&s_fan_req, speed == FAN_SPEED_MAX);
    portEXIT_CRITICAL(&s_fan_mux);
}

void fan_set_auto_mode(bool enabled)
{
    portENTER_CRITICAL(&s_fan_mux);
    platform_fan_request_auto(&s_fan_req, enabled);
    portEXIT_CRITICAL(&s_fan_mux);
}

bool platform_fan_full_speed_requested(void)
{
    portENTER_CRITICAL(&s_fan_mux);
    bool full = s_fan_req.full_speed_floor;
    portEXIT_CRITICAL(&s_fan_mux);
    return full;
}

/* ---------------------------------------------------------------- fault log (NVS) */
/* There is no EEPROM on this controller; the store is the NVS partition (partitions.csv "nvs",
 * initialised by init_nvs() in main.c before any task starts). One blob, a 16-entry ring. */
#define FAULT_LOG_NS  "temper"
#define FAULT_LOG_KEY "faultlog"

static platform_fault_log_t s_log;
static bool s_log_ready;

/* ESP_OK: s_log holds the stored log, or a fresh one if none / a corrupt one was stored.
 * Anything else: NVS itself failed (s_log is then a fresh RAM log). */
static esp_err_t fault_log_load(void)
{
    nvs_handle_t h;
    esp_err_t e = nvs_open(FAULT_LOG_NS, NVS_READWRITE, &h);
    if (e != ESP_OK) {
        platform_fault_log_init(&s_log);
        return e;
    }
    size_t len = sizeof s_log;
    e = nvs_get_blob(h, FAULT_LOG_KEY, &s_log, &len);
    nvs_close(h);
    if (e == ESP_ERR_NVS_NOT_FOUND) {
        platform_fault_log_init(&s_log);
        return ESP_OK;
    }
    if (e == ESP_ERR_NVS_INVALID_LENGTH || (e == ESP_OK && (len != sizeof s_log || !platform_fault_log_valid(&s_log)))) {
        ESP_LOGW(TAG, "stored fault log unreadable (format): starting a new one");
        platform_fault_log_init(&s_log);
        return ESP_OK;
    }
    if (e != ESP_OK) platform_fault_log_init(&s_log);
    return e;
}

static esp_err_t fault_log_store(void)
{
    nvs_handle_t h;
    esp_err_t e = nvs_open(FAULT_LOG_NS, NVS_READWRITE, &h);
    if (e != ESP_OK) return e;
    e = nvs_set_blob(h, FAULT_LOG_KEY, &s_log, sizeof s_log);
    if (e == ESP_OK) e = nvs_commit(h);
    nvs_close(h);
    return e;
}

/* Called on FAULT / RUNAWAY_FAULT entry (state_handlers.c), after the power cut. A storage failure
 * is logged and otherwise ignored: the fault handling itself never depends on the log. */
void eeprom_log_fault(fault_code_t code, uint32_t timestamp)
{
    if (!s_log_ready) {
        (void)fault_log_load();
        s_log_ready = true;
    }
    platform_fault_log_append(&s_log, (uint16_t)code, timestamp);
    esp_err_t e = fault_log_store();
    if (e != ESP_OK)
        ESP_LOGE(TAG, "fault %d not stored: %s", (int)code, esp_err_to_name(e));
    else
        ESP_LOGW(TAG, "fault %d logged (seq %u)", (int)code, (unsigned)(s_log.next_seq - 1u));
}

/* ---------------------------------------------------------------- peripherals */
/* DECISIONS C6: after BIAS is on (rtd_service_bootstrap() in main.c) wait >= 10 ms (MAX31865 start
 * and the 0.67 ms threshold RC) before the RTD comparator read-back is trusted. */
#define PLATFORM_RTD_BIAS_SETTLE_MS 10u
/* Wait for the first calibrated ADC1 frame (n21 continuous pattern) before POST, bounded. */
#define PLATFORM_ADC_FIRST_FRAME_MS 100u
#define PLATFORM_ADC_MAX_AGE_US     20000u /* thermal_io.c THERMAL_MAX_AGE_US */

/* Called from state_init_entry() (state_machine_init() in app_main, before the tasks start). The
 * board itself (pins, I2C expander, UI SPI3 bus, blower, RTD bootstrap, n21) is brought up by
 * init_peripherals() in main.c; this adds the UI board, the fault-log boot record and the settle
 * delays POST depends on. Idempotent. */
void peripherals_init(void)
{
    static bool s_done;
    if (s_done) return;
    s_done = true;

    if (fault_log_load() == ESP_OK) {
        platform_fault_log_new_boot(&s_log);
        if (fault_log_store() != ESP_OK) ESP_LOGW(TAG, "fault log boot record not stored");
    }
    s_log_ready = true;

    if (!platform_ui_init()) ESP_LOGE(TAG, "UI board not available: POST display test will fail");

    vTaskDelay(pdMS_TO_TICKS(PLATFORM_RTD_BIAS_SETTLE_MS));
#if CONFIG_TEMPER_POWER_HW_BINDING
    float mv[N21_THERMAL_COUNT];
    for (unsigned i = 0; i < PLATFORM_ADC_FIRST_FRAME_MS && !n21_hw_thermal_mv(mv, PLATFORM_ADC_MAX_AGE_US); i++)
        vTaskDelay(pdMS_TO_TICKS(1));
    for (unsigned i = 0; i < PLATFORM_ADC_FIRST_FRAME_MS && !thermal_u15_ready(); i++) vTaskDelay(pdMS_TO_TICKS(1));
#endif
}

/* No low-power mode on this controller: sdkconfig.defaults sets CONFIG_PM_ENABLE=n ("need
 * deterministic timing"), the control task must keep the TPS3823 heartbeat (IL_WDI) and the
 * expander/RTD polls running in IDLE, and the blower belongs to the fan law. Documented no-ops. */
void peripherals_enter_low_power(void) {}
void peripherals_exit_low_power(void) {}

/* ---------------------------------------------------------------- POST self-tests */
/* POST checks acquisition and the two shutdown channels. Rim and bay use their own
 * runtime guards. A plausible frame does not verify calibration accuracy. */
bool test_adc_calibration(void)
{
#if CONFIG_TEMPER_POWER_HW_BINDING
    float mv[N21_THERMAL_COUNT];
    if (!n21_hw_thermal_mv(mv, PLATFORM_ADC_MAX_AGE_US)) {
        ESP_LOGE(TAG, "POST adc: no fresh calibrated ADC1 frame");
        return false;
    }
    for (unsigned k = 0; k < N21_THERMAL_COUNT; k++) {
        if (!isfinite(mv[k]) || mv[k] < 0.0f || mv[k] > 3300.0f) {
            ESP_LOGE(TAG, "POST adc: thermal channel %u = %.1f mV out of range", k, (double)mv[k]);
            return false;
        }
    }
    /* Cold or open: U15 tells the two apart (board_watch.h). */
    bool sink_low = true, coil_low = true;
    if (!isfinite(read_heatsink_temperature_status(&sink_low)) || sink_low ||
        !isfinite(read_coil_temperature_status(&coil_low)) || coil_low) {
        ESP_LOGE(TAG, "POST adc: sink or coil outside measurement range");
        return false;
    }
    return true;
#else
    ESP_LOGE(TAG, "POST adc: CONFIG_TEMPER_POWER_HW_BINDING=n, no ADC1 owner");
    return false;
#endif
}

/* Blower (C28, C33): supervised continuously by the stall detector (is_fan_running() false ->
 * FAULT_FAN_FAILURE). POST passes only while no stall / PS3-absent / blower-failed diagnosis is
 * active. The tach counter is not read here: it belongs to the monitor task. */
bool test_fan_operation(void)
{
    blower_diag_t d = thermal_blower_diag();
    bool ok = is_fan_running() && d == BLOWER_DIAG_OK;
    if (!ok) ESP_LOGE(TAG, "POST fan: running=%d diag=%d", (int)is_fan_running(), (int)d);
    return ok;
}

/* The hardware comparators (thermal-sense HS / COIL trips, RTD window comparator RTD_HW_FAULT) can
 * only be observed, never driven, by the MCU (DECISIONS C4). POST reads them back through the
 * TCA9555 (P12, P13, P11) and passes only on a fresh snapshot with none asserted. The interlock
 * latch (P10) is not checked: it is latched at power-up until the reset request (C6). */
bool test_hardware_comparators(void)
{
    ctrl_exp_cache_t c;
    if (!ctrl_board_expander(&c) || !ctrl_exp_fresh(&c, (uint64_t)esp_timer_get_time(), CTRL_EXP_MAX_AGE_US)) {
        ESP_LOGE(TAG, "POST comparators: no fresh TCA9555 snapshot");
        return false;
    }
    ctrl_exp_inputs_t in = ctrl_exp_decode(c.raw);
    if (in.hs_fault || in.coil_fault || in.rtd_fault) {
        ESP_LOGE(TAG, "POST comparators: hs=%d coil=%d rtd=%d", in.hs_fault, in.coil_fault, in.rtd_fault);
        return false;
    }
    return true;
}

/* MAX31865: the service bootstrapped (thresholds written, fault cycle armed). If a conversion has
 * completed, its resistance must lie strictly inside the guard window; before the first one the
 * service's 100 ms DRDY bound and the runtime interlocks supervise. */
bool test_rtd_sensor(void)
{
    if (!rtd_service_is_ready()) {
        ESP_LOGE(TAG, "POST rtd: MAX31865 service not ready");
        return false;
    }
    rtd_sample_t s;
    if (!rtd_service_latest_sample(&s) || !s.spi_ok || s.fault_status || !isfinite(s.t_c)) {
        ESP_LOGE(TAG, "POST rtd: no fresh healthy conversion");
        return false;
    }
    if (!(s.r_ohm > RTD_SHORT_FAULT_OHM && s.r_ohm < RTD_OPEN_FAULT_OHM)) {
        ESP_LOGE(TAG, "POST rtd: %.2f ohm outside the guard window", (double)s.r_ohm);
        return false;
    }
    return true;
}

/* The SSD1322 is write-only on its serial interface, so the UI bus is proven through the MCP23S08
 * on the same connector and bus (configuration read-back, ui_esp32.c). */
bool test_display_communication(void)
{
    bool ok = platform_ui_present();
    if (!ok) ESP_LOGE(TAG, "POST display: UI board (MCP23S08) not answering");
    return ok;
}

/* NVS fault log readable: an empty or format-reset log passes, an NVS failure does not. */
bool test_eeprom_read(void)
{
    esp_err_t e = fault_log_load();
    s_log_ready = true;
    if (e != ESP_OK) ESP_LOGE(TAG, "POST nvs: %s", esp_err_to_name(e));
    return e == ESP_OK;
}

#endif /* ESP_PLATFORM */
