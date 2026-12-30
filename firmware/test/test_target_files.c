/* The target's own files on the host: main.c's monitor loop, thermal_io.c, platform_esp32.c and controller_board_esp32.c as they are, with small
 * fake ESP headers (esp_stub/) and a small box around them: two fans, the beads through U15 and the processor's ADC, the 15 V adapter, the
 * expander's pins, the fan chip's registers. The decisions have their own tests; this one is about the wires between them, where a wrong channel
 * or a swapped sign went unnoticed before (review of 2026-12-29). Codes and counts are worked out from the parts. Nothing here is measured. */
#include <setjmp.h>
#include <string.h>
#include <sys/wait.h>
#include <unistd.h>
#include "../main/main.c"
#include "driver/i2c_master.h"
#include "driver/pulse_cnt.h"
#include "driver/gpio.h"
#include "platform_logic.h"

/* ------------------------------------------------------------------ the box */
static struct {
    int64_t us;
    double sink, coil, air, v15;               /* C, C, C, V. NAN: that lead is open */
    bool left_stuck, right_stuck, no_u15, alarm, chip_gone, bus_fault, permit, gate_on, lost_24v;
    double left, right;                        /* rpm */
    double left_lags, right_lags;              /* so much of its ordered speed is missing, 0 to 1 */
    double wall_a;
    double left_loss, right_loss;              /* it cannot go over so much less than full speed: worn, choked or low on supply */
    bool clamped;                              /* the last n21_set_thermal_tank_limit() */
    float clamp_a;
    double pulses;
    uint8_t exp[8], fan[256];                  /* TCA9555 and EMC2301 registers */
    int level[64];
    double fastest;
    /* the rest is for the table of fan speeds */
    double sink_adc, tank, pan;                /* C added to the processor's reading of the heatsink; A; C, NAN: no reading */
    unsigned rim, halves;                      /* U15's code for the rim bead, 0: 2000 */
    bool own_pan, rim_open, exp_gone, no_binding, mains_gone, no_bus, still_on, tripped, k2_open;
    n21_fault_t fault;
    unsigned relay_ticks, exp_writes;
    n21_binding_t binding;
} B;
struct fake_dev { uint16_t addr; };
static struct fake_dev DEV[4];
int64_t esp_timer_get_time(void) { return B.us; }
esp_err_t gpio_config(const gpio_config_t *c) { (void)c; return ESP_OK; }
esp_err_t gpio_set_level(gpio_num_t n, uint32_t v) { B.level[n] = v != 0; return ESP_OK; }
int gpio_get_level(gpio_num_t n) { return n == CTRL_GPIO_BUS_FAULT_RB ? B.bus_fault : n == CTRL_GPIO_PERMIT_RB ? B.permit : B.level[n]; }
esp_err_t i2c_new_master_bus(const i2c_master_bus_config_t *c, i2c_master_bus_handle_t *h) { (void)c; *h = (i2c_master_bus_handle_t)&B; return ESP_OK; }
esp_err_t i2c_master_bus_add_device(i2c_master_bus_handle_t b, const i2c_device_config_t *c, i2c_master_dev_handle_t *h)
{
    (void)b;
    for (int k = 0; k < 4; k++) if (DEV[k].addr == 0 || DEV[k].addr == c->device_address) { DEV[k].addr = c->device_address; *h = &DEV[k]; return ESP_OK; }
    return ESP_FAIL;
}
static uint8_t *reg_of(i2c_master_dev_handle_t d, uint8_t r)
{
    if (d->addr == CTRL_TCA9555_ADDR) { assert(r < 8); return B.exp_gone ? NULL : &B.exp[r]; }
    assert(d->addr == EMC2301_I2C_ADDR);
    return B.chip_gone ? NULL : &B.fan[r];
}
esp_err_t i2c_master_transmit(i2c_master_dev_handle_t d, const uint8_t *b, size_t n, int ms)
{
    (void)ms;
    assert(n == 2);
    uint8_t *r = reg_of(d, b[0]);
    if (!r) return ESP_FAIL;
    *r = b[1];
    B.exp_writes += d->addr == CTRL_TCA9555_ADDR;
    return ESP_OK;
}
esp_err_t i2c_master_transmit_receive(i2c_master_dev_handle_t d, const uint8_t *w, size_t nw, uint8_t *r, size_t nr, int ms)
{
    (void)ms;
    assert(nw == 1);
    for (size_t k = 0; k < nr; k++) { uint8_t *p = reg_of(d, (uint8_t)(w[0] + k)); if (!p) return ESP_FAIL; r[k] = *p; }
    return ESP_OK;
}
esp_err_t pcnt_new_unit(const pcnt_unit_config_t *c, pcnt_unit_handle_t *u) { (void)c; *u = (pcnt_unit_handle_t)&B; return ESP_OK; }
esp_err_t pcnt_unit_get_count(pcnt_unit_handle_t u, int *v) { (void)u; *v = (int)B.pulses; return ESP_OK; }
esp_err_t pcnt_unit_clear_count(pcnt_unit_handle_t u) { (void)u; B.pulses -= (int)B.pulses; return ESP_OK; }

/* An expander pin as the board sees it: an output's latch, else the board's own resistor. */
static bool exp_out(unsigned bit, bool pull) { return B.exp[TCA9555_REG_CONFIG0 + bit / 8] >> bit % 8 & 1 ? pull : B.exp[TCA9555_REG_OUTPUT0 + bit / 8] >> bit % 8 & 1; }

