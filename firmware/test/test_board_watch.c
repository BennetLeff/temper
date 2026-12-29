/* board_watch.c: U15's spare inputs on controller R2. Codes are worked out here from the parts, not with the code under test. */
#include "../components/control/board_watch.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

static unsigned tests;
static board_watch_t W;
static board_watch_in_t I;

/* 104GT-2 and Vishay NTCALUG01A104GA at round temperatures, ohm (their data sheets' tables) */
#define GT2_0   353700.0
#define GT2_25  100000.0
#define GT2_100 5556.0
#define ALU_25  100000.0
#define ALU_100 5835.0
static double gt2(double c) { return ntc_channel_r_at(&THERMAL_NTC_COIL, (float)c); }
static double alu(double c) { return ntc_channel_r_at(&THERMAL_NTC_SINK, (float)c); }
static uint16_t code(double r, double up) { return (uint16_t)lround(4096.0 * r / (r + up)); }
static float pin(double r, double up, double supply) { return (float)(supply * r / (r + up) * 5900.0 / 6900.0); }
static uint16_t v15(double v, double supply) { return (uint16_t)lround(v * 0.10794 * 4096.0 / supply); }
static void beads(double sink_r, double coil_r)
{
    I.sink = code(sink_r, 30e3);
    I.coil = code(coil_r, 16.5e3);
    I.sink_pin_mv = pin(sink_r, 30e3, 3300);
    I.coil_pin_mv = pin(coil_r, 16.5e3, 3300);
}
static void good(void)
{
    memset(&I, 0, sizeof I);
    I.fresh = true;
    I.ref = (uint16_t)lround(2500.0 * 4096.0 / 3300.0);
    I.air = code(gt2(35), 10e3);
    I.v15 = v15(15.0, 3.3);
    beads(ALU_25, GT2_25);
    I.rim_mean = code(gt2(60), 1e3);
    I.pan_c = 25;
}
static void run(float s) { for (int i = 0; i < (int)lroundf(s * 10); i++) board_watch_step(&W, &I, 0.1f); }
static void fresh(void) { board_watch_init(&W); good(); run(1); }

static void test_before_the_first_round(void)
{
    board_watch_init(&W);
    assert(W.out.cap_pct == 0 && W.out.v15_out && !W.out.v15_stop && !W.out.air_ready && W.out.air_stop == BOARD_AIR_OK);
    good();
    I.fresh = false;
    run(1);
    assert(W.out.cap_pct == 0 && W.out.v15_out && !W.out.air_ready && isnan(W.out.air_c) && W.out.sink.state == NTC_BAD_ARG);
    run(2.5f);
    assert(W.out.air_stop == BOARD_AIR_NO_BEAD && W.out.v15_stop);
    I.fresh = true;
    run(0.1f);
    assert(W.out.cap_pct == 100 && !W.out.v15_out && !W.out.v15_stop && W.out.air_ready && W.out.air_stop == BOARD_AIR_OK);
    tests++;
}

static void test_readings(void)
{
    fresh();
    assert(fabsf(W.out.supply_mv - 3300) < 2 && fabsf(W.out.v15_v - 15) < 0.01f && fabsf(W.out.air_c - 35) < 0.1f);
    beads(ALU_100, GT2_100);
    run(0.1f);
    assert(W.out.sink.state == NTC_OK && fabsf(W.out.sink.temp_c - 100) < 0.2f);
    assert(W.out.coil.state == NTC_OK && fabsf(W.out.coil.temp_c - 100) < 0.2f);
    /* the supply cancels: codes are ratios */
    I.ref = (uint16_t)lround(2500.0 * 4096.0 / 3170.0);
    run(0.1f);
    assert(fabsf(W.out.coil.temp_c - 100) < 0.2f && fabsf(W.out.supply_mv - 3170) < 2);
    tests++;
}

/* The rim bead for HOT GLASS, from U15: also under the 92 C where the processor's own input ends. */
static void test_rim_for_the_glass(void)
{
    for (int c = 25; c <= 250; c += 25) assert(fabsf(board_rim_read((float)(4096.0 * gt2(c) / (gt2(c) + 1e3))) - (float)c) < 0.5f);
    assert(fabsf(board_rim_read(code(gt2(42), 1e3) + 4.0f) - 42) < 1.6f); /* U15 four codes out */
    assert(isnan(board_rim_read(4095)) && isnan(board_rim_read(NAN)) && board_rim_read(1) > 300);
    tests++;
}

