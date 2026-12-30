/* Bench bring-up console, pure part (components/platform/diag_cmd.c): the "diag ..." parser, its
 * non-interference with the CR-2 "rtdcal ..." parser on the shared line reader, the bench gate (RUN_EN low
 * AND IDLE / FAULT / RUNAWAY_FAULT) and the self-expiring overrides, and the actuator mapping through the
 * blower duty law (thermal_mgmt.c). Assertions are the oracle (built with -UNDEBUG). Fault injection:
 * mutants_diag_cmd.py. */
#include "diag_cmd.h"

#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "rtd_cal.h"
#include "thermal_mgmt.h"

static unsigned tests;
#define TEST(fn) do { fn(); tests++; printf("PASS %s\n", #fn); } while (0)

static diag_cmd_t P(const char *line)
{
    diag_cmd_t c;
    memset(&c, 0xA5, sizeof c); /* the parser must fill every field */
    diag_cmd_kind_t k = diag_cmd_parse(line, &c);
    assert(k == c.kind);
    return c;
}

static void expect(const char *line, diag_cmd_kind_t kind)
{
    diag_cmd_t c = P(line);
    if (c.kind != kind) {
        fprintf(stderr, "line \"%s\": kind %d, expected %d\n", line ? line : "(null)", (int)c.kind, (int)kind);
        assert(0);
    }
    if (kind != DIAG_CMD_BLOWER && kind != DIAG_CMD_FACEFAN) assert(!c.release && c.pct == 0);
}

static void expect_pct(const char *line, diag_cmd_kind_t kind, bool release, unsigned pct)
{
    diag_cmd_t c = P(line);
    if (c.kind != kind || c.release != release || c.pct != pct) {
        fprintf(stderr, "line \"%s\": kind %d release %d pct %u\n", line, (int)c.kind, (int)c.release,
                (unsigned)c.pct);
        assert(0);
    }
}

/* ------------------------------------------------------------------ parser */
static void test_parse_valid(void)
{
    expect("diag", DIAG_CMD_HELP);
    expect("diag help", DIAG_CMD_HELP);
    expect("diag status", DIAG_CMD_STATUS);
    expect("diag power", DIAG_CMD_POWER);
    expect("diag power on", DIAG_CMD_INVALID);
    expect("diag power 1", DIAG_CMD_INVALID);
    expect("diag i2c", DIAG_CMD_I2C);
    expect("diag i2c scan", DIAG_CMD_I2C_SCAN);
    expect("diag ui", DIAG_CMD_UI);
    expect("diag ui test", DIAG_CMD_UI_TEST);
    expect("diag food ice", DIAG_CMD_FOOD_ICE);
    expect("diag food clear", DIAG_CMD_FOOD_CLEAR);
    expect_pct("diag blower 0", DIAG_CMD_BLOWER, false, 0);
    expect_pct("diag blower 1", DIAG_CMD_BLOWER, false, 1);
    expect_pct("diag blower 55", DIAG_CMD_BLOWER, false, 55);
    expect_pct("diag blower 100", DIAG_CMD_BLOWER, false, 100);
    expect_pct("diag blower auto", DIAG_CMD_BLOWER, true, 0);
    expect_pct("diag facefan 0", DIAG_CMD_FACEFAN, false, 0);
    expect_pct("diag facefan 99", DIAG_CMD_FACEFAN, false, 99);
    expect_pct("diag facefan 100", DIAG_CMD_FACEFAN, false, 100);
    expect_pct("diag facefan auto", DIAG_CMD_FACEFAN, true, 0);
    expect_pct("diag blower 007", DIAG_CMD_BLOWER, false, 7);    /* leading zeros are a number */
    expect_pct("diag blower 0100", DIAG_CMD_BLOWER, false, 100);
}