#define SUPPLY 3300.0
static uint16_t ratio(double r, double up) { return isnan(r) ? 4090 : (uint16_t)lround(4096 * r / (r + up)); }
static double sink_r(void) { return isnan(B.sink) ? NAN : ntc_channel_r_at(&THERMAL_NTC_SINK, (float)B.sink); }
static double coil_r(void) { return isnan(B.coil) ? NAN : ntc_channel_r_at(&THERMAL_NTC_COIL, (float)B.coil); }
static float pin_mv(double r, double up) { return (float)(SUPPLY * (isnan(r) ? 1 : r / (r + up)) * 5900 / 6900); }
n21_binding_t *n21_hw_binding(void) { return B.no_binding ? NULL : &B.binding; }
bool n21_u15(n21_binding_t *b, n21_u15_t *u)
{
    (void)b;
    const unsigned rim = B.rim ? B.rim : 2000;
    *u = (n21_u15_t){.rim_mean = (float)rim, .oldest_us = B.no_u15 ? 0 : (uint64_t)B.us};
    u->code[1] = (uint16_t)lround(2500 * 4096 / SUPPLY);       /* the datasheets' and the schematic's channel numbers, not the firmware's names */
    u->code[2] = ratio(isnan(B.air) ? NAN : ntc_channel_r_at(&THERMAL_NTC_COIL, (float)B.air), 10e3);
    u->code[3] = (uint16_t)lround(B.v15 * 0.10794 * 4096 / (SUPPLY / 1000));
    u->code[4] = ratio(sink_r(), 30e3);
    u->code[5] = ratio(coil_r(), 16.5e3);
    u->code[6] = (uint16_t)rim;
    return true;
}
bool n21_hw_thermal_mv(float mv[N21_THERMAL_COUNT], uint32_t age)
{
    (void)age;
    mv[0] = B.sink_adc != 0 ? pin_mv(ntc_channel_r_at(&THERMAL_NTC_SINK, (float)(B.sink + B.sink_adc)), 30e3) : pin_mv(sink_r(), 30e3);                            /* GPIO6, 7, 8, 9: heatsink, coil, bay, rim */
    mv[1] = pin_mv(coil_r(), 16.5e3);
    mv[2] = NAN;
    mv[3] = B.rim_open ? NAN : 1500;
    return true;
}
void n21_telemetry(n21_binding_t *b, n21_telemetry_t *t)
{
    (void)b;
    *t = (n21_telemetry_t){.k2 = B.k2_open ? RELAY24_WAIT : RELAY24_ON, .k2_why = B.k2_open ? RELAY24_NO_24V : RELAY24_FINE,
                           .zc_locked = !B.mains_gone, .vbus_mv = B.lost_24v ? 5 : 900, .gate_on = B.gate_on, .pads_live = true, .bus_v = 170,
                           .sample_us = (uint64_t)B.us, .sample_invalid = B.no_bus, .fault = B.fault, .still_on = B.still_on,
                           .have_half = B.tank > 0, .halves_ok = B.halves};
    t->last_half.est.tank_rms_a = (float)B.tank;
    t->last_half.est.i_ps_a = (float)B.wall_a;
}
/* As n21_hw_esp32.c hw_read_status() reads them. */
static bool read_status(void *ctx, n21_status_rb_t *s)
{
    (void)ctx;
    ctrl_exp_cache_t c;
    (void)ctrl_board_expander(&c);
    const bool fresh = ctrl_exp_fresh(&c, (uint64_t)B.us, CTRL_EXP_MAX_AGE_US);
    const ctrl_exp_inputs_t in = ctrl_exp_decode(c.raw);
    *s = (n21_status_rb_t){.permit_rb = B.permit, .bus_fault = B.bus_fault, .rail_ok = fresh && in.rail_ok, .sup_run_ok = fresh && in.sup_run_ok,
                           .latch_ok = fresh && !in.latched_fault, .trip_input = !fresh || in.hs_fault || in.coil_fault || in.rtd_fault};
    return fresh;
}
void n21_relay_tick(n21_binding_t *b) { assert(b == n21_hw_binding()); B.relay_ticks++; }
bool n21_set_aux_allowance(n21_binding_t *b, float a) { (void)b; (void)a; return true; }
bool n21_set_thermal_tank_limit(n21_binding_t *b, bool on, float a) { (void)b; B.clamped = on; B.clamp_a = a; return !on || (a >= TANK_CEILING_MIN_A && a <= TANK_CEILING_MAX_A); }

