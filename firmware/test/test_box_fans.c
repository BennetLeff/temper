/* Two box fans: speed from the coil current and the two sensors, full on anything unknown, and a stop seen at every speed. */
#include "../components/control/box_fans.h"
#include "../components/control/thermal_mgmt.h"
#include "../components/control/bench_cooker.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static float settle(float a, float sink, float coil)
{
    box_fans_t f;
    box_fans_init(&f);
    assert(f.speed == 1.0f); /* full at power-up */
    float s = 1.0f;
    for (int i = 0; i < 1500; i++) { s = box_fans_step(&f, a, 0, sink, coil, COOK_COIL_TRIP_C, false, 0.1f); (void)box_fans_order(&f, 0.1f); }
    return s;
}

/* The setting everyone gets is the unscaled table, here and in the image. */
static void first_build(void)
{
    static char text[60000];
    FILE *f = fopen(KCONFIG_FILE, "r");
    assert(f);
    text[fread(text, 1, sizeof text - 1, f)] = '\0';
    fclose(f);
    const char *at = strstr(text, "config TEMPER_BENCH_FAN_PCT\n"), *def = at ? strstr(at, "\n    default ") : NULL, *end = at ? strstr(at + 1, "\nconfig ") : NULL;
    assert(at && def && end && def < end && atoi(def + 13) == 100 && !(strstr(def + 1, "\n    default ") && strstr(def + 1, "\n    default ") < end));
}

static float with_pan(float a, float pan, float glass)
{
    box_fans_t f = {.speed = 0.35f, .order = 0.35f};
    box_fans_pan(&f, pan, glass);
    return box_fans_step(&f, a, 0, 40, 60, COOK_COIL_TRIP_C, false, 0.1f);
}

#if CONFIG_TEMPER_BENCH_FAN_PCT == 100
/* A hot pan heats the coil's air through the glass: enclosure sums, parity/air-noise/floor.txt. */
static void hot_pan(void)
{
    assert(with_pan(0, 100, 90) == 0.35f && with_pan(12, 139, NAN) == with_pan(12, 25, 25)); /* boiling water: no louder than before */
    assert(with_pan(0, 230, 100) > 0.60f && with_pan(0, 230, 100) < 0.63f);
    assert(with_pan(16.8f, 230, 100) > 0.80f && with_pan(16.8f, 230, 100) < 0.88f);
    assert(with_pan(0, 40, 230) == with_pan(0, 230, 40));       /* the pan taken off: the glass is still hot */
    assert(with_pan(0, NAN, 230) == with_pan(0, 230, NAN) && with_pan(0, NAN, NAN) == with_pan(0, 250, 250) && with_pan(0, 900, 25) == with_pan(0, 250, 25));
    assert(with_pan(28, NAN, NAN) == 1.0f);
    for (float a = 0; a <= 28; a += 1) for (float c = 25; c < 260; c += 5) assert(with_pan(a, c, 25) >= with_pan(a, 25, 25) && with_pan(a, c + 5, 25) >= with_pan(a, c, 25));
}

/* Low heat comes in bursts (slow_burst.h: 9 A for 2.4 s or more, then 3 to 7 s off). The fans keep one speed through them, to 1.5 %, and never less than the coil asks for. */
static void bursts(void)
{
    box_fans_t f = {.speed = 0.35f, .order = 0.35f, .judged = 0.35f};
    float lo = 9, hi = 0;
    for (int k = 0; k < 3000; k++) {
        const float a = k % 94 < 24 ? 9 : 0, s = box_fans_step(&f, a, 0, 40, 60, COOK_COIL_TRIP_C, false, 0.1f), o = box_fans_order(&f, 0.1f);
        assert(s >= 0.35f + 0.65f * (a / 28) * (a / 28) - 1e-5f);
        if (k > 1000) { lo = fminf(lo, o); hi = fmaxf(hi, o); }
    }
    printf("low heat in bursts of 9 A: the fans at %.1f to %.1f %%\n", 100.0 * (double)lo, 100.0 * (double)hi);
    assert(hi - lo < 0.016f && hi < 0.42f);
}