static void test_parse_whitespace(void)
{
    expect("  diag status", DIAG_CMD_STATUS);
    expect("diag status   ", DIAG_CMD_STATUS);
    expect("\tdiag\tstatus\t", DIAG_CMD_STATUS);
    expect("diag    i2c     scan", DIAG_CMD_I2C_SCAN);
    expect_pct(" diag  blower \t 42 ", DIAG_CMD_BLOWER, false, 42);
    expect("   ", DIAG_CMD_NONE);
    expect("", DIAG_CMD_NONE);
    expect(NULL, DIAG_CMD_NONE);
    assert(diag_cmd_parse(NULL, NULL) == DIAG_CMD_NONE);
    assert(diag_cmd_parse("diag ui test", NULL) == DIAG_CMD_UI_TEST);
}

static void test_parse_bounds(void)
{
    expect("diag blower 101", DIAG_CMD_INVALID);
    expect("diag blower -1", DIAG_CMD_INVALID);
    expect("diag blower +1", DIAG_CMD_INVALID);
    expect("diag blower 1000", DIAG_CMD_INVALID);
    expect("diag blower 4294967296", DIAG_CMD_INVALID);  /* overflow of a 32-bit parse */
    expect("diag blower 4294967346", DIAG_CMD_INVALID);  /* wraps to 50 in 32 bits */
    expect("diag blower 256", DIAG_CMD_INVALID);         /* wraps to 0 in 8 bits */
    expect("diag blower 99999999999", DIAG_CMD_INVALID); /* also a too-long token */
    expect("diag blower 000000000050", DIAG_CMD_INVALID); /* too long: never truncated to "00000000005" */
    expect("diag facefan 101", DIAG_CMD_INVALID);
    expect("diag facefan -1", DIAG_CMD_INVALID);
    expect("diag facefan 300", DIAG_CMD_INVALID);
}

static void test_parse_junk(void)
{
    expect("diag blower", DIAG_CMD_INVALID);
    expect("diag food", DIAG_CMD_INVALID);
    expect("diag food 5", DIAG_CMD_INVALID);
    expect("diag facefan", DIAG_CMD_INVALID);
    expect("diag blower 50 60", DIAG_CMD_INVALID);
    expect("diag blower 50%", DIAG_CMD_INVALID);
    expect("diag blower 5x", DIAG_CMD_INVALID);
    expect("diag blower 5.0", DIAG_CMD_INVALID);
    expect("diag blower 0x10", DIAG_CMD_INVALID);
    expect("diag blower auto now", DIAG_CMD_INVALID);
    expect("diag blower AUTO", DIAG_CMD_INVALID);
    expect("diag blower autox", DIAG_CMD_INVALID);
    expect("diag blower x", DIAG_CMD_INVALID);
    expect("diag status now", DIAG_CMD_INVALID);
    expect("diag help me", DIAG_CMD_INVALID);
    expect("diag i2c scan all", DIAG_CMD_INVALID);
    expect("diag i2c scanx", DIAG_CMD_INVALID);
    expect("diag i2c probe", DIAG_CMD_INVALID);
    expect("diag ui test now", DIAG_CMD_INVALID);
    expect("diag ui tests", DIAG_CMD_INVALID);
    expect("diag STATUS", DIAG_CMD_INVALID);
    expect("diag statusstatusstatus", DIAG_CMD_INVALID); /* too long: never truncated to "status" */
    expect("diag fan 50", DIAG_CMD_INVALID);
    expect("diag blowerr 50", DIAG_CMD_INVALID);
    expect("diag a b c d e f g", DIAG_CMD_INVALID);
    expect("diag 50", DIAG_CMD_INVALID);
    /* not a diag line at all */
    expect("DIAG status", DIAG_CMD_NONE);
    expect("diagstatus", DIAG_CMD_NONE);
    expect("diagnostics", DIAG_CMD_NONE);
    expect("xdiag status", DIAG_CMD_NONE);
    expect("status", DIAG_CMD_NONE);
    expect("blower 50", DIAG_CMD_NONE);
}