/* The heatsink and coil at 0 C: the processor calls the coil cold or open, U15 reads it. An open lead stays open. */
static void test_cold_kitchen(void)
{
    float t;
    bool low;
    fresh();
    beads(alu(0), GT2_0);
    ntc_status_t st = ntc_channel_temp_c(&THERMAL_NTC_COIL, I.coil_pin_mv, &t);
    assert(st == NTC_BELOW_RANGE);
    run(5);
    assert(!W.out.coil.differ && !W.out.sink.differ && W.out.coil.state == NTC_OK && fabsf(W.out.coil.temp_c) < 0.3f);
    assert(board_bead_merge(&W.out.coil, st, t, &t, &low) && !low && fabsf(t) < 0.3f);
    /* open: every input at the supply */
    I.coil = 4095;
    I.coil_pin_mv = 3300.0f * 5900 / 6900;
    run(0.1f);
    st = ntc_channel_temp_c(&THERMAL_NTC_COIL, I.coil_pin_mv, &t);
    assert((W.out.coil.state == NTC_BELOW_RANGE || W.out.coil.state == NTC_OPEN) && st != NTC_OK);
    (void)board_bead_merge(&W.out.coil, st, t, &t, &low);
    assert(low);
    /* U15 says 60 C where the processor says cold: not taken as cold */
    I.coil = code(gt2(60), 16.5e3);
    run(0.5f);
    (void)board_bead_merge(&W.out.coil, NTC_BELOW_RANGE, 8, &t, &low);
    assert(low);
    /* no U15: as before R2 */
    I.fresh = false;
    run(0.1f);
    assert(board_bead_merge(&W.out.coil, NTC_BELOW_RANGE, 8, &t, &low) && low && t == 8);
    assert(board_bead_merge(&W.out.coil, NTC_OK, 50, &t, &low) && !low && t == 50);
    assert(!board_bead_merge(&W.out.coil, NTC_SHORT, NAN, &t, &low) && !low && isnan(t));
    assert(!board_bead_merge(&W.out.coil, NTC_OPEN, NAN, &t, &low) && low);
    tests++;
}

static void test_readings_must_agree(void)
{
    float t;
    bool low;
    static const float at[] = {15, 25, 60, 100, 150};
    for (unsigned k = 0; k < 5; k++)
        for (int side = -1; side <= 1; side += 2) {
            /* 55 mV apart, the most two healthy readings can be: never a difference */
            fresh();
            beads(alu(at[k]), gt2(at[k]));
            I.coil_pin_mv += side * 55;
            I.sink_pin_mv += side * 55;
            run(10);
            assert(!W.out.coil.differ && !W.out.sink.differ);
            /* 15 K apart: found in 1 s, then no reading; it comes back when they agree again */
            if (at[k] < 40) continue;
            I.coil_pin_mv = pin(gt2(at[k] + 15 * side), 16.5e3, 3300);
            run(0.8f);
            assert(!W.out.coil.differ);
            run(0.4f);
            assert(W.out.coil.differ && !W.out.sink.differ);
            assert(!board_bead_merge(&W.out.coil, NTC_OK, at[k], &t, &low) && isnan(t) && !low);
            I.coil_pin_mv = pin(gt2(at[k]), 16.5e3, 3300);
            run(1.2f);
            assert(!W.out.coil.differ);
        }
    /* one of them open while the other reads a temperature */
    fresh();
    beads(ALU_100, GT2_100);
    I.sink = 4095;
    run(1.2f);
    assert(W.out.sink.differ);
    fresh();
    beads(ALU_100, GT2_100);
    I.sink_pin_mv = 3300.0f * 5900 / 6900;
    run(1.2f);
    assert(W.out.sink.differ);
    /* the processor has no reading at all: not judged here (its own checks stop the heat) */
    fresh();
    I.coil_pin_mv = NAN;
    run(5);
    assert(!W.out.coil.differ);
    tests++;
}

static void test_v15(void)
{
    static const struct { double v; bool out; } P[] = {{13.4, true}, {13.6, false}, {15, false}, {15.9, false}, {16.1, true}, {0, true}, {18.7, true}, {24, true}};
    for (unsigned k = 0; k < sizeof P / sizeof P[0]; k++) {
        fresh();
        I.v15 = v15(P[k].v, 3.3);
        run(0.1f);
        assert(W.out.v15_out == P[k].out && !W.out.v15_stop);
        run(3);
        assert(W.out.v15_stop == P[k].out);
        const char *w = board_watch_v15(&W.out);
        assert(P[k].out ? !strcmp(w, P[k].v > 5 ? "WRONG 15 V ADAPTER" : "15 V ADAPTER J13") : w == NULL);
        I.v15 = v15(15, 3.3);
        run(0.1f);
        assert(!W.out.v15_out && !W.out.v15_stop);
    }
    /* dips of 2 s never stop it */
    fresh();
    for (int n = 0; n < 5; n++) {
        I.v15 = v15(12, 3.3);
        run(2);
        assert(!W.out.v15_stop);
        I.v15 = v15(15, 3.3);
        run(0.1f);
    }
    tests++;
}