/* ------------------------------------------------------------------ what this test does not run */
bool state_machine_sounder(void) { return B.alarm; }
uint8_t diag_console_facefan_drive(bool *c) { *c = false; return EMC2301_DRIVE_FULL; }
bool diag_console_blower_override(bool *on, bool demand, bool fault, float s, float c) { (void)on; (void)demand; (void)fault; (void)s; (void)c; return false; }
void diag_console_tick(void) {}
void diag_console_control_tick(void) {}
void food_rtd_tick(void) {}
rtd_food_state_t food_rtd_read(float *t) { *t = NAN; return RTD_FOOD_NO_READING; }
void rtd_cal_console_poll(void) {}
void rtd_cal_console_control_tick(void) {}
bool rtd_cal_console_init(void) { return true; }
const rtd_cal_store_t *rtd_cal_nvs_store(void) { return NULL; }
void rtd_service_control_tick(void) {}
bool rtd_service_startup(void (*f)(void *), void *c) { (void)f; (void)c; return true; }
hal_status_t rtd_service_bootstrap(void) { return HAL_OK; }
void rtd_service_set_drdy_source(rtd_drdy_level_fn f, void *c) { (void)f; (void)c; }
void rtd_service_set_cal_store(const rtd_cal_store_t *s) { (void)s; }
void rtd_service_set_cal_permit_off(rtd_cal_permit_off_fn f, void *c) { (void)f; (void)c; }
rtd_cal_state_t rtd_service_cal_state(uint8_t ch, float *g, rtd_cal_reject_t *w) { (void)ch; (void)w; *g = 1; return RTD_CAL_CALIBRATED; }
/* The pan sensor: good, then every way in which it may be dead. The outside watchdog lives on "fresh" alone. */
static const struct { const char *is; bool have; rtd_sample_t s; } PAN[] = {
    {"good", true, {.t_c = 25, .r_ohm = 110, .spi_ok = true}},
    {"old, or never read", false, {.t_c = 25, .r_ohm = 110, .spi_ok = true}},
    {"no answer", true, {.t_c = 25, .r_ohm = 110, .spi_ok = false}},
    {"the converter's fault", true, {.t_c = 25, .r_ohm = 110, .spi_ok = true, .fault_status = 0x04}},
    {"shorted", true, {.t_c = -240, .r_ohm = 2, .spi_ok = true}},
    {"open", true, {.t_c = 850, .r_ohm = 390, .spi_ok = true}},
    {"no number", true, {.t_c = NAN, .r_ohm = 110, .spi_ok = true}},
    {"good again", true, {.t_c = 180, .r_ohm = 168, .spi_ok = true}},
};
enum { PANS = sizeof PAN / sizeof *PAN };
static unsigned pan_now;
bool rtd_service_latest_sample(rtd_sample_t *s)
{
    *s = PAN[pan_now].s;
    if (!B.own_pan) return PAN[pan_now].have;
    s->t_c = (float)B.pan;
    return isfinite(B.pan);
}
bool rtd_service_fault_status_clean(void) { return true; }
bool rtd_service_is_ready(void) { return true; }
bool platform_ui_fascia_temperature(float *t) { *t = 25; return true; }
knob_state_t platform_ui_knob_state(bool *p) { *p = false; return KNOB_ABSENT; }
bool platform_ui_init(void) { return true; }
bool platform_ui_present(void) { return true; }
hal_status_t hal_init(void) { return HAL_OK; }
void safety_wdt_init(void) {}
void check_boot_reason(void) {}
void watchdog_hardware_init(void) {}
void state_machine_init(void) {}
void state_machine_update(void) {}
static struct { bool monitor, fresh; unsigned n; } done;      /* what the last pass of the control task told the watchdog's keeper */
void state_machine_control_complete(bool m, bool r) { done.monitor = m; done.fresh = r; done.n++; }
void power_service_bootstrap(void) {}
void power_service_tick(void) {}
bool power_service_tripped(void) { return B.tripped; }
bool power_service_rest(bool on) { (void)on; return true; }
bool test_pwm_generation(void) { return true; }
n21_init_t n21_hw_start(bool (*p)(void)) { (void)p; return N21_INIT_BIND; }
n21_arm_t n21_arm_state(n21_binding_t *b) { (void)b; return N21_ARM_ARMED; }
const char *n21_fault_name(n21_fault_t f) { (void)f; return "?"; }
bool n21_request_interlock_reset(n21_binding_t *b, bool yes) { (void)b; return yes; }

/* ------------------------------------------------------------------ the clock, and the story told along it */
extern uint8_t thermal_power_cap_pct(void);
extern bool is_fan_running(void), thermal_blower_start_permitted(void);
extern const char *thermal_blower_refusal(void), *board_stop(void), *board_v15(void);
extern float read_heatsink_temperature_status(bool *), read_coil_temperature_status(bool *);
extern void thermal_board_watch_snapshot(board_watch_out_t *);
extern float read_glass_rim(void);
extern bool power_bus_fault_tripped(void);
extern bool ctrl_board_set_en_24v(bool on);

static jmp_buf over;
static int step, pause_n;
static int64_t since;
static double secs(void) { return (double)(B.us - since) * 1e-6; }
static void next(int ticks) { step++; pause_n = ticks; since = B.us; }
static bool word(const char *is, const char *want) { return is != NULL && !strcmp(is, want); }
static bool near(double a, double b, double by) { return fabs(a - b) <= by; }

