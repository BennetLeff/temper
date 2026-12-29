/* Pure logic of the ESP32 platform layer (components/platform/platform_logic.c): MAX31865 word ->
 * ohm -> PT100 temperature with the fail-safe sentinels the state machine trips on, the blower
 * full-speed floor (never lowers the fan law), the NVS fault-log ring, display text and the
 * UI-board input decoding. Assertions are the oracle (built with -UNDEBUG). */
#include "platform_logic.h"
#include "max31865.h"
#include "rtd_convert.h"
#include "n21_binding.h"
#include "../config.h"
#include "main/platform/ui_board_map.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static unsigned tests;
#define TEST(fn) do { fn(); tests++; printf("PASS %s\n", #fn); } while (0)
#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))

/* word for a resistance, as the MAX31865 would produce it (15-bit code << 1, fault bit clear) */
static uint16_t word_for(float ohm)
{
    return (uint16_t)(((uint16_t)floorf(32768.0f * ohm / MAX31865_RREF_OHM)) << 1);
}

/* ---------------------------------------------------------------- MAX31865 / PT100 */
static void test_word_to_ohm(void)
{
    assert(max31865_rtd_word_to_ohm(0x0000u, MAX31865_RREF_OHM) == 0.0f);
    /* Full scale (code 0x7FFF) is just under RREF. */
    assert(NEAR(max31865_rtd_word_to_ohm(0xFFFEu, MAX31865_RREF_OHM), MAX31865_RREF_OHM * 32767.0f / 32768.0f, 1e-3));
    for (float r = 20.0f; r < 400.0f; r += 7.3f)
        assert(NEAR(max31865_rtd_word_to_ohm(word_for(r), MAX31865_RREF_OHM), r, MAX31865_RREF_OHM / 32768.0f));
}

static void test_fault_bit_and_bad_rref_are_infinite(void)
{
    assert(isinf(max31865_rtd_word_to_ohm(word_for(100.0f) | MAX31865_RTD_WORD_FAULT, MAX31865_RREF_OHM)));
    assert(isinf(max31865_rtd_word_to_ohm(word_for(100.0f), 0.0f)));
    assert(isinf(max31865_rtd_word_to_ohm(word_for(100.0f), NAN)));
    assert(isinf(max31865_rtd_word_to_ohm(word_for(100.0f), -430.0f)));
}

/* The conversion's RREF and the threshold words in config.yaml (derived from the board's r_ref by
 * board_derivations.yaml) must describe the same reference: the words decode to R(-40 C) / R(360 C). */
static void test_rref_matches_threshold_words(void)
{
    float lo = max31865_rtd_word_to_ohm(MAX31865_LOW_THRESHOLD_WORD, MAX31865_RREF_OHM);
    float hi = max31865_rtd_word_to_ohm(MAX31865_HIGH_THRESHOLD_WORD, MAX31865_RREF_OHM);
    float lsb = MAX31865_RREF_OHM / 32768.0f;
    assert(NEAR(lo, RTD_SHORT_FAULT_OHM, lsb));
    assert(NEAR(hi, RTD_OPEN_FAULT_OHM, lsb));
}

/* Sentinel semantics: NaN would slip through the state machine's ordered comparisons, +inf does not.
 * This is why read_rtd_resistance() is +inf without a sample. */
static void test_rtd_sentinel_semantics(void)
{
    float nan = NAN;
    assert(!(nan > RTD_GROSS_OPEN_DIAGNOSTIC_OHM) && !(nan >= RTD_OPEN_FAULT_OHM) && !(nan <= RTD_SHORT_FAULT_OHM));
    assert(INFINITY > RTD_GROSS_OPEN_DIAGNOSTIC_OHM && INFINITY >= RTD_OPEN_FAULT_OHM);
    assert(INFINITY > IGBT_SHORT_CURRENT_THRESHOLD && !isfinite(INFINITY));
}

/* rtd_convert, with the CR-7 terms the service applies. */
static rtd_convert_params_t cr7(void)
{
    rtd_convert_params_t p;
    rtd_convert_default_params(&p);
    p.loading_correction = true;
    return p;
}

static void test_cr7_corrections(void)
{
    const rtd_convert_params_t p = cr7();
    const uint16_t code = (uint16_t)(word_for(138.506f) >> 1);
    /* 138.506 ohm measured is 138.430 ohm true: 99.80 C, less 0.061 K of self-heating. */
    assert(NEAR(rtd_convert_code_to_ohm(&p, code), 138.430, 0.014));
    assert(NEAR(rtd_convert_code_to_c(&p, code), 99.74, 0.05));
    /* The correction never hides the hardware window: at either threshold word the software guard
     * sees a value within 0.16 ohm of the hardware's. */
    assert(NEAR(rtd_convert_code_to_ohm(&p, MAX31865_HIGH_THRESHOLD_WORD >> 1), RTD_OPEN_FAULT_OHM, 0.16));
    assert(NEAR(rtd_convert_code_to_ohm(&p, MAX31865_LOW_THRESHOLD_WORD >> 1), RTD_SHORT_FAULT_OHM, 0.06));
    assert(p.r_ref_ohm == MAX31865_RREF_OHM);
}

/* IEC 60751 table, both branches. */
static void test_iec60751_table(void)
{
    static const struct { float t, r; } pts[] = {{-50, 80.306f}, {-20, 92.160f}, {0, 100.0f}, {100, 138.506f},
                                                 {250, 194.098f}, {300, 212.052f}, {850, 390.481f}};
    for (unsigned k = 0; k < sizeof pts / sizeof pts[0]; k++)
        assert(NEAR(rtd_convert_ohm_to_c(pts[k].r, 100.0f), pts[k].t, 0.02));
    assert(isnan(rtd_convert_ohm_to_c(0.0f, 100.0f)) && isnan(rtd_convert_ohm_to_c(NAN, 100.0f)));
}

