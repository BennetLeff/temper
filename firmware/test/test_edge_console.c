/* From the typed line to the shot, image "bench-edge": the bench part of main/diag_console.c as it stands (cut_edge_console.py), with the real line
 * readers, on stand-ins for the cooker around it. After the reviewer's harness of 2026-12-30. */
#define CONFIG_TEMPER_BENCH_COOKER 1
#define CONFIG_TEMPER_BENCH_EDGE 1
#define CONFIG_TEMPER_POWER_MODE_BENCH 1
#include <assert.h>
#include <stdarg.h>
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include "diag_cmd.h"
#include "n21_binding.h"

typedef int portMUX_TYPE;
#define portMUX_INITIALIZER_UNLOCKED 0
static int critical;
static void portENTER_CRITICAL(portMUX_TYPE *m) { (void)m; assert(!critical++); }
static void portEXIT_CRITICAL(portMUX_TYPE *m) { (void)m; assert(!--critical); }

static char said[4000];
static void say(const char *tag, const char *f, ...) __attribute__((format(printf, 2, 3)));
static void say(const char *tag, const char *f, ...)
{
    (void)tag;
    assert(!critical);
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
    bool run_en_low, comparators, rtd, fan, cooling, blower;    /* must hold */
    bool killed, safe_mode, rtd_busy, interlock;                /* must not */
    const char *why_not_armed;
    n21_binding_t b;
    bool qualify_fails, typed_during;
    unsigned shots, qualified, starts, resets, stops;
    edge_order_t order;
    edge_result_t result;
    char panel[64];
} S;
static struct { bool active; } s_blower, s_fan, s_scan, s_screen;
static uint32_t now_ms(void) { return S.ms; }
bool ctrl_board_run_en_low(void) { return S.run_en_low; }
bool ctrl_board_run_en_killed(void) { return S.killed; }
bool is_safe_mode_active(void) { return S.safe_mode; }
bool rtd_service_cal_busy(void) { return S.rtd_busy; }
system_state_t state_machine_get_state(void) { return S.state; }
fault_code_t state_machine_get_fault(void) { return S.fault; }
bool thermal_bench_cooling_proven(void) { return S.cooling; }
bool test_hardware_comparators(void) { return S.comparators; }
bool test_rtd_sensor(void) { return S.rtd; }
bool test_fan_operation(void) { return S.fan; }
bool thermal_blower_start_permitted(void) { return S.blower; }
bool check_safety_interlocks(void) { return S.interlock; }
const char *power_arm_reason(void) { return S.why_not_armed; }
void display_show_message(const char *m) { snprintf(S.panel, sizeof S.panel, "%s", m); }
static n21_binding_t *n21_hw_binding(void) { return &S.b; }
const char *n21_fault_name(n21_fault_t f) { (void)f; return "fault"; }
bool n21_request_interlock_reset(n21_binding_t *b, bool confirmed) { (void)b; assert(confirmed); S.resets++; return true; }
bool n21_bench_start(n21_binding_t *b, uint32_t ms, bool confirmed) { (void)b; (void)ms; (void)confirmed; S.starts++; return true; }
bool n21_bench_poll(n21_binding_t *b) { (void)b; return false; }
void n21_bench_stop(n21_binding_t *b) { b->bench_active = false; S.stops++; }
bool n21_edge_qualify(n21_binding_t *b, bool confirmed, edge_result_t *why)
{
    (void)b;
    assert(confirmed);
    S.qualified++;
    *why = EDGE_NO_DEAD_BUS;
    return !S.qualify_fails;
}
bool bench_pwm_qualified(void);
bool bench_application_permit(void);
void bench_control_tick(void);
bool diag_console_line(const char *line, bool overflow);
edge_result_t n21_edge_fire(n21_binding_t *b, const edge_order_t *o, bool confirmed, uint32_t *cut_ns)
{
    assert(confirmed && !critical);
    *cut_ns = 0;
    S.shots++;
    if (S.typed_during) { /* the console's task runs on beside the shot */
        diag_console_line("edge q6 50 20 CONFIRM", false);
        diag_console_line("edge q5 100 0 CONFIRM", false);
        diag_console_line("bench qualify CONFIRM", false);
    }
    S.order = *o; /* only now: it must still be the first line's */
    if (S.result >= EDGE_FIRED_CUT) b->fault = N21_FAULT_HW;
    return S.result;
}