static void story(void)
{
    board_watch_out_t w;
    thermal_board_watch_snapshot(&w);
    bool low;
    const float sink = read_heatsink_temperature_status(&low), coil = read_coil_temperature_status(&low);
    const bool off = exp_out(CTRL_EXP_FAN_OFF, false), loud = exp_out(CTRL_EXP_SOUNDER, false);
    static double lost;
    assert(loud == B.alarm);                                   /* J17 follows the alarm within one pass, on and off */
    if (step > 0) assert(!off);                                /* nobody asks for the left fan to be off */
    if (pause_n > 0) { pause_n--; return; }
    switch (step) {
    case 0: /* 8 s after power-up, everything well */
        if (B.us < 8000000) return;
        assert(near(sink, 48, 0.5) && near(coil, 71, 0.5) && near(w.air_c, 37, 0.5) && near(w.v15_v, 15, 0.05));
        assert(is_fan_running() && thermal_blower_start_permitted() && !board_stop() && !board_v15() && !power_fault_cause(FAULT_FAN_FAILURE));
        assert(near(B.left, B.right, 1) && B.left > 0.3 * 10500);
        assert(B.left > 0.43 * 10500 && B.fastest < 0.55 * 10500);                      /* the latch, set since power-up, is no trip: no full speed before the first START */
        assert(near(read_glass_rim(), 165, 2)); /* code 2000 on 1 k: 954 ohm; Semitec: 1064 at 160, 841 at 170 */
        B.left_stuck = true; next(0); return;
    case 1: case 3: /* a fan stops: the first one left, then right */
        assert(secs() < 4 || !thermal_blower_start_permitted()); /* no START long before a cook would end */
        if (is_fan_running() && secs() < 8) return;
        lost = secs();
        printf("%s fan stopped: found after %.1f s\n", step == 1 ? "left" : "right", lost);
        assert(lost <= 7.0 && !thermal_blower_start_permitted());
        assert(word(power_fault_cause(FAULT_FAN_FAILURE), step == 1 ? "LEFT FAN J10" : "RIGHT FAN J15"));
        B.left_stuck = B.right_stuck = false; next(120); return;
    case 2:
        assert(is_fan_running() && thermal_blower_start_permitted());
        B.right_stuck = true; next(0); return;
    case 4:
        assert(is_fan_running() && thermal_blower_start_permitted());
        B.v15 = 12.0; next(1); return;                         /* a 12 V adapter, the fans still turning */
    case 5:
        if (secs() < 0.5) { assert(!thermal_blower_start_permitted() && word(thermal_blower_refusal(), "WRONG 15 V ADAPTER") && is_fan_running()); return; }
        if (is_fan_running() && secs() < 6) return;
        printf("12 V adapter: heating ends after %.1f s\n", secs());
        assert(secs() <= 3.5 && word(power_fault_cause(FAULT_FAN_FAILURE), "WRONG 15 V ADAPTER"));
        B.v15 = 0.2; next(5); return;
    case 6:
        assert(word(power_fault_cause(FAULT_FAN_FAILURE), "15 V ADAPTER J13") && !is_fan_running());
        B.v15 = 15; next(20); return;
    case 7:
        assert(is_fan_running() && thermal_blower_start_permitted());
        B.sink = NAN; next(20); return;                        /* one bead's lead opens, then the other's */
    case 8:
        assert(!(sink > 0) && near(coil, 71, 0.5) && w.sink.state != NTC_OK && w.coil.state == NTC_OK);
        B.sink = 48; B.coil = NAN; next(20); return;
    case 9:
        if (isnan(coil)) { B.coil = 2; B.sink = 20; pause_n = 20; assert(near(sink, 48, 0.5) && w.coil.state != NTC_OK && w.sink.state == NTC_OK); return; }
        assert(near(coil, 2, 0.5) && near(sink, 20, 0.5)); /* a cold kitchen: under the processor's range, so U15's */
        B.sink = 48; B.coil = 71; B.air = 70; next(0); return;
    case 10:
        if (!board_stop() && secs() < 6) return;
        assert(secs() < 4 && word(board_stop(), "NO AIR OVER THE BOARD") && thermal_power_cap_pct() == 0 && !thermal_blower_start_permitted());
        assert(word(power_fault_cause(FAULT_OVER_TEMP), "NO AIR OVER THE BOARD"));
        B.air = 37; B.sink = 80; next(20); return;             /* a hot heatsink: both fans at full speed, whichever chip drives them */
    case 11:
        if (secs() < 12) return;
        assert(B.left > 10000 && B.right > 10000);
        B.sink = 48; B.no_u15 = true; next(3); return;
    case 12:
        assert(!thermal_blower_start_permitted() && word(thermal_blower_refusal(), "15 V ADAPTER J13") && isnan(read_glass_rim()));
        B.no_u15 = false; B.alarm = true; next(3); return;
    case 13:
        B.alarm = false; B.chip_gone = true; next(0); return;  /* the fan chip stops answering: the right fan has no reading any more */
    case 14:
        if (is_fan_running() && secs() < 8) return;
        assert(secs() <= 7.0 && word(power_fault_cause(FAULT_FAN_FAILURE), "RIGHT FAN J15"));
        B.chip_gone = false; next(120); return;
    case 15: /* the read-backs of the power board */
        assert(is_fan_running() && !power_bus_fault_tripped() && !power_24v_word() && B.relay_ticks > 1000);
        B.gate_on = true; assert(power_bus_fault_tripped());   /* PERMIT low while it drives */
        B.permit = true; assert(!power_bus_fault_tripped());
        B.bus_fault = true; assert(power_bus_fault_tripped());
        next(5); return;
    case 16:
        assert(!power_24v_word() && !power_fault_cause(FAULT_IGBT_SHORT));
        B.lost_24v = true; next(4); return;
    case 17:
        assert(word(power_24v_word(), "24 V LOST: TOO HOT?"));
        assert(ctrl_board_set_en_24v(true) && B.level[46] == 1 && ctrl_board_set_en_24v(false) && B.level[46] == 0);  /* GPIO46: K2 */
        assert(ctrl_board_set_run_en(true) && B.level[14] == 1 && ctrl_board_set_run_en(false) && B.level[14] == 0);  /* GPIO14: RUN_EN */
        assert(ctrl_board_run_en_kill() && !ctrl_board_set_run_en(true) && B.level[14] == 0 && ctrl_board_run_en_killed());
        longjmp(over, 1);
    }
}

/* ------------------------------------------------------------------ everything that is to give full speed, before the first START and after a cook
 * In the program before 2026-12-29 the latch, set since power-up, gave full speed by itself and so covered every fault before the first START.
 * Now it does not: each fault must say so itself. One row for everything the fans' code, START, the power stage and the state machine look at;
 * a new input stops the build or the loop below until it has its row. */