/* The shared line reader (rtd_cal_console.c) offers each line to diag_cmd_parse() first and to
 * rtd_cal_parse() only on DIAG_CMD_NONE: every rtdcal line must pass through untouched, and no diag line
 * may reach the calibration. */
static void test_no_interference_with_rtdcal(void)
{
    static const char *const rtdcal_lines[] = {
        "rtdcal pan 175.856", "rtdcal pan 175.856 400", "rtdcal pan clear", "rtdcal pan show",
        "  rtdcal pan show", "rtdcal", "rtdcal bogus", "rtdcal pan -1",
    };
    for (size_t i = 0; i < sizeof rtdcal_lines / sizeof rtdcal_lines[0]; i++) {
        rtd_cal_cmd_t a;
        rtd_cal_cmd_kind_t want = rtd_cal_parse(rtdcal_lines[i], &a);
        assert(diag_cmd_parse(rtdcal_lines[i], NULL) == DIAG_CMD_NONE);
        rtd_cal_cmd_t b;
        assert(rtd_cal_parse(rtdcal_lines[i], &b) == want); /* parsing diag first changed nothing */
        assert(a.kind == b.kind && a.channel == b.channel && a.n == b.n);
        assert(a.r_cal_ohm == b.r_cal_ohm || (isnan(a.r_cal_ohm) && isnan(b.r_cal_ohm)));
    }
    assert(rtd_cal_parse("rtdcal pan 175.856", NULL) == RTD_CAL_CMD_START);
    assert(rtd_cal_parse("rtdcal pan clear", NULL) == RTD_CAL_CMD_CLEAR);
    assert(rtd_cal_parse("rtdcal pan show", NULL) == RTD_CAL_CMD_SHOW);
    static const char *const diag_lines[] = {
        "diag", "diag status", "diag i2c scan", "diag ui test", "diag blower 50", "diag facefan auto",
        "diag rtdcal pan clear", "diag blower 101",
    };
    for (size_t i = 0; i < sizeof diag_lines / sizeof diag_lines[0]; i++) {
        assert(diag_cmd_parse(diag_lines[i], NULL) != DIAG_CMD_NONE);
        assert(rtd_cal_parse(diag_lines[i], NULL) == RTD_CAL_CMD_NONE);
    }
}

static void test_gated_set(void)
{
    diag_cmd_t c;
    (void)diag_cmd_parse("diag help", &c);      assert(!diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag status", &c);    assert(!diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag power", &c);     assert(c.kind == DIAG_CMD_POWER && !diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag ui", &c);        assert(!diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag i2c", &c);       assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag i2c scan", &c);  assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag ui test", &c);   assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag blower 0", &c);  assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag food ice", &c);  assert(diag_cmd_gated(&c)); /* it writes the flash */
    (void)diag_cmd_parse("diag food clear", &c); assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag blower 100", &c); assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag facefan 0", &c); assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag facefan 37", &c); assert(diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag blower auto", &c); assert(!diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag facefan auto", &c); assert(!diag_cmd_gated(&c));
    (void)diag_cmd_parse("diag blower 101", &c); assert(diag_cmd_gated(&c));
    assert(diag_cmd_gated(NULL));
    assert(strlen(diag_cmd_usage()) > 0);
}

