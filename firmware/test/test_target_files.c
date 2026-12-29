/* The target's own files on the host: main.c's monitor loop, thermal_io.c, platform_esp32.c and controller_board_esp32.c as they are, with small
 * fake ESP headers (esp_stub/) and a small box around them: two fans, the beads through U15 and the processor's ADC, the 15 V adapter, the
 * expander's pins, the fan chip's registers. The decisions have their own tests; this one is about the wires between them, where a wrong channel
 * or a swapped sign went unnoticed before (review of 2026-12-29). Codes and counts are worked out from the parts. Nothing here is measured. */
#include <setjmp.h>
#include <string.h>
#include "../main/main.c"
#include "driver/i2c_master.h"
#include "driver/pulse_cnt.h"
#include "driver/gpio.h"

/* ------------------------------------------------------------------ the box */
static struct {
    int64_t us;
    double sink, coil, air, v15;               /* C, C, C, V. NAN: that lead is open */
    bool left_stuck, right_stuck, no_u15, alarm, chip_gone, bus_fault, permit, gate_on, lost_24v;
    double left, right;                        /* rpm */
    double pulses;
    uint8_t exp[8], fan[256];                  /* TCA9555 and EMC2301 registers */
    int level[64];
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
    if (d->addr == CTRL_TCA9555_ADDR) { assert(r < 8); return &B.exp[r]; }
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
n21_binding_t *n21_hw_binding(void) { return &B.binding; }
bool n21_u15(n21_binding_t *b, n21_u15_t *u)
{
    (void)b;
    *u = (n21_u15_t){.rim_mean = 2000, .oldest_us = B.no_u15 ? 0 : (uint64_t)B.us};
    u->code[1] = (uint16_t)lround(2500 * 4096 / SUPPLY);       /* the datasheets' and the schematic's channel numbers, not the firmware's names */
    u->code[2] = ratio(isnan(B.air) ? NAN : ntc_channel_r_at(&THERMAL_NTC_COIL, (float)B.air), 10e3);
    u->code[3] = (uint16_t)lround(B.v15 * 0.10794 * 4096 / (SUPPLY / 1000));
    u->code[4] = ratio(sink_r(), 30e3);
    u->code[5] = ratio(coil_r(), 16.5e3);
    u->code[6] = 2000;
    return true;
}
bool n21_hw_thermal_mv(float mv[N21_THERMAL_COUNT], uint32_t age)
{
    (void)age;
    mv[0] = pin_mv(sink_r(), 30e3);                            /* GPIO6, 7, 8, 9: heatsink, coil, bay, rim */
    mv[1] = pin_mv(coil_r(), 16.5e3);
    mv[2] = NAN;
    mv[3] = 1500;
    return true;
}
void n21_telemetry(n21_binding_t *b, n21_telemetry_t *t)
{
    (void)b;
    *t = (n21_telemetry_t){.k2 = RELAY24_ON, .zc_locked = true, .vbus_mv = B.lost_24v ? 5 : 900, .gate_on = B.gate_on, .pads_live = true,
                           .bus_v = 170, .sample_us = (uint64_t)B.us};
}
void n21_relay_tick(n21_binding_t *b) { assert(b == &B.binding); B.relay_ticks++; }
bool n21_set_aux_allowance(n21_binding_t *b, float a) { (void)b; (void)a; return true; }
bool n21_set_thermal_tank_limit(n21_binding_t *b, bool on, float a) { (void)b; (void)on; (void)a; return true; }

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
bool rtd_service_latest_sample(rtd_sample_t *s) { *s = PAN[pan_now].s; return PAN[pan_now].have; }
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
bool power_service_tripped(void) { return false; }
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
        B.left += ((power && !B.left_stuck && !exp_out(CTRL_EXP_FAN_OFF, false) ? want : 0) - B.left) * 0.01;   /* 1 s behind */
        B.right += ((power && !B.right_stuck ? want : 0) - B.right) * 0.01;
        B.pulses += B.left / 60 * 2 * 0.01;
        const double c = B.right > 960 ? 7864320 / B.right : 8191;
        B.fan[EMC2301_REG_TACH_HIGH] = (uint8_t)((unsigned)c >> 5);
        B.fan[EMC2301_REG_TACH_LOW] = (uint8_t)((unsigned)c << 3);
        (void)ctrl_board_poll_expander();
        power_relay_tick();
    }
    story();
}
int main(void)
{
    B.sink = 48; B.coil = 71; B.air = 37; B.v15 = 15;
    memset(B.exp, 0xFF, sizeof B.exp);                         /* TCA9555 at power-up: every pin an input */
    B.exp[TCA9555_REG_INPUT1] = (uint8_t)(1u << (CTRL_EXP_SUP_RUN_OK_RB - 8) | 1u << (CTRL_EXP_BLW_PG - 8));
    B.fan[EMC2301_REG_PRODUCT_ID] = EMC2301_PRODUCT_ID; B.fan[EMC2301_REG_MFR_ID] = EMC2301_MFR_ID;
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