extern float thermal_box_fan_speed(void);
extern void thermal_set_sensor_faults(bool rim, bool coil), fan_set_speed(fan_speed_t);
static void exp_pin(unsigned bit, bool up) { uint8_t *r = &B.exp[TCA9555_REG_INPUT0 + bit / 8]; *r = (uint8_t)(up ? *r | 1u << bit % 8 : *r & ~(1u << bit % 8)); }
#define WRONG(name, what) static void name(void) { what; }
WRONG(nothing, (void)0)
WRONG(exp_silent, B.exp_gone = true)
WRONG(sink_trip, exp_pin(CTRL_EXP_HS_FAULT_RB, true))
WRONG(coil_trip, exp_pin(CTRL_EXP_COIL_FAULT_RB, true))
WRONG(pan_trip, exp_pin(CTRL_EXP_RTD_FAULT_RB, true))
WRONG(rail_out, exp_pin(CTRL_EXP_RAIL_OK_RB, false))
WRONG(watchdog_out, exp_pin(CTRL_EXP_SUP_RUN_OK_RB, false))
WRONG(ps3_out, exp_pin(CTRL_EXP_BLW_PG, false); B.left_stuck = true)
WRONG(sink_open, B.sink = NAN)
WRONG(coil_open, B.coil = NAN)
WRONG(sink_cold, B.sink = -20)
WRONG(coil_cold, B.coil = -20)
WRONG(sink_two, B.sink_adc = 25)
WRONG(coil_fault, thermal_set_sensor_faults(false, true))
WRONG(rim_fault, thermal_set_sensor_faults(true, false))
WRONG(sink_64, B.sink = 64)
WRONG(sink_67, B.sink = 67)
WRONG(coil_91, B.coil = 91)
WRONG(air_open, B.air = NAN)
WRONG(air_53, B.air = 53)
WRONG(air_70, B.air = 70)
WRONG(u15_gone, B.no_u15 = true)
WRONG(v15_12, B.v15 = 12)
WRONG(v15_none, B.v15 = 0.2)
WRONG(rim_missing, B.rim = 4090)
WRONG(pan_none, B.pan = NAN)
WRONG(pan_rim_none, B.pan = NAN; B.rim = 4095; B.rim_open = true)
WRONG(pan_250, B.pan = 250)
WRONG(glass_hot, B.rim = 550)
WRONG(left_stops, B.left_stuck = true)
WRONG(right_stops, B.right_stuck = true)
WRONG(chip_silent, B.chip_gone = true)
WRONG(still_flows, B.still_on = true)
WRONG(stage_fault, B.fault = N21_FAULT_WALL_SENSOR)
WRONG(service_trip, B.tripped = true)
WRONG(no_24v, B.lost_24v = B.bus_fault = true)
WRONG(k2_no_24v, B.k2_open = B.bus_fault = true)
WRONG(bus_fault, B.bus_fault = true)
WRONG(no_bus, B.no_bus = true)
WRONG(mains_out, B.mains_gone = B.lost_24v = B.bus_fault = true)
WRONG(no_binding, B.no_binding = true)
WRONG(sm_stop, fan_set_speed(FAN_SPEED_MAX))
WRONG(hot_reset, B.sink = 54; B.coil = 69; B.air = 51; B.pan = 139)
enum { FULL = 100, REST = 35 };
static const struct fan_row { const char *is; void (*wrong)(void); int before, after; } ROW[] = { /* the settled speed, %; after: a cook, STOP, the latch clear.
    * There nothing has changed but the pan's share, a stopped fan (the other then has to do for both) and the row of power that flows; with the latch up it is full speed whatever the reason */
    {"nothing (control)", nothing, REST, REST},
    {"expander silent", exp_silent, FULL, FULL},
    {"heatsink comparator", sink_trip, FULL, FULL},
    {"coil comparator", coil_trip, FULL, FULL},
    {"pan sensor's comparator", pan_trip, FULL, REST},
    {"3.3 V out of its window", rail_out, FULL, REST},
    {"supervisor / watchdog out", watchdog_out, FULL, REST},
    {"left fan's supply PS3 out", ps3_out, FULL, FULL},
    {"heatsink bead open", sink_open, FULL, FULL},
    {"coil bead open", coil_open, FULL, FULL},
    {"heatsink too cold to read", sink_cold, FULL, FULL},
    {"coil too cold to read", coil_cold, FULL, FULL},
    {"heatsink bead: two readings", sink_two, FULL, FULL},
    {"coil sensor fault (state machine)", coil_fault, FULL, FULL},
    {"rim sensor fault (state machine)", rim_fault, FULL, REST},
    {"heatsink 64 C", sink_64, 94, 94},
    {"heatsink 67 C", sink_67, FULL, FULL},
    {"coil 91 C", coil_91, FULL, FULL},
    {"board air bead J2 open", air_open, FULL, REST},
    {"board air 53 C", air_53, FULL, FULL},
    {"board air 70 C", air_70, FULL, FULL},
    {"U15 gone", u15_gone, FULL, REST},
    {"15 V adapter gives 12 V", v15_12, FULL, REST},
    {"15 V adapter gone", v15_none, FULL, FULL},
    {"rim bead J12 not plugged in", rim_missing, FULL, REST},
    {"no pan reading, rim cool", pan_none, FULL, REST},
    {"no pan reading, no rim reading", pan_rim_none, FULL, 67},
    {"pan 250 C", pan_250, 67, 67},
    {"glass over 250 C, pan taken off", glass_hot, 67, 67},
    {"left fan stopped", left_stops, FULL, FULL},
    {"right fan stopped", right_stops, FULL, FULL},
    {"fan chip silent", chip_silent, FULL, FULL},
    {"power flows with the gates off", still_flows, FULL, FULL},
    {"power stage: any latched fault", stage_fault, FULL, REST},
    {"power service tripped", service_trip, FULL, REST},
    {"24 V lost (K18, J3)", no_24v, FULL, REST},
    {"24 V never came (K18, J3)", k2_no_24v, FULL, REST},
    {"BUS_FAULT up", bus_fault, FULL, REST},
    {"no bus reading", no_bus, FULL, REST},
    {"mains gone, 15 V there", mains_out, FULL, REST},
    {"power stage refused its settings", no_binding, FULL, FULL},
    {"any stop of the state machine", sm_stop, FULL, REST},
    {"reset with a hot cooker, all in limits", hot_reset, REST, REST},
};
enum { ROWS = sizeof ROW / sizeof *ROW };
/* A field more in one of these is a new thing that can be wrong: give it a row, then the new size. */
_Static_assert(sizeof(ctrl_exp_inputs_t) == 8 && sizeof(n21_status_rb_t) == 6, "a new input: a row in ROW[]");
_Static_assert(sizeof(platform_fault_seen_t) == 32 && sizeof(board_watch_out_t) == 48, "a new cause: a row in ROW[]");
_Static_assert(N21_FAULT_K1_OPEN == 15, "a new fault of the power stage: see the loop in table()");