/* D-OPEN: what is a sensor failure and what is a hot pan. */
static void test_sensor_failure_classes(void)
{
    assert(rtd_convert_classify_failure(32767u, 0x80u) == RTD_SENSOR_FAIL_OPEN);
    assert(rtd_convert_classify_failure(29757u, 0u) == RTD_SENSOR_FAIL_OPEN);
    assert(rtd_convert_classify_failure(29756u, 0x80u) == RTD_SENSOR_OK); /* R1: just under 850 C */
    assert(rtd_convert_classify_failure(1411u, 0u) == RTD_SENSOR_FAIL_SHORT);
    assert(rtd_convert_classify_failure(1412u, 0x40u) == RTD_SENSOR_OK);
    for (unsigned bit = 2; bit <= 5; bit++)
        assert(rtd_convert_classify_failure(8192u, (uint8_t)(1u << bit)) == RTD_SENSOR_FAIL_OPEN);
}

static void test_stage_power(void)
{
    uint32_t seen = 0;
    float p = -1.0f;
    assert(!platform_stage_power(false, 0u, &seen, 10.0f, 300.0f, &p));  /* no half yet */
    assert(platform_stage_power(true, 12u, &seen, 10.0f, 300.0f, &p) && p == 300.0f && seen == 12u);
    assert(!platform_stage_power(true, 12u, &seen, 10.0f, 300.0f, &p));  /* no new half: stale */
    assert(platform_stage_power(true, 13u, &seen, 10.0f, 310.0f, &p) && p == 310.0f);
    assert(platform_stage_power(true, 2u, &seen, 10.0f, 5.0f, &p));      /* the counter restarted */
    /* Gate off: 0.4 A of RMS offset x 153 V x cos 1 is 61 W of nothing. */
    assert(platform_stage_power(true, 3u, &seen, 0.4f, 61.0f, &p) && p == 0.0f);
    assert(platform_stage_power(true, 4u, &seen, 2.0f, 61.0f, &p) && p == 61.0f);
    /* Not a number is not a reading. */
    assert(!platform_stage_power(true, 5u, &seen, NAN, 61.0f, &p));
    assert(!platform_stage_power(true, 6u, &seen, 10.0f, NAN, &p));
    /* The lowest running stage (73 W into 1.4 ohm) is far above the floor. */
    assert(sqrtf(73.0f / 1.4f) > 3.0f * PLATFORM_STAGE_MIN_TANK_A);
}

/* ---------------------------------------------------------------- native-21 over-current sources */
static void test_power_bus_trip(void)
{
    /* healthy: BUS_FAULT low; PERMIT low before the bridge runs is normal (latched at power-up) */
    assert(!platform_power_bus_trip(true, false, false, false));
    assert(!platform_power_bus_trip(true, false, true, false));
    assert(!platform_power_bus_trip(true, false, true, true));
    /* BUS_FAULT high: always tripped */
    assert(platform_power_bus_trip(true, true, true, true));
    assert(platform_power_bus_trip(true, true, false, false));
    /* PERMIT dropped while running */
    assert(platform_power_bus_trip(true, false, false, true));
    /* read-back unknown (no binding): tripped whatever the levels */
    assert(platform_power_bus_trip(false, false, true, false));
}

static void test_power_tank_trip(void)
{
    assert(!platform_power_tank_trip(true, N21_FAULT_NONE));
    assert(platform_power_tank_trip(true, N21_FAULT_TANK_PEAK));
    assert(platform_power_tank_trip(true, N21_FAULT_TANK_RMS));
    assert(platform_power_tank_trip(true, N21_FAULT_CT_MON));      /* current unknown */
    assert(platform_power_tank_trip(true, N21_FAULT_RMS_CHANNEL)); /* current unknown */
    /* other binding faults are not over-current (the binding inhibits power on its own) */
    assert(!platform_power_tank_trip(true, N21_FAULT_HW));
    assert(!platform_power_tank_trip(true, N21_FAULT_VBUS_OVERRANGE));
    assert(!platform_power_tank_trip(true, N21_FAULT_PHASE));
    assert(!platform_power_tank_trip(true, N21_FAULT_CT_ZC_STALE));
    assert(!platform_power_tank_trip(true, N21_FAULT_PWM));
    assert(platform_power_tank_trip(false, N21_FAULT_NONE)); /* unknown: tripped */
}

/* ---------------------------------------------------------------- BIAS_GOOD read-back (B13 H2) */
/* Option P (power-stage c50-permit-gate): BIAS_GOOD = bias_ok AND PERMIT. The control loop
 * samples PERMIT_RB and J4.1 every 10 ms. */
#define FALL_US (BIAS_GOOD_PERMIT_FALL_MS * 1000u)
#define RISE_US (BIAS_GOOD_PERMIT_RISE_MS * 1000u)
#define TRIP BIAS_GOOD_IDLE_TRIP_SAMPLES
#define WIN BIAS_GOOD_IDLE_WINDOW_SAMPLES

static void test_bias_config_values(void)
{
    /* The basis in config.yaml: 5.6 x the 0.36 ms fall, 3.8 x the 0.53 ms rise, 3 of 8. */
    assert(BIAS_GOOD_PERMIT_FALL_MS == 2u && BIAS_GOOD_PERMIT_RISE_MS == 2u);
    assert(TRIP == 3u && WIN == 8u && BIAS_GOOD_DROP_DEBOUNCE_MS == 20u);
    assert(FALL_US >= 5u * 360u && RISE_US >= 3u * 530u);
}