/* ------------------------------------------------------------------ bench gate */
static void test_gate_states(void)
{
    for (int s = 0; s < (int)STATE_COUNT + 3; s++) {
        system_state_t st = (system_state_t)s;
        bool allowed = st == STATE_IDLE || st == STATE_FAULT || st == STATE_RUNAWAY_FAULT;
        assert(diag_state_non_heating(st) == allowed);
        assert(diag_gate(true, st) == (allowed ? DIAG_GATE_OK : DIAG_GATE_STATE));
        assert(diag_gate(false, st) == DIAG_GATE_RUN_EN); /* RUN_EN first, in every state */
    }
    assert(!diag_state_non_heating(STATE_PREHEAT));
    assert(!diag_state_non_heating(STATE_HEATING));
    assert(!diag_state_non_heating(STATE_PAN_DET));
    assert(!diag_state_non_heating(STATE_COOLDOWN));
    assert(!diag_state_non_heating(STATE_INIT));
    assert(!diag_state_non_heating(STATE_NO_PAN));
    assert(strcmp(diag_gate_name(DIAG_GATE_OK), "ok") == 0);
    assert(strcmp(diag_gate_name(DIAG_GATE_RUN_EN), "ok") != 0);
    assert(strcmp(diag_gate_name(DIAG_GATE_STATE), "ok") != 0);
}

static void test_start_refused(void)
{
    static const system_state_t heating[] = {STATE_PREHEAT, STATE_HEATING, STATE_PAN_DET, STATE_COOLDOWN,
                                             STATE_INIT, STATE_NO_PAN};
    diag_ovr_t o;
    diag_ovr_init(&o);
    assert(diag_ovr_start(&o, 50, DIAG_OVR_TIMEOUT_MS, 1000, false, STATE_IDLE) == DIAG_GATE_RUN_EN);
    assert(!o.active && diag_ovr_check(&o, 1000, true, STATE_IDLE) == DIAG_OVR_IDLE);
    for (size_t i = 0; i < sizeof heating / sizeof heating[0]; i++) {
        assert(diag_ovr_start(&o, 50, DIAG_OVR_TIMEOUT_MS, 1000, true, heating[i]) == DIAG_GATE_STATE);
        assert(!o.active);
        assert(diag_ovr_start(&o, 50, DIAG_OVR_TIMEOUT_MS, 1000, false, heating[i]) == DIAG_GATE_RUN_EN);
        assert(!o.active);
    }
    /* A refused start leaves a running override alone (it is not extended, not changed). */
    assert(diag_ovr_start(&o, 30, DIAG_OVR_TIMEOUT_MS, 1000, true, STATE_FAULT) == DIAG_GATE_OK);
    assert(diag_ovr_start(&o, 80, DIAG_OVR_TIMEOUT_MS, 5000, true, STATE_HEATING) == DIAG_GATE_STATE);
    assert(o.active && o.pct == 30 && o.since_ms == 1000);
}

static void test_start_allowed(void)
{
    static const system_state_t ok[] = {STATE_IDLE, STATE_FAULT, STATE_RUNAWAY_FAULT};
    for (size_t i = 0; i < 3; i++) {
        diag_ovr_t o;
        diag_ovr_init(&o);
        assert(diag_ovr_start(&o, 0, DIAG_OVR_TIMEOUT_MS, 7, true, ok[i]) == DIAG_GATE_OK);
        assert(o.active && o.pct == 0 && o.since_ms == 7 && o.limit_ms == DIAG_OVR_TIMEOUT_MS);
        assert(diag_ovr_check(&o, 8, true, ok[i]) == DIAG_OVR_HELD);
        assert(diag_ovr_start(&o, 200, DIAG_OVR_TIMEOUT_MS, 9, true, ok[i]) == DIAG_GATE_OK);
        assert(o.pct == DIAG_PCT_MAX); /* clamped */
    }
}