static void air(double c) { I.air = code(gt2(c), 10e3); }
static void test_air_bead(void)
{
    fresh();
    air(51.5); run(20);
    assert(!W.out.air_warm && W.out.cap_pct == 100 && board_watch_notice(&W.out) == NULL);
    air(52.5); run(1);
    assert(W.out.air_warm && W.out.cap_pct >= 94 && W.out.cap_pct < 100 && !strcmp(board_watch_notice(&W.out), "WARM AIR: CHECK VENTS"));
    air(57); run(1);
    assert(W.out.cap_pct >= 48 && W.out.cap_pct <= 51);
    air(62.2); run(60);
    assert(W.out.cap_pct == 0 && W.out.air_stop == BOARD_AIR_OK);
    air(65.5); run(2.8f);
    assert(W.out.air_stop == BOARD_AIR_OK);
    run(0.4f);
    assert(W.out.air_stop == BOARD_AIR_HOT && !strcmp(board_watch_stop(&W.out), "NO AIR OVER THE BOARD"));
    air(53); run(10);
    assert(W.out.air_stop == BOARD_AIR_HOT); /* kept until it is cool */
    air(51); run(0.1f);
    assert(W.out.air_stop == BOARD_AIR_OK && W.out.cap_pct == 100 && !W.out.air_warm);
    /* the warmer the bead, the less power: never the other way */
    int was = 100;
    for (double c = 40; c < 70; c += 0.5) {
        fresh();
        air(c); run(0.1f);
        assert(W.out.cap_pct <= was);
        was = W.out.cap_pct;
    }
    /* open, shorted, no data: START refused at once, stop after 3 s, and the power stays where it was in between */
    for (int k = 0; k < 3; k++) {
        fresh();
        air(57); run(1);
        const uint8_t cap = W.out.cap_pct;
        if (k == 0) I.air = 4095; else if (k == 1) I.air = 40; else I.fresh = false;
        run(2.8f);
        assert(!W.out.air_ready && W.out.air_stop == BOARD_AIR_OK && W.out.cap_pct == cap && isnan(W.out.air_c));
        run(0.4f);
        assert(W.out.air_stop == BOARD_AIR_NO_BEAD && W.out.cap_pct == 0 && !strcmp(board_watch_stop(&W.out), "AIR SENSOR J2"));
        good(); run(0.1f);
        assert(W.out.air_stop == BOARD_AIR_OK && W.out.air_ready);
    }
    /* a kitchen at 0 C is not an open bead */
    fresh();
    air(0); run(10);
    assert(W.out.air_ready && W.out.air_stop == BOARD_AIR_OK && W.out.cap_pct == 100);
    tests++;
}

/* Open J12 is reported once the pan was hot for 240 s in all, and stops the heat; a fitted bead never. The slowest fitted bead of the pan model: 0.6 K for
 * each kelvin of the pan, 99 s behind, in a 5 C kitchen, read 48 codes high (more than the reviewer's leakage and offset). */
static void test_rim_missing(void)
{
    fresh();
    I.rim_mean = 4094;
    I.pan_c = 25; run(3000);
    assert(!W.out.rim_missing);
    I.pan_c = 100; run(230);
    assert(!W.out.rim_missing);
    run(20);
    assert(W.out.rim_missing && !strcmp(board_watch_stop(&W.out), "RIM SENSOR: PLUG J12"));
    I.pan_c = 50; run(400);
    assert(W.out.rim_missing); /* no START until it is plugged in, */
    I.rim_mean = code(gt2(60), 1e3); run(0.1f);
    assert(!W.out.rim_missing && board_watch_stop(&W.out) == NULL);
    I.rim_mean = 4094; I.pan_c = 100; run(250);
    assert(W.out.rim_missing);
    I.pan_c = 30; run(0.1f);
    assert(!W.out.rim_missing); /* or all is cold: then a fitted bead, too, may read open */

    /* U15 broken inside: the processor reads the bead, U15 does not. No waiting. */
    fresh();
    I.rim_mean = 4095; I.pan_c = 150; I.rim_pin_ok = true; run(0.8f);
    assert(!W.out.rim_missing);
    run(0.4f);
    assert(W.out.rim_missing);
    I.rim_pin_ok = false; run(0.1f);
    assert(W.out.rim_missing);

    fresh();
    float bead = 5;
    for (int s = 0; s < 3600; s++) {
        I.pan_c = 72;
        bead += (5 + 0.6f * (72 - 5) - bead) / 99.0f;
        I.rim_mean = fminf(4095, code(gt2(bead), 1e3) + 48.0f);
        run(1);
        assert(!W.out.rim_missing);
    }
    /* no pan reading or no mean yet: nothing said */
    fresh();
    I.rim_mean = NAN; I.pan_c = 100; run(400);
    assert(!W.out.rim_missing);
    board_watch_init(&W);
    good();
    I.rim_mean = 4094; I.pan_c = NAN; run(400);
    assert(!W.out.rim_missing);
    /* the panel is 21 characters wide */
    assert(strlen("NO AIR OVER THE BOARD") == 21 && strlen("WARM AIR: CHECK VENTS") == 21 && strlen("RIM SENSOR: PLUG J12") <= 21);
    tests++;
}

int main(void)
{
    test_before_the_first_round();
    test_readings();
    test_rim_for_the_glass();
    test_cold_kitchen();
    test_readings_must_agree();
    test_v15();
    test_air_bead();
    test_rim_missing();
    printf("board watch: %u tests passed\n", tests);
    return 0;
}