static enum { STORY, BEFORE, BEFORE_LATE, AFTER, SLOW, WORN } mode;
static void (*wrong)(void), (*right)(void);
static double end_s, right_s = 2, look_s = 90; /* look_s: when BEFORE is read */
static void told(void)                                         /* one run of the table */
{
    const double t = (double)B.us * 1e-6;
    static bool done_wrong, done_right;
    const double at = mode == BEFORE ? 0 : mode == BEFORE_LATE ? 20 : 150;
    if (mode == AFTER && t >= 12 && t < 32) { exp_pin(CTRL_EXP_LATCHED_FAULT_RB, false); B.gate_on = t >= 13; B.tank = 25; B.halves++; }
    else if (mode == AFTER) B.gate_on = false;
    if (!done_wrong && t >= at) {
        if (at > 0 && fabsf(thermal_box_fan_speed() - 0.35f) > 0.005f) { printf("not at rest before the fault: %.2f\n", (double)thermal_box_fan_speed()); fflush(stdout); _exit(1); }
        wrong(); done_wrong = true;
    }
    if (right && !done_right && t >= at + right_s) { right(); done_right = true; }
    if (t >= end_s) longjmp(over, 1);
}
/* In a process of its own: the program's statics start as at power-up. Returns the speed told in the end, %. */
static int run(int m, void (*w)(void), void (*r)(void))
{
    int fd[2], st;
    assert(pipe(fd) == 0);
    fflush(NULL);
    const pid_t p = fork();
    assert(p >= 0);
    if (p == 0) {
        mode = m; wrong = w; right = r;
        end_s = m == BEFORE ? look_s : m == BEFORE_LATE ? 110 : 240;
        B.sink = 45; B.coil = 60; B.pan = 90; B.rim = 3300; B.own_pan = true;
        if (m == BEFORE) wrong();
        init_peripherals();
        if (!setjmp(over)) monitor_task(NULL);
        const int pct = (int)lround(100 * (double)thermal_box_fan_speed());
        _exit(write(fd[1], &pct, sizeof pct) == sizeof pct ? 0 : 1);
    }
    int pct = -1;
    close(fd[1]);
    if (read(fd[0], &pct, sizeof pct) != sizeof pct) pct = -1;
    close(fd[0]);
    assert(waitpid(p, &st, 0) == p);
    if (st != 0) pct = -1; /* the child has said why */
    return pct;
}
static unsigned one_pin;
static bool one_up;
static n21_fault_t one_fault;
WRONG(pin, exp_pin(one_pin, one_up))
WRONG(pin_back, exp_pin(one_pin, !one_up))
WRONG(a_fault, B.fault = one_fault)
WRONG(latch_off, exp_pin(CTRL_EXP_LATCHED_FAULT_RB, false))
WRONG(latch_on, exp_pin(CTRL_EXP_LATCHED_FAULT_RB, true))
WRONG(bus_fine, B.bus_fault = false)
WRONG(slow_start, B.k2_open = B.bus_fault = true; B.pan = NAN; B.binding.wall_seen = false)
WRONG(started, B.k2_open = B.bus_fault = false; B.pan = 25; B.binding.wall_seen = true)
static void table(bool only_print)
{
    int bad = 0;
    printf("speed the fans are told, %%: before the first START (from power-up / from 20 s on), after a cook with the latch clear\n");
    for (unsigned k = 0; k < ROWS; k++) {
        const int a = run(BEFORE, ROW[k].wrong, NULL), b = run(BEFORE_LATE, ROW[k].wrong, NULL), c = run(AFTER, ROW[k].wrong, NULL);
        const bool ok = a == ROW[k].before && b == ROW[k].before && c == ROW[k].after;
        printf("%-40s %4d %4d %4d%s\n", ROW[k].is, a, b, c, ok || only_print ? "" : "   WRONG");
        bad += !ok;
    }
    if (only_print) return;
    /* Soon, too: what is wrong from power-up on is at full speed 20 s after it. The three times in latch_counts() may be 10 s at most. */
    look_s = 20;
    for (unsigned k = 0; k < ROWS; k++) {
        const int a = ROW[k].before == FULL ? run(BEFORE, ROW[k].wrong, NULL) : FULL;
        if (a != FULL) { bad++; printf("%-40s %4d %% 20 s after power-up   WRONG\n", ROW[k].is, a); }
    }
    look_s = 90;
    /* All 16 pins of the expander the other way round: what is not in this list must give full speed. */
    const unsigned quiet = 1u << CTRL_EXP_CM_HA_OK_RB | 1u << CTRL_EXP_CM_LA_OK_RB | 1u << CTRL_EXP_SOUNDER | 1u << 4 | 1u << CTRL_EXP_RTD_FOOD_DRDY_N | 1u << CTRL_EXP_RTD_FOOD_CS_N
                         | 1u << CTRL_EXP_RTD_DRDY | 1u << CTRL_EXP_LATCHED_FAULT_RB | 1u << CTRL_EXP_FAN_OFF | 1u << CTRL_EXP_BAY_FAN_ALERT_N;
    const uint16_t idle = (uint16_t)(B.exp[TCA9555_REG_INPUT0] | B.exp[TCA9555_REG_INPUT1] << 8);
    for (one_pin = 0; one_pin < 16; one_pin++) {
        one_up = !(idle >> one_pin & 1);
        const int a = run(BEFORE_LATE, pin, NULL), want = quiet >> one_pin & 1 ? REST : FULL;
        if (a != want) { bad++; printf("expander pin %u the other way round: %d %%, not %d   WRONG\n", one_pin, a, want); }
    }
    for (int f = 1; f <= N21_FAULT_K1_OPEN; f++) {
        one_fault = (n21_fault_t)f;
        const int a = run(BEFORE_LATE, a_fault, NULL);
        if (a != FULL) { bad++; printf("power stage fault %d: %d %%   WRONG\n", f, a); }
    }
    /* As before 2026-12-29 also this: what came and went keeps full speed until START clears the latch (a blink of 0.2 s does not), */
    one_pin = CTRL_EXP_COIL_FAULT_RB; one_up = true;
    const int went = run(BEFORE_LATE, pin, pin_back), blink = (right_s = 0.2, run(BEFORE_LATE, bus_fault, bus_fine));
    right_s = 5.9;                                             /* relay K2 takes this long at every switch-on: still quiet */
    const int slow = run(BEFORE, slow_start, started);
    /* and the latch, once cleared by the START press, is a trip when it comes up again, though the coil was never on. */
    right_s = 0.2;
    const int again = run(BEFORE_LATE, latch_off, latch_on), off = run(BEFORE_LATE, latch_off, NULL), later = run(AFTER, latch_on, NULL);
    printf("coil comparator up for 2 s: %d %%; BUS_FAULT for 0.2 s: %d %%; relay K2 closed after 5.9 s: %d %%; latch cleared: %d %%, and up again before any heat: %d %%, after a cook: %d %%\n", went, blink, slow, off, again, later);
    assert(went == FULL && blink == REST && slow == REST && off == REST && again == FULL && later == FULL);
    assert(bad == 0);
}

