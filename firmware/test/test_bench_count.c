/* `bench count CONFIRM`: the bench part of main/diag_console.c as it stands (cut_edge_console.py), on stand-ins for the cooker around it. One look each
 * tick, 30000 of them, only while everything allows the qualification itself, and none after the first that fails. */
#define CONFIG_TEMPER_BENCH_COOKER 1
#define CONFIG_TEMPER_BENCH_EDGE 0
#define CONFIG_TEMPER_POWER_MODE_BENCH 1
#include <assert.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include "diag_cmd.h"
#include "n21_hw.h"

typedef int portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED 0
static int critical;
static void portENTER_CRITICAL(portMUX_TYPE *m) { (void)m; assert(!critical++); }
static void portEXIT_CRITICAL(portMUX_TYPE *m) { (void)m; assert(!--critical); }
static char said[8000];
static void say(const char *tag, const char *f, ...) __attribute__((format(printf, 2, 3)));
static void say(const char *tag, const char *f, ...)
{
    (void)tag;
    va_list a;
    va_start(a, f);
    const size_t n = strlen(said);
    vsnprintf(said + n, sizeof said - n, f, a);
    va_end(a);
}
#define ESP_LOGW say
#define ESP_LOGI say
#define ESP_LOGE say
static const char *TAG = "diag";
static struct {
    uint32_t ms;
    system_state_t state;
    fault_code_t fault;
    bool run_en_low, comparators, rtd, killed, safe_mode, rtd_busy;
    n21_binding_t b;
    unsigned looks, fail_at, starts, stops;
} S;
static struct { bool active; } s_blower, s_fan, s_scan, s_screen;
static uint32_t now_ms(void) { return S.ms; }
bool ctrl_board_run_en_low(void) { return S.run_en_low; }
bool ctrl_board_run_en_killed(void) { return S.killed; }
bool is_safe_mode_active(void) { return S.safe_mode; }
bool rtd_service_cal_busy(void) { return S.rtd_busy; }
system_state_t state_machine_get_state(void) { return S.state; }
fault_code_t state_machine_get_fault(void) { return S.fault; }
bool thermal_bench_cooling_proven(void) { return true; }
bool test_hardware_comparators(void) { return S.comparators; }
bool test_rtd_sensor(void) { return S.rtd; }
bool test_fan_operation(void) { return true; }
bool thermal_blower_start_permitted(void) { return true; }
bool check_safety_interlocks(void) { return false; }
n21_binding_t *n21_hw_binding(void) { return &S.b; }
n21_hw_looks_t n21_hw_looks(void) { return (n21_hw_looks_t){.pads = S.looks, .slowest_ns = 2600}; }
bool n21_request_interlock_reset(n21_binding_t *b, bool confirmed) { (void)b; (void)confirmed; return true; }
bool n21_bench_start(n21_binding_t *b, uint32_t ms, bool confirmed) { (void)b; (void)ms; (void)confirmed; S.starts++; return true; }
bool n21_bench_poll(n21_binding_t *b) { (void)b; return false; }
void n21_bench_stop(n21_binding_t *b) { b->bench_active = false; S.stops++; }
bool n21_bench_qualify(n21_binding_t *b, bool confirmed)
{
    assert(confirmed && !critical && S.run_en_low && !S.killed && !b->fault);
    if (++S.looks != S.fail_at) return true;
    b->fault = N21_FAULT_PWM;
    return false;
}
bool bench_pwm_qualified(void);
bool bench_application_permit(void);
void bench_control_tick(void);
bool diag_console_line(const char *line, bool overflow);
#include "bench_part.inc"
bool diag_console_line(const char *line, bool overflow)
{
#include "line_part.inc"
    return false;
}

static void fresh(void)
{
    memset(&S, 0, sizeof S);
    S.ms = 100000;
    S.state = STATE_IDLE;
    S.run_en_low = S.comparators = S.rtd = true;
    S.b.mode = N21_MODE_BENCH;
    s_qualified = s_inflight = false;
    s_count_left = 0;
    s_cmd = BENCH_NONE;
    said[0] = 0;
}
static void type(const char *line) { assert(diag_console_line(line, false)); }
static void ticks(unsigned n) { while (n--) { bench_control_tick(); S.ms += 10; } }