/* Power-up: the first ticks know nothing and ask for full speed. The fans, told 35 % and climbing, stop where they are and go back. */
static void quiet_start(void)
{
    box_fans_t f;
    box_fans_init(&f);
    float top = 0;
    for (int k = 0; k < 900; k++) { (void)box_fans_step(&f, 0, 0, 25, 25, COOK_COIL_TRIP_C, k < 5, 0.1f); top = fmaxf(top, box_fans_order(&f, 0.1f)); assert(f.judged <= f.speed + 1e-6f && f.order <= f.speed); }
    printf("power-up with half a second of no readings: the fans told %.0f %% at most, %.0f at the end\n", 100.0 * (double)top, 100.0 * (double)f.order);
    assert(top < 0.47f && f.order == 0.35f);
}

#else
/* After the air was measured: every speed that follows the heat is lower, a fault's and a hot sensor's is not, and a stopped or slow fan is found as before. */
static int scaled(void)
{
    const float k = (float)CONFIG_TEMPER_BENCH_FAN_PCT / 100.0f;
    assert(fabsf(settle(0, 25, 25) - 0.35f * k) < 1e-4f && fabsf(settle(28, 50, 60) - k) < 1e-4f);
    assert(settle(28, 65, 60) == 1.0f && settle(0, 25, COOK_COIL_TRIP_C - 15) == 1.0f && with_pan(NAN, 25, 25) == 1.0f);
    assert(fabsf(with_pan(28, 250, 25) - k) < 1e-4f);          /* full current over a hot pan: the table's most, not more */
    assert(fabsf(box_fans_min_rpm(0) - 0.8f * 0.35f * k * BOX_FAN_RPM) < 1.0f && box_fans_rpm_ok(0.9f * 0.35f * k * BOX_FAN_RPM, 0.35f * k)); /* a good fan at rest */
    assert(box_fans_min_rpm(0) >= BLOWER_STALL_RPM && box_fans_drive(0) > 0u);
    for (float x = 0.35f * k; x <= 1.0f; x += 0.01f) assert(fabsf((2000.0f + 8500.0f * (float)box_fans_drive(x) / 255.0f) / BOX_FAN_RPM - x) < 0.0045f);
    for (int i = 0; i <= 20; i++) { /* START, the fan at this share of its order */
        const float share = (float)i / 20.0f;
        box_fans_t f;
        box_fans_init(&f);
        f.speed = f.order;
        box_fan_watch_t w = {0};
        float x = f.order, lost = 99.0f;
        box_fan_note(&w, true, 1);
        for (int t = 1; t <= 300; t++) {
            (void)box_fans_step(&f, 28, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f);
            x += (box_fans_order(&f, 0.1f) * share - x) * 0.1f;
            if (t % 10 == 0) box_fan_note(&w, box_fans_rpm_ok(x * BOX_FAN_RPM, f.judged), t * 100);
            if (!box_fan_turning(&w, t * 100) && lost > 98.0f) lost = (float)t / 10.0f;
        }
        assert((share > 0.78f || lost < 14.0f) && (share < 0.9f || lost > 98.0f));
    }
    printf("box fans at %d %% of the table: ok\n", CONFIG_TEMPER_BENCH_FAN_PCT);
    return 0;
}
#endif