static void test_permit_level_timing(void)
{
    platform_permit_t p;
    memset(&p, 0, sizeof p);
    /* First sample: nothing known before it. */
    assert(platform_permit_step(&p, false, 1000000, 0) == 0);
    assert(platform_permit_step(&p, false, 1010000, 0) == 10000);
    /* A change with no RUN_EN edge (a latch trip) is dated at the sample that sees it. */
    assert(platform_permit_step(&p, true, 1020000, 0) == 0);
    assert(platform_permit_step(&p, true, 1030000, 0) == 10000);
    /* A change at a RUN_EN edge between the samples is dated at the edge. */
    assert(platform_permit_step(&p, false, 1040000, 1033000) == 7000);
    /* Same level at both samples with an edge between: a pulse, dated at its end. */
    assert(platform_permit_step(&p, false, 1050000, 1048500) == 1500);
    assert(platform_permit_step(&p, false, 1060000, 1048500) == 11500); /* old edge: no effect */
    /* An edge at or before the previous sample, or in the future, does not count. */
    assert(platform_permit_step(&p, false, 1070000, 1060000) == 21500);
    assert(platform_permit_step(&p, false, 1080000, 1090000) == 31500);
    /* Rise at an edge. */
    assert(platform_permit_step(&p, true, 1090000, 1085000) == 5000);
}

/* Drive check 1 over n ticks of 10 ms with PERMIT low throughout (low since t0 - 10 ms). */
static int idle_trip_tick(platform_bias_idle_t *s, platform_permit_t *p, uint64_t t0, int n,
                          platform_bias_level_t (*level)(int k))
{
    for (int k = 0; k < n; k++) {
        uint64_t now = t0 + (uint64_t)k * 10000u;
        uint64_t at = platform_permit_step(p, false, now, 0);
        if (platform_bias_idle_step(s, level(k), false, at, FALL_US, TRIP, WIN)) return k;
    }
    return -1;
}
static platform_bias_level_t lvl_low(int k) { (void)k; return PLATFORM_BIAS_LOW; }
static platform_bias_level_t lvl_high(int k) { (void)k; return PLATFORM_BIAS_HIGH; }
static platform_bias_level_t lvl_unknown(int k) { (void)k; return PLATFORM_BIAS_UNKNOWN; }
static platform_bias_level_t lvl_not_fitted(int k) { (void)k; return PLATFORM_BIAS_NOT_FITTED; }
static platform_bias_level_t lvl_every_4th(int k) { return k % 4 == 1 ? PLATFORM_BIAS_HIGH : PLATFORM_BIAS_LOW; }
static platform_bias_level_t lvl_pair(int k) { return k == 3 || k == 4 ? PLATFORM_BIAS_HIGH : PLATFORM_BIAS_LOW; }

static void test_bias_low_with_permit_low_passes(void)
{
    /* Healthy board: BIAS_GOOD low whenever PERMIT is low. Never trips. */
    platform_bias_idle_t s;
    platform_permit_t p;
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    assert(idle_trip_tick(&s, &p, 1000000, 10000, lvl_low) < 0);
    /* No J4.1 input: nothing judged, nothing claimed. */
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    assert(idle_trip_tick(&s, &p, 1000000, 1000, lvl_not_fitted) < 0);
    /* Not judged within FALL_US of a PERMIT fall: high 1.9 ms after the edge (the J4.1 RC still
     * discharging, <= 0.36 ms on a healthy board) is not a failure. */
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    (void)platform_permit_step(&p, true, 1000000, 0);
    for (int k = 0; k < 10; k++) {
        uint64_t edge = 1000000 + (uint64_t)k * 10000u + 8100u;   /* gate drops 1.9 ms before */
        (void)platform_permit_step(&p, true, edge - 100u, 0);      /* PERMIT high again ... */
        uint64_t at = platform_permit_step(&p, false, edge + 1900u, edge);
        assert(at == 1900u);
        assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, at, FALL_US, TRIP, WIN));
    }
    /* Not judged while PERMIT is high, whatever BIAS_GOOD reads. */
    for (int k = 0; k < 100; k++)
        assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, true, 1000000, FALL_US, TRIP, WIN));
}

static void test_bias_high_with_permit_low_trips(void)
{
    /* Static fault (U40 stuck high, Y-VCC): tick 0 dates the low level (not judged), ticks 1-3
     * are judged, tripped on the third: 20 ms after the first judged sample. */
    platform_bias_idle_t s;
    platform_permit_t p;
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    assert(idle_trip_tick(&s, &p, 1000000, 100, lvl_high) == 3);
    /* Latched: low readings, PERMIT high, anything afterwards keep it tripped. */
    assert(platform_bias_idle_step(&s, PLATFORM_BIAS_LOW, false, 50000, FALL_US, TRIP, WIN));
    assert(platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, true, 50000, FALL_US, TRIP, WIN));
    assert(platform_bias_idle_step(&s, PLATFORM_BIAS_NOT_FITTED, false, 50000, FALL_US, TRIP, WIN));
    /* Unreadable fails the same way (fail closed). */
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    assert(idle_trip_tick(&s, &p, 1000000, 100, lvl_unknown) == 3);
    /* PERMIT low at boot: RUN_EN is low through every reset, so the first samples after power-on
     * are already valid (no boot-sample race, no reset-reason exemption). */
}

static void test_bias_idle_glitch_filter(void)
{
    platform_bias_idle_t s;
    platform_permit_t p;
    /* Two high samples, even back to back, never trip. */
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    assert(idle_trip_tick(&s, &p, 1000000, 1000, lvl_pair) < 0);
    /* Two in every eight (one in four) never trip. */
    platform_bias_idle_reset(&s);
    memset(&p, 0, sizeof p);
    assert(idle_trip_tick(&s, &p, 1000000, 10000, lvl_every_4th) < 0);
    /* A PERMIT-high period clears the window: two fails, a start, two fails: no trip. */
    platform_bias_idle_reset(&s);
    assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, 5000, FALL_US, TRIP, WIN));
    assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, 15000, FALL_US, TRIP, WIN));
    assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, true, 5000, FALL_US, TRIP, WIN));
    assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, 5000, FALL_US, TRIP, WIN));
    assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, 15000, FALL_US, TRIP, WIN));
    assert(platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, 25000, FALL_US, TRIP, WIN));
}