/* A fan that turns too slowly but has not stopped: the coil gets 26.5 A at most, for any of the two fans, from their revolutions, and all of it
 * again 10 s after both are right. It is no fault, and it hides none: at 70 % the heat still ends. */
static int slow_case;
static void slow_step(void)
{
    const double t = (double)B.us * 1e-6;
    double *lags = slow_case & 1 ? &B.right_lags : &B.left_lags;
    const int k = (int)(t * 10 + 0.5);
    static bool ended;
    if (slow_case >= 6) { /* 70 %: stopped, by the rule there was */
        if (k == 1000) *lags = 0.30;
        if (k > 1000 && !is_fan_running()) ended = true;
        if (k == 1080) { assert(ended && !thermal_blower_start_permitted() && thermal_power_cap_pct() == 0 && word(power_fault_cause(FAULT_FAN_FAILURE), slow_case & 1 ? "RIGHT FAN J15" : "LEFT FAN J10")); longjmp(over, 1); }
        return;
    }
    if (k > 100) assert(is_fan_running() && thermal_blower_start_permitted() && thermal_power_cap_pct() == 100 && (k > 1500 || thermal_box_fan_speed() < 0.36f)); /* never a fault, nor full speed */
    if (k == 60) assert(!B.clamped);                           /* nothing is known yet, and nothing can heat */
    if (k >= 800 && k <= 1000) assert(!B.clamped);
    if (k == 1000) *lags = slow_case == 5 ? 0.07 : 0.15;       /* 93 %, or 85 */
    if (slow_case == 5) { assert(k < 1000 || !B.clamped); if (k == 1500) longjmp(over, 1); return; }
    if (k >= 1070 && k <= 1500) assert(B.clamped && near(B.clamp_a, 26.5, 1e-6));
    if (k == 1500) thermal_set_sensor_faults(false, true);     /* the coil sensor's own, lower limit stays */
    if (k >= 1502 && k <= 1505) assert(B.clamped && near(B.clamp_a, 17.5, 1e-6));
    if (k == 1505) thermal_set_sensor_faults(false, false);
    if (k == 1510) *lags = slow_case >= 2 ? 0.9 * 0.15 : 0;    /* a little better is not right: 86.5 % */
    if (slow_case >= 2) { if (k > 1512 && k < 2500) assert(B.clamped); if (k == 2500) longjmp(over, 1); return; }
    if (k > 1512 && k < 1600) assert(B.clamped && near(B.clamp_a, 26.5, 1e-6));
    if (k == 1670) { assert(!B.clamped); thermal_set_sensor_faults(false, true); }
    if (k == 1675) { assert(B.clamped && near(B.clamp_a, 17.5, 1e-6)); longjmp(over, 1); }
}
/* A fan with a top speed, at full current from 20 s on, the coil held as the program asks and the wall current with it. The fans are told what 28 A
 * needs while it is held, so the fan stays slow, without a pause, and under 80 % it is still found. */