static void test_cancel_on_run_en(void)
{
    diag_ovr_t o;
    diag_ovr_init(&o);
    assert(diag_ovr_start(&o, 40, DIAG_OVR_TIMEOUT_MS, 100, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_check(&o, 200, true, STATE_IDLE) == DIAG_OVR_HELD);
    assert(diag_ovr_check(&o, 300, false, STATE_IDLE) == DIAG_OVR_END_RUN_EN); /* the very next tick */
    assert(!o.active);
    assert(diag_ovr_check(&o, 400, true, STATE_IDLE) == DIAG_OVR_IDLE); /* reported once, not resumed */
    assert(diag_ovr_remaining_ms(&o, 400) == 0);
}

static void test_cancel_on_state(void)
{
    static const system_state_t heating[] = {STATE_PREHEAT, STATE_HEATING, STATE_PAN_DET, STATE_COOLDOWN,
                                             STATE_INIT, STATE_NO_PAN};
    for (size_t i = 0; i < sizeof heating / sizeof heating[0]; i++) {
        diag_ovr_t o;
        diag_ovr_init(&o);
        assert(diag_ovr_start(&o, 75, DIAG_OVR_TIMEOUT_MS, 0, true, STATE_FAULT) == DIAG_GATE_OK);
        assert(diag_ovr_check(&o, 100, true, heating[i]) == DIAG_OVR_END_STATE);
        assert(!o.active);
        assert(diag_ovr_check(&o, 200, true, STATE_IDLE) == DIAG_OVR_IDLE); /* back in IDLE: no resume */
    }
    /* RUN_EN high and a heating state together: either reason ends it, at once. */
    diag_ovr_t o;
    diag_ovr_init(&o);
    assert(diag_ovr_start(&o, 75, DIAG_OVR_TIMEOUT_MS, 0, true, STATE_IDLE) == DIAG_GATE_OK);
    diag_ovr_status_t st = diag_ovr_check(&o, 1, false, STATE_HEATING);
    assert(st == DIAG_OVR_END_RUN_EN || st == DIAG_OVR_END_STATE);
    assert(!o.active);
}

static void test_timeout(void)
{
    diag_ovr_t o;
    diag_ovr_init(&o);
    assert(diag_ovr_start(&o, 10, DIAG_OVR_TIMEOUT_MS, 5000, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_remaining_ms(&o, 5000) == DIAG_OVR_TIMEOUT_MS);
    assert(diag_ovr_check(&o, 5000 + DIAG_OVR_TIMEOUT_MS - 1, true, STATE_IDLE) == DIAG_OVR_HELD);
    assert(diag_ovr_remaining_ms(&o, 5000 + DIAG_OVR_TIMEOUT_MS - 1) == 1);
    assert(diag_ovr_check(&o, 5000 + DIAG_OVR_TIMEOUT_MS, true, STATE_IDLE) == DIAG_OVR_END_TIMEOUT);
    assert(!o.active);
    /* A long-missed tick still ends it (no "exactly at the limit" only). */
    assert(diag_ovr_start(&o, 10, DIAG_OVR_TIMEOUT_MS, 0, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_check(&o, 10u * DIAG_OVR_TIMEOUT_MS, true, STATE_IDLE) == DIAG_OVR_END_TIMEOUT);
    /* Millisecond clock wrap. */
    assert(diag_ovr_start(&o, 10, DIAG_OVR_TIMEOUT_MS, 0xFFFFFF00u, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_check(&o, 0xFFFFFFF0u, true, STATE_IDLE) == DIAG_OVR_HELD); /* before the wrap */
    assert(diag_ovr_check(&o, 0x00000010u, true, STATE_IDLE) == DIAG_OVR_HELD); /* after it */
    assert(diag_ovr_check(&o, 0xFFFFFF00u + DIAG_OVR_TIMEOUT_MS, true, STATE_IDLE) == DIAG_OVR_END_TIMEOUT);
    /* A restart re-arms the full limit. */
    assert(diag_ovr_start(&o, 10, DIAG_OVR_TIMEOUT_MS, 0, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_start(&o, 20, DIAG_OVR_TIMEOUT_MS, 50000, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_check(&o, 100000, true, STATE_IDLE) == DIAG_OVR_HELD && o.pct == 20);
    assert(diag_ovr_check(&o, 110000, true, STATE_IDLE) == DIAG_OVR_END_TIMEOUT);
    /* The UI test screen's short limit. */
    assert(diag_ovr_start(&o, 0, DIAG_UI_TEST_MS, 0, true, STATE_IDLE) == DIAG_GATE_OK);
    assert(diag_ovr_check(&o, DIAG_UI_TEST_MS - 1, true, STATE_IDLE) == DIAG_OVR_HELD);
    assert(diag_ovr_check(&o, DIAG_UI_TEST_MS, true, STATE_IDLE) == DIAG_OVR_END_TIMEOUT);
    assert(DIAG_OVR_TIMEOUT_MS == 60000u);
}

static void test_release(void)
{
    diag_ovr_t o;
    diag_ovr_init(&o);
    assert(diag_ovr_start(&o, 10, DIAG_OVR_TIMEOUT_MS, 0, true, STATE_IDLE) == DIAG_GATE_OK);
    diag_ovr_release(&o);
    assert(!o.active && diag_ovr_check(&o, 1, true, STATE_IDLE) == DIAG_OVR_IDLE);
    diag_ovr_release(&o); /* releasing nothing is harmless */
    assert(!o.active);
    for (int st = DIAG_OVR_IDLE; st <= DIAG_OVR_END_TIMEOUT; st++)
        assert(strlen(diag_ovr_status_name((diag_ovr_status_t)st)) > 0);
}

/* ------------------------------------------------------------------ actuator mapping */
static void test_facefan_drive(void)
{
    assert(diag_facefan_drive(0) == 0);
    assert(diag_facefan_drive(1) == 2);
    assert(diag_facefan_drive(50) == 127);
    assert(diag_facefan_drive(100) == 255);
    assert(diag_facefan_drive(101) == 255);
    assert(diag_facefan_drive(255) == 255);
    for (unsigned p = 0; p <= 100; p++) assert(diag_facefan_drive((uint8_t)p) == p * 255u / 100u);
}

static void test_blower_cmd(void)
{
    assert(!diag_blower_on(0)); /* 0 = its supply off, through FAN_OFF */
    for (unsigned p = 1; p <= 255; p++) assert(diag_blower_on((uint8_t)p));
}

static void test_bench_commands(void)
{
    assert(bench_parse("bench reset CONFIRM", false) == BENCH_RESET);
    assert(bench_parse("bench qualify CONFIRM", false) == BENCH_QUALIFY);
    assert(bench_parse("bench count CONFIRM", false) == BENCH_COUNT && bench_parse("bench count", false) == BENCH_NONE);
    assert(bench_parse("bench count night CONFIRM", false) == BENCH_COUNT_NIGHT && bench_parse("bench count night", false) == BENCH_NONE);
    assert(bench_parse("bench start 200 CONFIRM", false) == BENCH_200MS);
    assert(bench_parse("bench start 2000 CONFIRM", false) == BENCH_2S);
    assert(bench_parse("bench stop", false) == BENCH_STOP);
    assert(bench_parse("bench start 2000 CONFIRM", true) == BENCH_NONE);
    assert(bench_parse("bench start 2000", false) == BENCH_NONE);
    assert(bench_parse("bench start 20000 CONFIRM", false) == BENCH_NONE);
    assert(bench_parse("bench start 200 CONFIRM extra", false) == BENCH_NONE);
}

static void test_mandatory_cooling(void)
{
    for (int i = 0; i < 6; i++) {
        diag_ovr_t o = {0};
        assert(diag_ovr_start(&o, 0, 60000, 50, true, STATE_IDLE) == DIAG_GATE_OK);
        assert(diag_cooling_allowed(&o, STATE_IDLE, false, false, 25, 25) && o.active);
        system_state_t state = i == 0 ? STATE_FAULT : i == 1 ? STATE_RUNAWAY_FAULT : STATE_IDLE;
        assert(!diag_cooling_allowed(&o, state, i == 2, i == 3, i == 4 ? NAN : 25, i == 5 ? NAN : 25));
        assert(!o.active && diag_ovr_check(&o, 60, true, STATE_IDLE) == DIAG_OVR_IDLE);
    }
}

static void test_bench_cooling(void)
{
    /* A valid cached RPM, even on the first full-speed command, proves nothing. */
    bench_cooling_t proof = {0};
    assert(!bench_cooling_update(&proof, 100, 0, true, true));
    assert(!bench_cooling_update(&proof, 200, 0, true, true));
    assert(!bench_cooling_update(&proof, 300, 300, true, true)); /* partial */
    assert(!bench_cooling_update(&proof, 400, 300, true, true));
    assert(bench_cooling_update(&proof, 600, 600, true, true)); /* full */
    assert(bench_cooling_update(&proof, 700, 600, true, true));
    assert(!bench_cooling_update(&proof, 800, 600, false, true)); /* fault */
    assert(!bench_cooling_update(&proof, 900, 900, true, true));
    assert(!bench_cooling_update(&proof, 1000, 900, true, true));
    assert(bench_cooling_update(&proof, 1200, 1200, true, true));
    assert(!bench_cooling_update(&proof, 1401, 1200, true, true)); /* missed tick */
    assert(!bench_cooling_update(&proof, 1500, 1500, true, true));
    assert(!bench_cooling_update(&proof, 1600, 1500, true, true));
    assert(!bench_cooling_update(&proof, 1800, 1800, true, false)); /* stalled */
    proof = (bench_cooling_t){0};
    assert(!bench_cooling_update(&proof, UINT32_MAX - 149u, UINT32_MAX - 149u, true, true));
    assert(!bench_cooling_update(&proof, 0, UINT32_MAX - 149u, true, true));
    assert(bench_cooling_update(&proof, 150, 150, true, true));
}

static void test_stage_commands(void)
{
    diag_cmd_t c;
    expect("diag stage", DIAG_CMD_STAGE);
    expect("diag stage repaired", DIAG_CMD_STAGE_REPAIRED);
    assert(diag_cmd_parse("diag stage repaired", &c) == DIAG_CMD_STAGE_REPAIRED && diag_cmd_gated(&c));
    assert(!c.replaced);
    assert(diag_cmd_parse("diag stage repaired REPLACED", &c) == DIAG_CMD_STAGE_REPAIRED && c.replaced && diag_cmd_gated(&c));
    assert(diag_cmd_parse("diag stage", &c) == DIAG_CMD_STAGE && !diag_cmd_gated(&c) && !c.replaced);
    assert(strstr(diag_cmd_usage(), "stage [repaired [REPLACED]]"));
    expect("diag stage repaired replaced", DIAG_CMD_INVALID);
    expect("diag stage repaired REPLACED now", DIAG_CMD_INVALID);
    expect("diag stage REPLACED", DIAG_CMD_INVALID);
    expect("diag i2c scan REPLACED", DIAG_CMD_INVALID);
    expect("diag ui test REPLACED", DIAG_CMD_INVALID);
    expect("diag blower 10 REPLACED", DIAG_CMD_INVALID);
    expect("diag food ice REPLACED", DIAG_CMD_INVALID);
    expect("diag stage repair", DIAG_CMD_INVALID);
    expect("diag stage repaired now", DIAG_CMD_INVALID);
    expect("stage repaired", DIAG_CMD_NONE);
}

int main(void)
{
    TEST(test_bench_cooling);
    TEST(test_mandatory_cooling);
    TEST(test_bench_commands);
    TEST(test_parse_valid);
    TEST(test_parse_whitespace);
    TEST(test_parse_bounds);
    TEST(test_parse_junk);
    TEST(test_no_interference_with_rtdcal);
    TEST(test_gated_set);
    TEST(test_gate_states);
    TEST(test_start_refused);
    TEST(test_start_allowed);
    TEST(test_cancel_on_run_en);
    TEST(test_cancel_on_state);
    TEST(test_timeout);
    TEST(test_release);
    TEST(test_facefan_drive);
    TEST(test_blower_cmd);
    TEST(test_stage_commands);
    printf("%u diag_cmd tests passed\n", tests);
    return 0;
}