static void test_bias_idle_line_frequency_intermittent(void)
{
    /* hsb_good shorted to the line_zc_raw via (c50 section 3): U46.A toggles at the line frequency
     * while PERMIT is low, so J4.1 reads high for a share of each line period. 100 Hz sampling
     * never shows three consecutive highs of a 60 Hz 50 % wave; three of eight it always finds,
     * within the first eight samples, at every phase, for 59.5-60.5 Hz and duties of 42-60 % (at
     * 50 Hz, which aliases to two sample phases, for a 50 % duty). */
    const double freqs[] = {59.5, 60.0, 60.5, 50.0};
    const double duties[] = {0.42, 0.50, 0.60};
    for (unsigned fi = 0; fi < 4; fi++)
        for (unsigned di = 0; di < 3; di++)
            for (int ph = 0; ph < 200; ph++) {
                if (freqs[fi] == 50.0 && duties[di] != 0.50) continue; /* exact doubles */
                platform_bias_idle_t s;
                platform_bias_idle_reset(&s);
                int tripped_at = -1, run = 0, max_run = 0;
                for (int k = 0; k < 40 && tripped_at < 0; k++) {
                    double cyc = ph / 200.0 + freqs[fi] * 0.010 * k;
                    bool high = cyc - floor(cyc) < duties[di];
                    run = high ? run + 1 : 0;
                    if (run > max_run) max_run = run;
                    if (platform_bias_idle_step(&s, high ? PLATFORM_BIAS_HIGH : PLATFORM_BIAS_LOW,
                                                false, 10000u + 10000u * (unsigned)k, FALL_US, TRIP, WIN))
                        tripped_at = k;
                }
                assert(tripped_at >= 0 && tripped_at < (int)WIN);
                if (fi == 1 && di == 1) assert(max_run < 3); /* consecutive-3 would miss it */
            }
}

static void test_bias_idle_refused_start_pulse(void)
{
    /* A refused start raises RUN_EN for 2 ms inside one control tick. PERMIT_RB reads low at both
     * neighbouring samples; the pulse is dated from the binding's edge, so the next sample is
     * judged only if it lies FALL_US after the pulse ended. */
    platform_permit_t p;
    platform_bias_idle_t s;
    memset(&p, 0, sizeof p);
    platform_bias_idle_reset(&s);
    (void)platform_permit_step(&p, false, 1000000, 0);
    uint64_t at = platform_permit_step(&p, false, 1010000, 0);
    assert(at == 10000);
    /* Pulse 1 002 000..1 004 000 (well before the next sample at 1 020 000): judged. */
    at = platform_permit_step(&p, false, 1020000, 1014000);
    assert(at == 6000 && at >= FALL_US);
    /* A tick that overran: the next sample 0.5 ms after the pulse end is not judged. */
    at = platform_permit_step(&p, false, 1030500, 1030000);
    assert(at == 500 && at < FALL_US);
    assert(!platform_bias_idle_step(&s, PLATFORM_BIAS_HIGH, false, at, FALL_US, TRIP, WIN));
}

static void test_bias_lost_keyed_to_permit(void)
{
    const uint32_t d = BIAS_GOOD_DROP_DEBOUNCE_MS;
    platform_bias_run_t r;
    platform_bias_run_reset(&r);
    /* PERMIT low: BIAS_GOOD is low by construction (option P); never judged. */
    for (uint32_t t = 0; t <= 1000; t += 10)
        assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, false, 1000000, RISE_US, t, d));
    /* PERMIT high but < RISE_US since its rise (J4.1 still charging): not judged, run restarts. */
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 1999, RISE_US, 1010, d));
    /* PERMIT high >= RISE_US: a steady low trips on the third sample, 20 ms after the first. */
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 2000, RISE_US, 1020, d));
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 12000, RISE_US, 1030, d));
    assert(platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 22000, RISE_US, 1040, d));
    /* A PERMIT drop (a stop, or a latch trip) ends the run; a new rise starts a new one. */
    platform_bias_run_reset(&r);
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 5000, RISE_US, 0, d));
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 15000, RISE_US, 10, d));
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, false, 0, RISE_US, 20, d));
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 8000, RISE_US, 30, d));
    assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 18000, RISE_US, 40, d));
    assert(platform_bias_lost_step(&r, PLATFORM_BIAS_LOW, true, 28000, RISE_US, 50, d));
    /* Healthy high and not fitted never trip. */
    platform_bias_run_reset(&r);
    for (uint32_t t = 0; t <= 1000; t += 10) {
        assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_HIGH, true, 100000, RISE_US, t, d));
        assert(!platform_bias_lost_step(&r, PLATFORM_BIAS_NOT_FITTED, true, 100000, RISE_US, t, d));
    }
}

static void test_bias_drop_during_run_trips(void)
{
    /* 10 ms control loop: a steady low trips on the third sample, 20 ms after the first. */
    const uint32_t d = BIAS_GOOD_DROP_DEBOUNCE_MS;
    assert(d == 20u);
    platform_bias_run_t r;
    platform_bias_run_reset(&r);
    for (uint32_t t = 0; t <= 100; t += 10) assert(!platform_bias_run_step(&r, PLATFORM_BIAS_HIGH, t, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 110, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 120, d));
    assert(platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 130, d));
    assert(platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 140, d)); /* stays tripped while low */
    /* Unknown counts as low (fail closed). */
    platform_bias_run_reset(&r);
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_UNKNOWN, 0, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 10, d));
    assert(platform_bias_run_step(&r, PLATFORM_BIAS_UNKNOWN, 20, d));
    /* Not fitted never trips. */
    platform_bias_run_reset(&r);
    for (uint32_t t = 0; t <= 1000; t += 10) assert(!platform_bias_run_step(&r, PLATFORM_BIAS_NOT_FITTED, t, d));
    /* Clock wrap inside a low run. */
    platform_bias_run_reset(&r);
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, UINT32_MAX - 9u, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 0u, d));
    assert(platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 10u, d));
}