static const int TOP[] = {76, 78, 84, 88, 92};
static int top, which; /* which: 0 the left, 1 the right, 2 both */
static void worn_step(void)
{
    const int k = (int)((double)B.us * 1e-5 + 0.5);
    static bool ended;
    if (k < 200) return;
    ended |= !is_fan_running();
    B.gate_on = !ended;
    B.tank = ended ? 0 : B.clamped ? B.clamp_a : 28;
    B.wall_a = ended ? 0 : 15 * B.tank * B.tank / 784;
    B.halves++;
    if (top < 80 && k == 400) { assert(ended && thermal_power_cap_pct() == 0); longjmp(over, 1); }
    if (top >= 80) assert(!ended && thermal_power_cap_pct() == 100);
    if (k >= 400) assert(top < 80 || B.clamped == (top < 90));
    if (k >= 400) assert(thermal_box_fan_speed() > 0.999f);
    if (k == 3000) longjmp(over, 1);
}
static void slow_fans(void)
{
    for (int i = 0; i < 15; i++) {
        int st;
        fflush(NULL);
        const pid_t p = fork();
        assert(p >= 0);
        if (p == 0) {
            mode = WORN; top = TOP[i / 3]; which = i % 3;
            if (which != 1) B.left_loss = 1 - top / 100.0;
            if (which != 0) B.right_loss = 1 - top / 100.0;
            B.sink = 45; B.coil = 60; B.pan = 90; B.rim = 3300; B.own_pan = true;
            exp_pin(CTRL_EXP_LATCHED_FAULT_RB, false);
            init_peripherals();
            if (!setjmp(over)) monitor_task(NULL);
            _exit(0);
        }
        assert(waitpid(p, &st, 0) == p);
        if (st != 0) printf("a fan with a top speed of %d %%, %s: wrong\n", TOP[i / 3], i % 3 == 0 ? "left" : i % 3 == 1 ? "right" : "both");
        assert(st == 0);
    }
    for (slow_case = 0; slow_case < 8; slow_case++) {
        int st;
        fflush(NULL);
        const pid_t p = fork();
        assert(p >= 0);
        if (p == 0) {
            mode = SLOW;
            B.sink = 45; B.coil = 60; B.pan = 90; B.rim = 3300; B.own_pan = true;
            exp_pin(CTRL_EXP_LATCHED_FAULT_RB, false);
            init_peripherals();
            if (!setjmp(over)) monitor_task(NULL);
            _exit(0);
        }
        assert(waitpid(p, &st, 0) == p);
        if (st != 0) printf("slow fan, case %d: wrong\n", slow_case);
        assert(st == 0);
    }
    printf("slow fans: the coil's limit follows, the stop stays\n");
}

/* One pass of the control task with each of them; the monitor task has gone round before every second pass. */
static bool in_control;
static void control_pass(void)
{
    static unsigned pass;
    assert(done.n == ++pass);
    const bool good = pan_now == 0 || pan_now == PANS - 1;
    if (done.fresh != good) printf("pan sensor %s: the watchdog is told %s\n", PAN[pan_now].is, done.fresh ? "fresh" : "not fresh");
    assert(done.fresh == good && done.monitor == (pass % 2u == 0u) && !atomic_load(&monitor_progress));
    if (pass % 2u == 0u && ++pan_now == PANS) longjmp(over, 1);
    atomic_store(&monitor_progress, pass % 2u == 1u);
}
void vTaskDelayUntil(TickType_t *last, TickType_t ms)
{
    (void)last;
    if (in_control) { control_pass(); return; }
    for (TickType_t t = 0; t < ms; t += 10) {
        B.us += 10000;
        const double full = 10500, duty = B.chip_gone ? 1 : B.fan[EMC2301_REG_FAN_SETTING] / 255.0, want = 2000 + (full - 2000) * duty;
        const bool power = B.v15 > 9;
        B.left += ((power && !B.left_stuck && !exp_out(CTRL_EXP_FAN_OFF, false) ? fmin(want * (1 - B.left_lags), full * (1 - B.left_loss)) : 0) - B.left) * 0.01;   /* 1 s behind */
        B.right += ((power && !B.right_stuck ? fmin(want * (1 - B.right_lags), full * (1 - B.right_loss)) : 0) - B.right) * 0.01;
        if (B.right > B.fastest) B.fastest = B.right;
        B.pulses += B.left / 60 * 2 * 0.01;
        const double c = B.right > 960 ? 7864320 / B.right : 8191;
        B.fan[EMC2301_REG_TACH_HIGH] = (uint8_t)((unsigned)c >> 5);
        B.fan[EMC2301_REG_TACH_LOW] = (uint8_t)((unsigned)c << 3);
        (void)ctrl_board_poll_expander();
        power_relay_tick();
    }
    if (mode == STORY) story(); else if (mode == SLOW) slow_step(); else if (mode == WORN) worn_step(); else told();
}
int main(int argc, char **argv)
{
    B.sink = 48; B.coil = 71; B.air = 37; B.v15 = 15;
    memset(B.exp, 0xFF, sizeof B.exp);                         /* TCA9555 at power-up: every pin an input */
    B.exp[TCA9555_REG_INPUT1] = (uint8_t)(1u << (CTRL_EXP_SUP_RUN_OK_RB - 8) | 1u << (CTRL_EXP_BLW_PG - 8) | 1u << (CTRL_EXP_LATCHED_FAULT_RB - 8)); /* the latch comes up set */
    B.fan[EMC2301_REG_PRODUCT_ID] = EMC2301_PRODUCT_ID; B.fan[EMC2301_REG_MFR_ID] = EMC2301_MFR_ID;
    B.binding.ops.read_status = read_status;
    B.binding.wall_seen = true;
    const bool only_print = argc > 1 && !strcmp(argv[1], "table");
    table(only_print);
    if (only_print) return 0;
    slow_fans();
    init_peripherals();
    if (!setjmp(over)) monitor_task(NULL);
    assert(step == 17);
    in_control = true;
    atomic_store(&monitor_progress, false);
    if (!setjmp(over)) control_task(NULL);
    assert(pan_now == PANS);
    printf("the target's own files: ok, %.0f s of the box\n", (double)B.us * 1e-6);
    return 0;
}