int main(void)
{
    fresh(); type("bench count CONFIRM"); ticks(1);
    assert(!S.looks && bench_reserved() && !bench_pwm_qualified());
    ticks(29999); assert(S.looks == 29999 && !strstr(said, "none failed") && bench_reserved());
    ticks(50); assert(S.looks == 30000 && strstr(said, "30000 looks, none failed") && strstr(said, "slowest pass 2600 ns") && !bench_reserved() && !bench_pwm_qualified());
    /* the whole night: 8 hours, and it ends like the short one */
    fresh(); type("bench count night CONFIRM"); ticks(1);
    for (unsigned k = 0; k < 479u; k++) { ticks(6000); said[0] = 0; }
    ticks(5999); assert(S.looks == 2879999u && !strstr(said, "none failed") && bench_reserved());
    ticks(50); assert(S.looks == 2880000u && strstr(said, "2880000 looks, none failed") && !bench_reserved() && !bench_pwm_qualified());
    fresh(); S.fail_at = 1000000; type("bench count night CONFIRM"); ticks(900000); said[0] = 0; ticks(200000);
    assert(S.looks == 1000000u && strstr(said, "a look FAILED after 999999 good looks") && !bench_reserved());
    /* a short one after a stopped long one is a short one */
    fresh(); type("bench count night CONFIRM"); ticks(9); type("bench stop"); ticks(2); S.looks = 0; type("bench count CONFIRM"); ticks(30050); assert(S.looks == 30000u);
    /* the first that fails ends it, and it says after how many; nothing begins again under the fault */
    fresh(); S.fail_at = 1234; type("bench count CONFIRM"); ticks(5000);
    assert(S.looks == 1234 && strstr(said, "a look FAILED after 1233 good looks") && !strstr(said, "none failed") && !bench_reserved());
    type("bench count CONFIRM"); ticks(9); assert(S.looks == 1234);
    /* stopped, or another line in between: that line is not carried out */
    fresh(); type("bench count CONFIRM"); ticks(11); type("bench stop"); ticks(20); assert(S.looks == 10 && S.stops == 1 && !bench_reserved());
    fresh(); type("bench count CONFIRM"); ticks(11); type("bench start 200 CONFIRM"); ticks(20); assert(S.looks == 10 && !S.starts && !bench_reserved() && strstr(said, "not allowed now"));
    /* qualified before: not any more */
    fresh(); type("bench qualify CONFIRM"); ticks(1); assert(bench_pwm_qualified()); type("bench count CONFIRM"); ticks(3); assert(!bench_pwm_qualified() && S.looks == 3);
    /* whatever forbids the qualification forbids this, before it and in the middle of it */
    bool *const bad[] = {&S.killed, &S.safe_mode, &S.rtd_busy}, *const good[] = {&S.run_en_low, &S.comparators, &S.rtd};
    for (int k = 0; k < 8; k++)
        for (int late = 0; late < 2; late++) {
            fresh();
            if (late) { type("bench count CONFIRM"); ticks(8); assert(S.looks == 7); }
            if (k < 3) *bad[k] = true;
            else if (k < 6) *good[k - 3] = false;
            else if (k == 6) S.fault = (fault_code_t)(FAULT_NONE + 1);
            else S.state = STATE_FAULT;
            if (!late) type("bench count CONFIRM");
            ticks(9);
            assert(S.looks == (late ? 7u : 0u) && !s_count_left);
        }
    fresh(); S.b.mode = N21_MODE_COMMISSIONED; type("bench count CONFIRM"); ticks(9); assert(!S.looks);
    fresh(); type("bench count CONFIRM"); S.ms += 101; ticks(9); assert(!S.looks); /* an old line */
    puts("bench count: all passed");
    return 0;
}