static void test_bias_glitch_filter(void)
{
    const uint32_t d = BIAS_GOOD_DROP_DEBOUNCE_MS;
    platform_bias_run_t r;
    platform_bias_run_reset(&r);
    /* One low sample in every other tick (a disturbance caught by every second sample) never
     * trips: each high sample ends the run. */
    for (uint32_t t = 0; t <= 10000; t += 10)
        assert(!platform_bias_run_step(&r, (t / 10u) % 2u ? PLATFORM_BIAS_LOW : PLATFORM_BIAS_HIGH, t, d));
    /* Two consecutive lows 10 ms apart (< 20 ms) then high: no trip. */
    platform_bias_run_reset(&r);
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 0, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 10, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_HIGH, 20, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 30, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 40, d));
    assert(platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 50, d)); /* 30..50: 20 ms continuous */
    /* Samples further apart than the debounce are not continuous: lows at 0 and 25 ms are two
     * separate runs, so one isolated low per 25 ms never trips. */
    platform_bias_run_reset(&r);
    for (uint32_t t = 0; t <= 1000; t += 25) assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, t, d));
    /* reset() forgets a run in progress (a PERMIT rise). */
    platform_bias_run_reset(&r);
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 0, d));
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 10, d));
    platform_bias_run_reset(&r);
    assert(!platform_bias_run_step(&r, PLATFORM_BIAS_LOW, 20, d));
}

/* ---------------------------------------------------------------- blower floor */
static void test_blower_floor_never_switches_off(void)
{
    for (int on = 0; on <= 1; on++) {
        bool o = on;
        platform_blower_apply_floor(false, &o);
        assert(o == (bool)on); /* no floor: the fan law's command unchanged */
        platform_blower_apply_floor(true, &o);
        assert(o);
    }
}

static void test_fan_requests(void)
{
    platform_fan_req_t r = {0};
    platform_fan_request_speed(&r, true);
    assert(r.full_speed_floor);
    platform_fan_request_auto(&r, false); /* leaving auto keeps the last request */
    assert(r.full_speed_floor);
    platform_fan_request_auto(&r, true);
    assert(!r.full_speed_floor);
    platform_fan_request_speed(&r, true);
    platform_fan_request_speed(&r, false); /* MIN / MEDIUM / OFF: the fan law decides */
    assert(!r.full_speed_floor);
}

/* ---------------------------------------------------------------- fault log */
static void test_fault_log_ring(void)
{
    platform_fault_log_t log;
    platform_fault_log_init(&log);
    assert(platform_fault_log_valid(&log));
    assert(platform_fault_log_count(&log) == 0 && platform_fault_log_get(&log, 0) == NULL);
    platform_fault_log_new_boot(&log);
    for (uint16_t i = 1; i <= 40; i++) {
        platform_fault_log_append(&log, i, 1000u * i);
        assert(platform_fault_log_valid(&log));
        const platform_fault_rec_t *r = platform_fault_log_get(&log, 0);
        assert(r && r->code == i && r->t_ms == 1000u * i && r->boot == 1);
    }
    assert(platform_fault_log_count(&log) == PLATFORM_FAULT_LOG_LEN);
    /* oldest kept = 40 - 15 = 25 */
    assert(platform_fault_log_get(&log, PLATFORM_FAULT_LOG_LEN - 1)->code == 25);
    assert(platform_fault_log_get(&log, PLATFORM_FAULT_LOG_LEN) == NULL);
}

static void test_fault_log_rejects_corrupt_blob(void)
{
    platform_fault_log_t log;
    platform_fault_log_init(&log);
    platform_fault_log_append(&log, 7, 1);
    log.magic ^= 1u;
    assert(!platform_fault_log_valid(&log));
    platform_fault_log_init(&log);
    platform_fault_log_append(&log, 7, 1);
    log.rec[1].seq = 99; /* seq beyond next_seq */
    assert(!platform_fault_log_valid(&log));
    platform_fault_log_init(&log);
    log.rec[3].seq = 2; /* wrong slot */
    log.next_seq = 5;
    assert(!platform_fault_log_valid(&log));
}

/* ---------------------------------------------------------------- display */
static void test_display_text(void)
{
    char b[16];
    platform_fmt_temperature(b, sizeof b, 104.6f, false);
    assert(strcmp(b, "105 C") == 0);
    platform_fmt_temperature(b, sizeof b, NAN, false);
    assert(strcmp(b, "--- C") == 0);
    platform_fmt_countdown(b, sizeof b, 125);
    assert(strcmp(b, "2:05") == 0);
    platform_fmt_countdown(b, sizeof b, 0);
    assert(strcmp(b, "0:00") == 0);
}

static void test_oled_framebuffer(void)
{
    static uint8_t fb[PLATFORM_OLED_FB_BYTES];
    platform_oled_clear(fb);
    platform_oled_set_pixel(fb, 0, 0, 0xF);
    platform_oled_set_pixel(fb, 1, 0, 0x3);
    assert(fb[0] == 0xF3);                                   /* left pixel in the high nibble */
    platform_oled_set_pixel(fb, 255, 63, 0xA);
    assert(fb[PLATFORM_OLED_FB_BYTES - 1] == 0x0A);
    platform_oled_set_pixel(fb, 256, 0, 0xF);                /* clipped, no write */
    platform_oled_set_pixel(fb, 0, 64, 0xF);
    assert(fb[1] == 0x00);
    /* '!' = column 2 rows 0..4 and 6 */
    platform_oled_clear(fb);
    unsigned x = platform_oled_text(fb, 0, 0, 1, "!", 0xF);
    assert(x == 6);
    for (unsigned row = 0; row < 7; row++) assert(platform_oled_get_pixel(fb, 2, row) == (row == 5 ? 0 : 0xF));
    assert(platform_oled_get_pixel(fb, 1, 0) == 0 && platform_oled_get_pixel(fb, 3, 0) == 0);
    /* lower case draws as upper case */
    static uint8_t fb2[PLATFORM_OLED_FB_BYTES];
    platform_oled_clear(fb);
    platform_oled_clear(fb2);
    platform_oled_text(fb, 0, 0, 2, "heating", 0xF);
    platform_oled_text(fb2, 0, 0, 2, "HEATING", 0xF);
    assert(memcmp(fb, fb2, sizeof fb) == 0);
    /* render does not write outside the buffer even for an over-long line */
    platform_oled_render(fb, "A VERY LONG MESSAGE THAT DOES NOT FIT", "123 C");
}