int main(void)
{
#if CONFIG_TEMPER_BENCH_FAN_PCT != 100
    first_build();
    return scaled();
#else
    assert(fabsf(settle(0, 25, 25) - 0.35f) < 1e-4f);
    assert(fabsf(settle(28, 50, 60) - 1.0f) < 1e-4f);
    assert(settle(20, 50, 60) > settle(10, 50, 60));
    first_build(); hot_pan(); bursts(); quiet_start();
    assert(settle(28, 65, 60) == 1.0f && settle(0, 65, 25) == 1.0f);   /* a hot heatsink, heating or not */
    assert(settle(28, 50, COOK_COIL_TRIP_C - 15) == 1.0f);
    assert(settle(60, 50, 60) == 1.0f);
    assert(BOX_FAN_SINK_HI_C + 10 <= COOK_SINK_TRIP_C);                 /* full well before heating stops */

    /* Any unknown: at once, from the slowest. */
    float bad[][4] = {{NAN, 25, 25, 0}, {0, NAN, 25, 0}, {0, 25, NAN, 0}, {0, 25, 25, 1}, {-1, 25, 25, 0}, {INFINITY, 25, 25, 0}};
    for (unsigned i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        box_fans_t f = {.speed = 0.35f};
        assert(box_fans_step(&f, bad[i][0], 0, bad[i][1], bad[i][2], COOK_COIL_TRIP_C, bad[i][3] != 0, 0.1f) == 1.0f);
    }
    /* Up at once, down at 2 % a second, and a bad time step never slows it. */
    box_fans_t f = {.speed = 0.35f};
    assert(box_fans_step(&f, 28, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) == 1.0f);
    f.order = 1.0f; /* the fans have been told so, and climbed */
    assert(fabsf(box_fans_step(&f, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 1.0f) - 0.98f) < 1e-4f);
    float was = f.speed;
    assert(box_fans_step(&f, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, NAN) == was && box_fans_step(&f, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 100.0f) == was);

    /* A pan that takes the full wall current at a small coil current still heats the board's bus side. */
    box_fans_t w = {.speed = 0.35f};
    assert(fabsf(box_fans_step(&w, 20, 15, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) - 1.0f) < 1e-4f);
    w.speed = 0.35f;
    assert(box_fans_step(&w, 20, NAN, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) == 1.0f);

    /* The stop check comes once a second also while the speed is being raised on every tick. */
    uint32_t ticks = 0;
    unsigned checks = 0;
    for (int i = 0; i < 1000; i++) {
        bool due = false;
        assert(box_fans_service(&ticks, 10, true, &due));
        checks += due;
    }
    assert(checks == 100);
    for (int i = 1; i <= 20; i++) {
        bool due = false;
        assert(box_fans_service(&ticks, 10, false, &due) == (i % 10 == 0) && due == (i % 10 == 0));
    }

    assert(box_fans_drive(1.0f) == 255 && box_fans_drive(NAN) == 255 && box_fans_drive(INFINITY) == 255);
    /* The maker's line, San Ace catalogue page 121: 2000 rpm at 0 % duty, 10500 at 100 %. The fan turns at the ordered share, and never below it. */
    for (float x = 0.0f; x <= 1.0f; x += 0.01f) {
        float rpm = 2000.0f + 8500.0f * (float)box_fans_drive(x) / 255.0f, want_rpm = BOX_FAN_RPM * fmaxf(x, BOX_FAN_MIN);
        assert(rpm >= want_rpm - 1.0f && rpm <= want_rpm + 35.0f);
    }

    /* A stop is seen at every speed; a fan 15 % slow is not one, 25 % slow is. Faster than a fan can turn is a pickup on an open lead, not a fan. */
    for (int k = 35; k <= 100; k += 5) {
        float s = (float)k / 100.0f;
        uint16_t at = (uint16_t)(7864320.0f / (0.85f * s * BOX_FAN_RPM)), slow = (uint16_t)(7864320.0f / (0.75f * s * BOX_FAN_RPM));
        assert(box_fans_count_ok(at, s) && !box_fans_count_ok(slow, s) && !box_fans_count_ok(0x1FFF, s) && !box_fans_count_ok(0, s));
        assert(!box_fans_count_ok(1, s) && !box_fans_count_ok(20, s) && !box_fans_count_ok(600, s) && box_fans_count_ok(700, s));
        assert(box_fans_min_rpm(s) >= BLOWER_STALL_RPM);
    }
    assert(!box_fans_rpm_ok(NAN, 1.0f) && !box_fans_rpm_ok(400000.0f, 1.0f) && box_fans_rpm_ok(10500.0f, 1.0f) && !box_fans_rpm_ok(8000.0f, 1.0f));

    /* START from idle orders full speed at once; a sound fan needs time to get there and is not lost meanwhile. One stuck at its idle speed is. */
    for (int stuck = 0; stuck <= 1; stuck++) {
        box_fans_t u = {.speed = 0.35f, .judged = 0.35f};
        box_fan_watch_t right = {0};
        blower_stall_t left;
        blower_stall_init(&left);
        float rpm = 0.35f * BOX_FAN_RPM;
        int64_t lost_at = 0;
        bool stalled = false;
        box_fan_note(&right, true, 1);
        for (int64_t t = 100; t <= 40000; t += 100) {
            float s = box_fans_step(&u, 28, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f);
            assert(s == 1.0f && u.judged <= s);
            if (!stuck) rpm += (BOX_FAN_RPM - rpm) * 0.1f / 6.0f;          /* time constant 6 s: slow for a fan this size */
            if (t % 1000 == 0) box_fan_note(&right, box_fans_rpm_ok(rpm, u.judged), t);
            left.min_rpm = box_fans_min_rpm(u.judged);
            (void)blower_stall_update(&left, true, rpm, (uint32_t)t, 40, 40);
            stalled |= left.stalled;
            if (!lost_at && !box_fan_turning(&right, t)) lost_at = t;
        }
        assert(stuck ? lost_at > 0 && lost_at <= 11000 && stalled : !lost_at && !stalled);
        assert(u.judged == 1.0f);
    }
    /* The climb from rest at power-up: from 0.35 to full in 6.3 s, never a step, never behind the speed the fans are judged by. */
    {
        box_fans_t p;
        box_fans_init(&p);
        float was_o = 0.0f;
        int t = 0;
        for (; p.order < 1.0f; t++) {
            (void)box_fans_step(&p, 0, 0, 20, 20, COOK_COIL_TRIP_C, true, 0.1f); /* a fault asks for full: with nothing heating it can wait */
            float o = box_fans_order(&p, 0.1f);
            if (t) assert(o * o - was_o * was_o < 2 * BOX_FAN_CLIMB * 0.1f * 1.1f);
            else assert(o < 0.38f);
            assert(o >= p.judged && o <= p.speed && box_fans_drive(o) >= box_fans_drive(0.35f));
            was_o = o;
        }
        assert(t >= 58 && t <= 66 && p.order == 1.0f);
        /* START after a slow idle: the same climb, for the adapter's sake (enclosure/fan_peak.txt). Down it follows at once. */
        for (int k = 0; k < 1100; k++) { (void)box_fans_step(&p, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f); (void)box_fans_order(&p, 0.1f); }
        assert(fabsf(p.order - BOX_FAN_MIN) < 1e-4f);
        was_o = p.order;
        for (t = 0; p.order < 1.0f; t++) {
            assert(box_fans_step(&p, t & 1 ? NAN : 28, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) == 1.0f);
            float o = box_fans_order(&p, 0.1f);
            assert(o * o - was_o * was_o < 2 * BOX_FAN_CLIMB * 0.1f * 1.1f && o > was_o && o >= p.judged);
            was_o = o;
        }
        assert(t >= 58 && t <= 66);
        /* A bad time step neither stops the climb nor makes a step of it. */
        box_fans_init(&p);
        float o1 = box_fans_order(&p, NAN), o2 = box_fans_order(&p, 100.0f);
        assert(o1 > 0.35f && o2 > o1 && o2 < 0.42f);
    }
    /* From power-up, both fans judged as main.c and thermal_io.c do it. The same fan told full speed at once, as before controller R2, beside it:
     * a fan at a share of its ordered speed is found in the same second or sooner, and a sound one is seen before K2 is proven at 4.9 s. */
    for (int law = 0; law < 2; law++)
        for (float share = 0.0f; share <= 1.0f; share += 0.1f) {
            static float bad_at[2][11];
            box_fans_t p;
            box_fans_init(&p);
            box_fan_watch_t w = {0};
            float x = 0.0f, seen = 99.0f, lost = 99.0f;
            for (int k = 1; k <= 300; k++) {
                float s = box_fans_step(&p, k > 60 ? 28 : 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f), o = box_fans_order(&p, 0.1f);
                x += ((law ? o : s) * share - x) * 0.1f / 2.0f;     /* time constant 2 s; up to 3 s a sound one is seen by then */
                if (k % 10 == 0) box_fan_note(&w, box_fans_rpm_ok(x * BOX_FAN_RPM, p.judged), k * 100);
                bool turning = box_fan_turning(&w, k * 100);
                if (turning && seen > 98.0f) seen = (float)k / 10.0f;
                if (!turning && k > 49 && lost > 98.0f) lost = (float)k / 10.0f; /* from here on START is possible */
            }
            int i = (int)lroundf(share * 10.0f);
            bad_at[law][i] = lost;
            if (law) assert(bad_at[1][i] <= bad_at[0][i]);
            if (share < 0.75f) assert(lost < 13.0f);
            if (share > 0.95f) assert(seen < 4.9f && lost > 98.0f);
        }
    /* The same at START after a long slow idle, the fan failing at that moment or before, for fans that follow in 0.3 to 3 s. */
    for (int law = 0; law < 2; law++)
        for (int lag = 0; lag < 4; lag++)
            for (int i = 0; i <= 20; i++) {
                static const float TAU[] = {0.3f, 1.0f, 2.0f, 3.0f};
                static float bad_at[4][21];
                const float share = (float)i / 20.0f;
                box_fans_t p = {.speed = BOX_FAN_MIN, .order = BOX_FAN_MIN, .judged = BOX_FAN_MIN};
                box_fan_watch_t w = {0};
                float x = BOX_FAN_MIN, lost = 99.0f;
                box_fan_note(&w, true, 1);
                for (int k = 1; k <= 300; k++) {
                    float s = box_fans_step(&p, 28, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f), o = box_fans_order(&p, 0.1f);
                    x += ((law ? o : s) * share - x) * 0.1f / TAU[lag];
                    if (k % 10 == 0) box_fan_note(&w, box_fans_rpm_ok(x * BOX_FAN_RPM, p.judged), k * 100);
                    if (!box_fan_turning(&w, k * 100) && lost > 98.0f) lost = (float)k / 10.0f;
                }
                if (!law) bad_at[lag][i] = lost;
                else assert(lost <= bad_at[lag][i] && (share > 0.78f || lost < 14.0f) && (share < 0.95f || lost > 98.0f));
                if (law && lag == 3 && (i == 0 || i == 10 || i == 14)) printf("fan at %.0f %% of its order from START on: lost after %.1f s, %.1f with the old jump\n", (double)(100 * share), (double)lost, (double)bad_at[lag][i]);
            }
    /* Slowing down, the judged speed is never above the ordered one. */
    box_fans_t d = {.speed = 1.0f, .judged = 1.0f};
    for (int i = 0; i < 400; i++) {
        float s = box_fans_step(&d, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f);
        assert(d.judged <= s && d.judged >= s - 1e-6f);
    }
    /* From power-up both start at the slowest: nothing is judged at full speed before the fan can be there. */
    box_fans_init(&d);
    assert(d.speed == 1.0f && d.judged == BOX_FAN_MIN);
    float j = d.judged;
    (void)box_fans_step(&d, 0, 0, NAN, 40, COOK_COIL_TRIP_C, true, NAN); /* a bad time step does not hold the limit down for good */
    assert(d.judged > j);

    /* A slow fan: under 90 % of what it was told and not stopped at 80. */
    for (float s = 0.35f; s <= 1.0f; s += 0.05f) for (int pct = 0; pct <= 130; pct++) {
        const float rpm = BOX_FAN_RPM * s * (float)pct / 100.0f;
        const uint16_t c = rpm > 130.0f ? (uint16_t)lroundf(7864320.0f / rpm) : 0u;
        if (pct != 90) assert(box_fans_rpm_well(rpm, s) == (pct > 90 && rpm <= BOX_FAN_RPM_MOST));
        if (pct < 89 || (pct > 91 && fabsf(rpm - BOX_FAN_RPM_MOST) > 100.0f)) assert(box_fans_count_well(c, s) == box_fans_rpm_well(rpm, s));
        if (pct > 81 && pct < 90) assert(box_fans_rpm_ok(rpm, s) && !box_fans_rpm_well(rpm, s)); /* between the two: no fault */
        if (box_fans_rpm_well(rpm, s)) assert(box_fans_rpm_ok(rpm, s));
    }
    assert(!box_fans_rpm_well(NAN, 0.5f) && !box_fans_rpm_well(9449.0f, NAN) && box_fans_rpm_well(9451.0f, NAN) && !box_fans_count_well(0u, 0.35f)); /* an unknown order: full speed */
    assert(BOX_FAN_SLOW == 0.9f && BOX_FAN_SLOW_COIL_A == 26.5f && BOX_FAN_WELL_MS == 10000 && BOX_FAN_SLOW_MS <= 3000); /* enclosure/board.txt, OPEN.md H35 */
    for (int which = 0; which < 3; which++) { /* the left, the right, both */
        box_fans_slow_t sl = {0};
        box_fan_watch_t w[2] = {{0}, {0}};
        assert(box_fans_slow(&sl, &w[0], &w[1], 6000));                         /* never seen right: slow */
        for (int64_t t = 7000; t <= 300000; t += 1000) {
            const bool bad = t > 100000 && t <= 103000 + 1000 * which * 10;
            for (int k = 0; k < 2; k++) box_fan_note(&w[k], !(bad && (which == 2 || which == k)), t);
            const bool slow = box_fans_slow(&sl, &w[0], &w[1], t);
            const int64_t end = 103000 + 1000 * which * 10;
            if (t < 6000 + BOX_FAN_WELL_MS) assert(slow);
            else if (t <= 100000) assert(!slow);
            else if (which == 0) assert(!slow);                                 /* three bad readings and a good one: nothing */
            else if (t <= 103000) assert(!slow);
            else if (t <= end + BOX_FAN_WELL_MS - 1000) assert(slow);           /* from the fourth second on, and for 10 s after the last */
            else assert(!slow);
        }
        /* while it is held each bad reading begins the 10 s anew */
        int64_t t = 300000 + BOX_FAN_SLOW_MS + 1;
        assert(box_fans_slow(&sl, &w[0], &w[1], t));                            /* no more notes at all */
        for (int k = 0; k < 40; k++) {
            box_fan_note(&w[0], k % 8 != 7 || which == 1, t);
            box_fan_note(&w[1], k % 8 != 7 || which != 1, t);
            for (int i = 0; i < 10; i++, t += 100) assert(box_fans_slow(&sl, &w[0], &w[1], t)); /* as the program looks at it */
        }
        box_fan_note(&w[0], true, 400000);
        assert(box_fans_slow(&sl, &w[0], &w[1], 400000));                       /* one of the two is not enough */
    }

    /* Speeding up, at power-up and at START after a slow idle, a sound fan is not taken for slow when it follows in 2 s, and for 25 s at most when it
     * needs 6. One at 85 % is, soon, and for good. */
    for (int from = 0; from < 2; from++)
        for (int lag = 0; lag < 5; lag++)
            for (int share = 0; share < 2; share++) {
                static const float TAU[] = {0.3f, 1.0f, 2.0f, 3.0f, 6.0f};
                box_fans_t p;
                box_fans_init(&p);
                if (from) p = (box_fans_t){.speed = BOX_FAN_MIN, .order = BOX_FAN_MIN, .judged = BOX_FAN_MIN};
                box_fan_watch_t w = {0};
                box_fans_slow_t sl = {0};
                float x = from ? BOX_FAN_MIN : 0.0f;
                int n = 0;
                if (from) box_fan_note(&w, true, 1);
                for (int k = 1; k <= 1200; k++) {
                    (void)box_fans_step(&p, from || k > 60 ? 28 : 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f);
                    x += (box_fans_order(&p, 0.1f) * (share ? 0.85f : 1.0f) - x) * 0.1f / TAU[lag];
                    if (k % 10 == 0) box_fan_note(&w, box_fans_rpm_well(x * BOX_FAN_RPM, p.judged), k * 100);
                    if (from || k > 60) n += box_fans_slow(&sl, &w, &w, k * 100);
                }
                if (share) assert(n >= (from ? 1080 : 1040) && box_fans_slow(&sl, &w, &w, 120000));
                else assert(lag <= 2 ? n == 0 : n <= 250);
            }

    /* A good reading goes stale by the clock, whether the checks fail or the task that makes them stops. */
    box_fan_watch_t g = {0};
    assert(!box_fan_may_start(&g, 100) && !box_fan_may_start(&g, 1000000));     /* never seen: no start, ever */
    assert(!box_fan_turning(&g, 1000000));
    box_fan_note(&g, false, 1000);
    assert(!box_fan_may_start(&g, 1000));                                       /* a failed first reading is not a sighting */
    box_fan_note(&g, true, 2000);
    assert(box_fan_may_start(&g, 2000) && box_fan_may_start(&g, 2000 + BOX_FAN_START_MS) && !box_fan_may_start(&g, 2001 + BOX_FAN_START_MS));
    assert(box_fan_turning(&g, 2000 + BOX_FAN_LOST_MS) && !box_fan_turning(&g, 2001 + BOX_FAN_LOST_MS));   /* no more notes at all */
    assert(!box_fan_turning(&g, 2000 + (int64_t)60 * 24 * 3600 * 1000));       /* 60 days: past a 32-bit clock's turn */
    for (int64_t t = 3000; t <= 9000; t += 1000) box_fan_note(&g, false, t);   /* the chip stops answering after a good reading */
    assert(!box_fan_turning(&g, 9000));
    box_fan_note(&g, true, 9500);                                              /* one lost reading in between does no harm */
    box_fan_note(&g, false, 10500);
    assert(box_fan_turning(&g, 10500) && box_fan_may_start(&g, 10500));
    assert(box_fan_turning(&g, 9400) && box_fan_may_start(&g, 9400));          /* the reader took its clock just before the note */
    assert(BOX_FAN_START_MS >= 2000 && BOX_FAN_START_MS < BOX_FAN_LOST_MS && BOX_FAN_LOST_MS <= 6000);
    /* The speed raised on every tick, the fan stopped: seen all the same. */
    ticks = 0;
    int64_t lost = 0;
    box_fan_note(&g, true, 20000);
    for (int64_t t = 20100; t < 40000 && !lost; t += 100) {
        bool due = false;
        (void)box_fans_service(&ticks, 10, true, &due);
        if (due) box_fan_note(&g, false, t);
        if (!box_fan_turning(&g, t)) lost = t;
    }
    assert(lost > 20000 && lost <= 20000 + BOX_FAN_LOST_MS + 100);

    /* The left fan's detector takes the same moving limit. */
    blower_stall_t st;
    blower_stall_init(&st);
    st.min_rpm = box_fans_min_rpm(1.0f);
    assert(blower_stall_update(&st, true, 5000, 0, 40, 40) == 100 && blower_stall_update(&st, true, 5000, BLOWER_STALL_TIME_MS + 1, 40, 40) < 100 && st.stalled);
    st.min_rpm = box_fans_min_rpm(0.35f);
    assert(blower_stall_update(&st, true, 3600, BLOWER_STALL_TIME_MS + 2, 40, 40) == 100 && !st.stalled);
    st.min_rpm = 0; /* unset: the fixed limit still holds */
    assert(blower_stall_update(&st, true, BLOWER_STALL_RPM - 1, 10000, 40, 40) == 100 && blower_stall_update(&st, true, BLOWER_STALL_RPM - 1, 20000, 40, 40) < 100);
    printf("box fans: ok\n");
    return 0;
#endif
}