#include "bench_part.inc"
bool diag_console_line(const char *line, bool overflow)
{
#include "line_part.inc"
    return false;
}

#define SHOT "edge q2 50 0 CONFIRM"
static void fresh(void)
{
    memset(&S, 0, sizeof S);
    S.ms = 100000;
    S.state = STATE_IDLE;
    S.run_en_low = S.comparators = S.rtd = S.fan = S.cooling = S.blower = true;
    S.b.mode = N21_MODE_BENCH;
    s_qualified = s_inflight = false;
    s_cmd = BENCH_NONE;
    said[0] = 0;
}
static void type(const char *line) { assert(diag_console_line(line, false)); }
static void tick(void) { bench_control_tick(); S.ms += 10; }
static void ready(void)
{
    fresh();
    type("bench qualify CONFIRM");
    tick();
    assert(bench_pwm_qualified() && S.qualified == 1 && !S.shots);
    said[0] = 0;
}

int main(void)
{
    /* one line, one shot */
    ready();
    type("edge q5 50 20 CONFIRM");
    tick();
    assert(S.shots == 1 && S.order.pad == EDGE_HB && S.order.volt == 0 && S.order.amp == 2 && strstr(said, "Q5, 50 V, 20 A: FIRED as ordered"));
    for (int k = 0; k < 500; k++) tick();
    assert(S.shots == 1 && !S.starts);
    ready(); type("edge q3 100 0 CONFIRM"); tick(); assert(S.shots == 1 && S.order.pad == EDGE_LA && S.order.volt == 1 && !S.order.amp);
    /* not before the trial, nor after one that failed, and it says why */
    fresh(); type(SHOT); tick(); assert(!S.shots && strstr(said, "refused: not ready"));
    fresh(); S.qualify_fails = true; type("bench qualify CONFIRM"); tick(); assert(!bench_pwm_qualified() && strstr(said, "under 25 V")); type(SHOT); tick(); assert(!S.shots);
    /* two lines at once: the first alone, not a mixture; typed while a shot runs: dropped, also afterwards */
    ready(); type(SHOT); type("edge q6 50 20 CONFIRM"); tick(); assert(S.shots == 1 && !S.order.pad && !S.order.volt && !S.order.amp && strstr(said, "busy")); tick(); assert(S.shots == 1);
    ready(); S.typed_during = true; type(SHOT); tick(); assert(!S.order.pad && !S.order.volt && !S.order.amp);
    S.typed_during = false; for (int k = 0; k < 9; k++) tick();
    assert(S.shots == 1 && S.qualified == 1);
    /* an old line */
    ready(); type(SHOT); S.ms += 100; tick(); assert(S.shots == 1);
    ready(); type(SHOT); S.ms += 101; tick(); assert(!S.shots);
    /* bench stop takes a waiting shot away, and the readiness */
    ready(); type(SHOT); type("bench stop"); tick(); assert(!S.shots && S.stops == 1 && !bench_pwm_qualified()); type(SHOT); tick(); assert(!S.shots);
    /* a line too long for the reader, or not one of the 16 */
    ready(); assert(diag_console_line(SHOT, true)); tick(); assert(!S.shots && strstr(said, "with the bus dead"));
    static const char *const NO[] = {"edge", "edge q2 50 0", "edge q2 50 0 confirm", "edge q1 50 0 CONFIRM", "edgeq2 50 0 CONFIRM",
        "edge q2 100 10 CONFIRM", "edge q5 100 20 CONFIRM", "edge q2 170 0 CONFIRM", "edge q3 170 10 CONFIRM", "edge q6 170 20 CONFIRM"};
    for (unsigned k = 0; k < sizeof NO / sizeof NO[0]; k++) { ready(); type(NO[k]); tick(); assert(!S.shots && bench_pwm_qualified() && strstr(said, "No other volts or amps")); }
    assert(!diag_console_line("diag power", false) && !diag_console_line(" " SHOT, false)); /* not ours */
    /* whatever of the cooker is not as it must be, before the line or between the line and the shot */
    bool *const bad[] = {&S.killed, &S.safe_mode, &S.rtd_busy, &S.interlock}, *const good[] = {&S.run_en_low, &S.comparators, &S.rtd, &S.fan, &S.cooling, &S.blower};
    for (int k = 0; k < 10; k++) for (int late = 0; late < 2; late++) {
        ready();
        if (late) type(SHOT);
        if (k < 4) *bad[k] = true; else *good[k - 4] = false;
        if (!late) type(SHOT);
        tick();
        assert(!S.shots);
        if (late) assert(!bench_pwm_qualified());
    }
    ready(); S.fault = (fault_code_t)(FAULT_NONE + 1); type(SHOT); tick(); assert(!S.shots && !bench_pwm_qualified());
    for (int st = 0; st < STATE_COUNT; st++) { ready(); S.state = (system_state_t)st; type(SHOT); tick(); assert(S.shots == (st == STATE_IDLE)); }
    static const n21_mode_t OTHER[] = {N21_MODE_INHIBITED, N21_MODE_COMMISSIONED};
    for (int k = 0; k < 2; k++) { ready(); S.b.mode = OTHER[k]; type(SHOT); tick(); assert(!S.shots && !bench_pwm_qualified()); }
    bool *const busy[] = {&s_blower.active, &s_fan.active, &s_scan.active, &s_screen.active};
    for (int k = 0; k < 4; k++) { ready(); *busy[k] = true; type(SHOT); tick(); *busy[k] = false; tick(); assert(!S.shots); }
    /* a shot that was cut or went wrong ends the readiness, and nothing brings it back but a restart */
    for (edge_result_t r = EDGE_FIRED_CUT; r <= EDGE_FIRED_WRONG; r++) {
        ready(); S.result = r; type(SHOT); tick(); assert(S.shots == 1 && !bench_pwm_qualified() && strstr(said, "EDGE fault"));
        type("bench qualify CONFIRM"); tick(); type(SHOT); tick(); assert(S.shots == 1 && !bench_pwm_qualified());
    }
    ready(); S.result = EDGE_NO_BUS; type(SHOT); tick(); assert(bench_pwm_qualified()); /* a refusal does not */
    /* there is no bridge to start */
    ready(); type("bench start 200 CONFIRM"); type("bench start 2000 CONFIRM"); tick(); assert(!S.starts && strstr(said, "no running bridge"));
    ready(); type("bench reset CONFIRM"); tick(); assert(S.resets == 1 && !S.shots);
    /* the words on the panel and the console */
    ready(); S.ms += 600; tick(); assert(!strcmp(S.panel, "EDGE TEST: NO COOKING") && strlen(S.panel) == 21);
    S.ms += 30000; tick(); assert(strstr(said, "NOT the cooker's program"));
    ready(); S.state = STATE_FAULT; S.panel[0] = 0; S.ms += 600; tick(); assert(!S.panel[0]); /* a fault's own words stay */
    fresh(); S.state = STATE_INIT; S.why_not_armed = "STAGE NOT RELEASED";
    bool ours = false, theirs = false;
    for (int k = 0; k < 500; k++) { tick(); ours |= !strcmp(S.panel, "EDGE TEST: NO COOKING"); theirs |= !strcmp(S.panel, S.why_not_armed); }
    assert(ours && theirs);
    puts("edge console: all passed");
    return 0;
}