/* ---------------------------------------------------------------- UI inputs */
static void test_debounce(void)
{
    platform_debounce_t d;
    platform_debounce_init(&d);
    assert(platform_debounce_step(&d, 0xFE, 5) == 0xFF); /* first read: nothing pressed yet */
    for (int i = 0; i < 3; i++) assert(platform_debounce_step(&d, 0xFE, 5) == 0xFF);
    assert(platform_debounce_step(&d, 0xFE, 5) == 0xFE); /* 5th identical read */
    /* a 1-poll glitch does not change the stable state */
    assert(platform_debounce_step(&d, 0xFF, 5) == 0xFE);
    assert(platform_debounce_step(&d, 0xFE, 5) == 0xFE);
}

static void test_quadrature(void)
{
    platform_quad_t q;
    platform_quad_init(&q);
    static const bool seq[4][2] = {{0, 0}, {0, 1}, {1, 1}, {1, 0}};
    int sum = 0;
    assert(platform_quad_step(&q, 0, 0) == 0);
    for (int k = 1; k <= 8; k++) sum += platform_quad_step(&q, seq[k % 4][0], seq[k % 4][1]);
    assert(sum == 2);
    sum = 0;
    for (int k = 7; k >= 0; k--) sum += platform_quad_step(&q, seq[k % 4][0], seq[k % 4][1]);
    assert(sum == -2);
    /* invalid jump resets the partial count */
    platform_quad_init(&q);
    platform_quad_step(&q, 0, 0);
    platform_quad_step(&q, 0, 1);
    platform_quad_step(&q, 1, 1);
    assert(platform_quad_step(&q, 0, 0) == 0 && q.acc == 0);
}

static void test_buzzer(void)
{
    platform_buzzer_t b = {0};
    assert(!platform_buzzer_output(&b, 0));
    platform_buzzer_beep(&b, 1000, 200);
    assert(platform_buzzer_output(&b, 1199));
    assert(!platform_buzzer_output(&b, 1200));
    platform_buzzer_beep(&b, 0xFFFFFF00u, 0x200); /* wraps */
    assert(platform_buzzer_output(&b, 0xFFFFFFF0u) && platform_buzzer_output(&b, 0x50));
    assert(!platform_buzzer_output(&b, 0x100));
    platform_buzzer_continuous(&b);
    platform_buzzer_beep(&b, 0, 10); /* does not shorten the alarm */
    assert(platform_buzzer_output(&b, 100000));
    platform_buzzer_stop(&b);
    assert(!platform_buzzer_output(&b, 100001));
}

/* ---------------------------------------------------------------- UI board (zapote/ui-board) */
/* U13 / item 1: expander + TMP122 <= 5 MHz, OLED 8 MHz, separate constants. */
static void test_ui_spi_clocks(void)
{
    assert(UI_EXP_SPI_CLOCK_HZ <= 5000000);
    assert(UI_OLED_SPI_CLOCK_HZ == 8000000);
    assert(UI_EXP_SPI_CLOCK_HZ < UI_OLED_SPI_CLOCK_HZ);
}

/* U8 / U14.1 / item 2: APEM bounce is 10 ms at a 1 ms poll -> at least 15 identical polls. */
static void test_ui_debounce_covers_contact_bounce(void)
{
    assert(UI_POLL_PERIOD_MS == 1u && UI_DEBOUNCE_POLLS >= 15u);
    platform_debounce_t d;
    platform_debounce_init(&d);
    assert(platform_debounce_step(&d, 0xFF, UI_DEBOUNCE_POLLS) == 0xFF);
    /* 10 ms of bounce (alternating) then a held press: not reported before 15 identical reads. */
    for (int i = 0; i < 10; i++) assert(platform_debounce_step(&d, (i & 1) ? 0xFF : 0xFE, UI_DEBOUNCE_POLLS) == 0xFF);
    for (unsigned i = 0; i < UI_DEBOUNCE_POLLS - 1u; i++) assert(platform_debounce_step(&d, 0xFE, UI_DEBOUNCE_POLLS) == 0xFF);
    assert(platform_debounce_step(&d, 0xFE, UI_DEBOUNCE_POLLS) == 0xFE);
}

/* U12 / U14.3 / item 3: no OLED write within 30 ms of UI power-up. */
static void test_ui_oled_powerup_wait(void)
{
    assert(UI_OLED_POWERUP_WAIT_MS >= 30u);
    assert(platform_ui_powerup_wait_remaining_ms(0u, 0u, UI_OLED_POWERUP_WAIT_MS) == 30u);
    assert(platform_ui_powerup_wait_remaining_ms(10u, 0u, UI_OLED_POWERUP_WAIT_MS) == 20u);
    assert(platform_ui_powerup_wait_remaining_ms(29u, 0u, UI_OLED_POWERUP_WAIT_MS) == 1u);
    assert(platform_ui_powerup_wait_remaining_ms(30u, 0u, UI_OLED_POWERUP_WAIT_MS) == 0u);
    assert(platform_ui_powerup_wait_remaining_ms(5u, 0xFFFFFFFBu, UI_OLED_POWERUP_WAIT_MS) == 20u); /* wrap */
}

/* U6 / U10 / item 4: GP7 = TMP122 CS#, an output idling high (deselected); buzzer output idles low;
 * the idle OLAT is written before IODIR, so GP7 is never driven low. */
static void test_ui_gp7_deselected_output(void)
{
    assert(UI_BIT_TMP_CS == 0x80u);
    assert((UI_EXP_IODIR & UI_BIT_TMP_CS) == 0u);   /* output */
    assert((UI_EXP_IODIR & UI_BIT_BUZZER) == 0u);
    assert(UI_EXP_IODIR == 0x17u);                    /* panel R2: GP3, GP5, GP6, GP7 outputs */
    assert((UI_EXP_OLAT_IDLE & UI_BIT_TMP_CS) != 0u); /* CS# high = deselected */
    assert((UI_EXP_OLAT_IDLE & UI_BIT_TMAG_CS) != 0u);
    assert((UI_EXP_OLAT_IDLE & UI_BIT_BUZZER) == 0u); /* buzzer off */
    assert((UI_EXP_GPPU & UI_BIT_TMP_CS) == 0u);
    /* every buzzer write keeps GP7 high */
    assert(((UI_EXP_OLAT_IDLE | UI_BIT_BUZZER) & UI_BIT_TMP_CS) != 0u);
}

/* U6 / item 5: GP0 select/start, GP1 stop, GP2 back (= the old RESET, still the fault reset). */
static void test_ui_button_bits(void)
{
    assert(UI_BIT_BTN_START == 0x01u && UI_BIT_BTN_STOP == 0x02u && UI_BIT_BTN_BACK == 0x04u);
}

/* U14.2 / U15 / item 6, driven at the 1 kHz poll. */
static bool run_polls(platform_ui_link_t *l, uint32_t *t, uint32_t from_good_end, bool ok, uint32_t n, bool *stop_seen)
{
    (void)from_good_end;
    bool lost = false;
    for (uint32_t i = 0; i < n; i++) {
        (*t) += UI_POLL_PERIOD_MS;
        lost = platform_ui_link_poll(l, *t, ok, UI_LOST_STOP_MS);
        if (platform_ui_link_take_stop(l)) *stop_seen = true;
    }
    return lost;
}

static void test_ui_lost_50ms_does_not_stop(void)
{
    platform_ui_link_t l; uint32_t t = 1000; bool stop = false;
    platform_ui_link_init(&l, t);
    run_polls(&l, &t, 0, true, 20, &stop);
    run_polls(&l, &t, 0, false, 50, &stop); /* 50 ms of failed polls */
    assert(!stop && !l.stop_latched);
    run_polls(&l, &t, 0, true, 5, &stop);    /* recovers */
    assert(!stop && !l.stop_latched && !platform_ui_link_take_stop(&l));
}

static void test_ui_lost_exactly_100ms_does_not_stop_101_does(void)
{
    platform_ui_link_t l; uint32_t t = 0; bool stop = false;
    platform_ui_link_init(&l, t);
    run_polls(&l, &t, 0, false, 100, &stop); /* 100 ms since the last good read: not "more than" */
    assert(!stop);
    run_polls(&l, &t, 0, false, 1, &stop);   /* 101 ms */
    assert(stop && l.stop_latched);
}

static void test_ui_lost_over_100ms_stops_and_recovery_does_not_restart(void)
{
    platform_ui_link_t l; uint32_t t = 5000; bool stop = false;
    platform_ui_link_init(&l, t);
    assert(run_polls(&l, &t, 0, false, 150, &stop));
    assert(stop);
    /* still lost: STOP keeps reading pressed */
    assert(platform_ui_link_take_stop(&l) && platform_ui_link_take_stop(&l));
    /* board comes back (re-configured): the STOP is reported once more, then released; no START is ever
     * produced by the link logic */
    platform_ui_link_reacquired(&l, t);
    assert(platform_ui_link_take_stop(&l));
    assert(!platform_ui_link_take_stop(&l));
}

static void test_ui_lost_short_outage_between_samples_still_reported(void)
{
    /* The control task only samples take_stop() every few ms; a loss that has latched and recovered in
     * between must still be reported once. */
    platform_ui_link_t l; uint32_t t = 0; bool unused = false;
    platform_ui_link_init(&l, t);
    for (uint32_t i = 0; i < 120; i++) { t++; (void)platform_ui_link_poll(&l, t, false, UI_LOST_STOP_MS); }
    (void)unused;
    platform_ui_link_reacquired(&l, t);
    (void)platform_ui_link_poll(&l, ++t, true, UI_LOST_STOP_MS);
    assert(platform_ui_link_take_stop(&l));
    assert(!platform_ui_link_take_stop(&l));
}

/* U14.2 / U21 item 8: a confirmed expander reset (IODIR back at its POR value) is a UI loss: the
 * board browned out and a press in that time was not seen. STOP latches at once, stays while the link
 * is bad, and is reported once more after the board is re-configured. */
static void test_ui_expander_reset_latches_stop(void)
{
    platform_ui_link_t l; uint32_t t = 100; bool stop = false;
    platform_ui_link_init(&l, t);
    run_polls(&l, &t, 0, true, 10, &stop);
    assert(!stop);
    platform_ui_link_reset_seen(&l);
    assert(l.stop_latched && platform_ui_link_take_stop(&l) && platform_ui_link_take_stop(&l));
    platform_ui_link_reacquired(&l, t);
    assert(platform_ui_link_take_stop(&l));
    assert(!platform_ui_link_take_stop(&l));
    run_polls(&l, &t, 0, true, 10, &stop);
    assert(!platform_ui_link_take_stop(&l));
}

static void test_ui_lost_clock_wrap(void)
{
    platform_ui_link_t l; uint32_t t = 0xFFFFFFC0u; bool stop = false;
    platform_ui_link_init(&l, t);
    run_polls(&l, &t, 0, false, 100, &stop);
    assert(!stop);
    run_polls(&l, &t, 0, false, 1, &stop);
    assert(stop);
}

/* A fault names the plug to look at, or the mains, and only when the readings say so. */
#define PANEL_CHARS 21u /* two lines of a 256 pixel display, 12 pixels a character */
static const char *word(platform_fault_kind_t k, platform_fault_seen_t s)
{
    const char *w = platform_fault_word(k, &s);
    assert(!w || strlen(w) <= PANEL_CHARS);
    return w ? w : "-";
}
static void test_fault_words(void)
{
    const platform_fault_seen_t ok = {.trips_known = true, .hs_read = true, .coil_read = true, .left_fan = true, .right_fan = true};
    platform_fault_seen_t s = ok;
    /* A plug off: no reading, and the hardware's own open-sensor trip. */
    s.coil_read = false; s.coil_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, s), "COIL SENSOR J1") && !strcmp(word(PLATFORM_FAULT_BUS, s), "COIL SENSOR J1"));
    s = ok; s.hs_read = false; s.hs_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, s), "HEATSINK SENSOR J2") && !strcmp(word(PLATFORM_FAULT_BUS, s), "HEATSINK SENSOR J2"));
    s.coil_read = false; s.coil_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, s), "SENSORS J1 AND J2"));
    s = ok; s.rtd_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_BUS, s), "PAN SENSOR J3"));
    /* Hot for real, or no reason seen: the old words stay. */
    s = ok; s.coil_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, s), "-") && !strcmp(word(PLATFORM_FAULT_BUS, s), "-"));
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, ok), "-") && !strcmp(word(PLATFORM_FAULT_BUS, ok), "-"));
    /* The power board's own fault line wins over any sensor: never send someone to a plug then. */
    s = ok; s.bus_fault = true; s.coil_read = false; s.coil_trip = s.rtd_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_BUS, s), "-"));
    /* Permission lost with both readings gone but no trip seen: not a plug. And a stale expander says nothing. */
    s = ok; s.coil_read = false;
    assert(!strcmp(word(PLATFORM_FAULT_BUS, s), "-"));
    s.trips_known = false; s.coil_trip = s.rtd_trip = true;
    assert(!strcmp(word(PLATFORM_FAULT_BUS, s), "-"));
    /* U15 (board_watch.h): the air or the rim, unless a plug explains it. The adapter before the fans it feeds. */
    s = ok; s.board = "NO AIR OVER THE BOARD";
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, s), "NO AIR OVER THE BOARD"));
    s.hs_read = false;
    assert(!strcmp(word(PLATFORM_FAULT_HEAT, s), "HEATSINK SENSOR J2"));
    s = ok; s.v15 = "WRONG 15 V ADAPTER"; s.left_fan = s.right_fan = false;
    assert(!strcmp(word(PLATFORM_FAULT_FAN, s), "WRONG 15 V ADAPTER"));
    /* The line: only when it is all that was found. */
    s = ok; s.line = PLATFORM_LINE_LOST;
    assert(!strcmp(word(PLATFORM_FAULT_STAGE, s), "MAINS DIPPED"));
    s.line = PLATFORM_LINE_LOW;
    assert(!strcmp(word(PLATFORM_FAULT_STAGE, s), "MAINS UNDER 100 V"));
    s.binding_fault = true;
    assert(!strcmp(word(PLATFORM_FAULT_STAGE, s), "-"));
    s.binding_fault = false; s.bus_fault = true;
    assert(!strcmp(word(PLATFORM_FAULT_STAGE, s), "-") && !strcmp(word(PLATFORM_FAULT_STAGE, ok), "-"));
    s.binding_fault = s.k1_open = true;
    assert(!strcmp(word(PLATFORM_FAULT_STAGE, s), "RELAY K1 NOT CLOSED") && !strcmp(word(PLATFORM_FAULT_BUS, s), "-"));
    /* Which fan. */
    s = ok; s.left_fan = false;
    assert(!strcmp(word(PLATFORM_FAULT_FAN, s), "LEFT FAN J10"));
    s.right_fan = false;
    assert(!strcmp(word(PLATFORM_FAULT_FAN, s), "FANS J10 AND J15"));
    s.left_fan = true;
    assert(!strcmp(word(PLATFORM_FAULT_FAN, s), "RIGHT FAN J15") && !strcmp(word(PLATFORM_FAULT_FAN, ok), "-"));
}

int main(void)
{
    TEST(test_fault_words);
    TEST(test_word_to_ohm);
    TEST(test_fault_bit_and_bad_rref_are_infinite);
    TEST(test_rref_matches_threshold_words);
    TEST(test_cr7_corrections);
    TEST(test_stage_power);
    TEST(test_rtd_sentinel_semantics);
    TEST(test_iec60751_table);
    TEST(test_sensor_failure_classes);
    TEST(test_power_bus_trip);
    TEST(test_power_tank_trip);
    TEST(test_bias_config_values);
    TEST(test_permit_level_timing);
    TEST(test_bias_low_with_permit_low_passes);
    TEST(test_bias_high_with_permit_low_trips);
    TEST(test_bias_idle_glitch_filter);
    TEST(test_bias_idle_line_frequency_intermittent);
    TEST(test_bias_idle_refused_start_pulse);
    TEST(test_bias_lost_keyed_to_permit);
    TEST(test_bias_drop_during_run_trips);
    TEST(test_bias_glitch_filter);
    TEST(test_blower_floor_never_switches_off);
    TEST(test_fan_requests);
    TEST(test_fault_log_ring);
    TEST(test_fault_log_rejects_corrupt_blob);
    TEST(test_display_text);
    TEST(test_oled_framebuffer);
    TEST(test_debounce);
    TEST(test_quadrature);
    TEST(test_buzzer);
    TEST(test_ui_spi_clocks);
    TEST(test_ui_debounce_covers_contact_bounce);
    TEST(test_ui_oled_powerup_wait);
    TEST(test_ui_gp7_deselected_output);
    TEST(test_ui_button_bits);
    TEST(test_ui_lost_50ms_does_not_stop);
    TEST(test_ui_lost_exactly_100ms_does_not_stop_101_does);
    TEST(test_ui_lost_over_100ms_stops_and_recovery_does_not_restart);
    TEST(test_ui_lost_short_outage_between_samples_still_reported);
    TEST(test_ui_lost_clock_wrap);
    TEST(test_ui_expander_reset_latches_stop);
    printf("%u platform logic tests passed\n", tests);
    return 0;
}
