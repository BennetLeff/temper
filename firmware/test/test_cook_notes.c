/* cook_notes.c: beeps and the memory of a cook that was cut off. */
#include "../components/control/cook_notes.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void test_chime(void)
{
    chime_t c = {0};
    assert(!chime_step(&c, 5, 7));
    for (int touched = 0; touched <= 1; touched++) {
        const uint32_t t0 = 0u - 100000u; /* over the clock's wrap */
        unsigned beeps = 0, last = 0;
        chime_start(&c, t0, 7);
        for (uint32_t t = 0; t < 400000u; t += 10u)
            if (chime_step(&c, t0 + t, touched && t >= 30000u ? 8u : 7u)) { assert(beeps == 0 || t - last == 3000u); beeps++; last = t; }
        assert(beeps == (touched ? 10u : 100u) && !c.on);
    }
}
static void test_arrival(void)
{
    arrival_t a;
    arrival_init(&a);
    assert(!arrival_step(&a, 100, ARRIVAL_NEAR_C, 20) && !arrival_step(&a, 100, ARRIVAL_NEAR_C, NAN) && !arrival_step(&a, 100, ARRIVAL_NEAR_C, 97.9f));
    assert(arrival_step(&a, 100, ARRIVAL_NEAR_C, 98.1f) && !arrival_step(&a, 100, ARRIVAL_NEAR_C, 90) && !arrival_step(&a, 100, ARRIVAL_NEAR_C, 101));
    assert(!arrival_step(&a, 80, ARRIVAL_NEAR_C, 101) && !arrival_step(&a, 80, ARRIVAL_NEAR_C, 79)); /* turned down: nothing to wait for */
    assert(!arrival_step(&a, 90, ARRIVAL_NEAR_C, 95) && !arrival_step(&a, 91, ARRIVAL_NEAR_C, 95));
    assert(!arrival_step(&a, 120, ARRIVAL_NEAR_C, 101) && arrival_step(&a, 120, ARRIVAL_NEAR_C, 119));
}
static void test_cut(void)
{
    cook_settings_t s = {.target_c = 140, .timer_min = 45, .end = COOK_END_KEEP_WARM, .speed = 7, .by_probe = true}, r;
    uint32_t left;
    char t[32];
    assert(cook_cut_unpack(cook_cut_pack(&s, 1379500), &r, &left));
    assert(r.target_c == 140 && r.timer_min == 45 && r.end == COOK_END_KEEP_WARM && r.speed == 7 && r.by_probe && left == 1380000);
    cook_cut_text(&r, false, t, sizeof t);
    assert(!strcmp(t, "STOPPED: WAS 140 C"));
    cook_cut_left_text(left, t, sizeof t);
    assert(!strcmp(t, "TIMER: 0:23 LEFT"));
    cook_cut_left_text(0, t, sizeof t);
    assert(t[0] == 0);
    s.timer_min = COOK_TIMER_MAX_MIN;
    assert(cook_cut_unpack(cook_cut_pack(&s, COOK_TIMER_MAX_MIN * 60000u), &r, &left) && left == COOK_TIMER_MAX_MIN * 60000u);
    cook_cut_left_text(left, t, sizeof t);
    assert(!strcmp(t, "TIMER: 72:00 LEFT") && strlen(t) <= 21);
    assert(!cook_cut_unpack(0, &r, &left) && !cook_cut_unpack(~0ull, &r, &left));
    for (int b = 60; b < 64; b++) assert(!cook_cut_unpack(cook_cut_pack(&s, 1000) ^ 1ull << b, &r, &left));
}
static bool gl(glass_t *g, uint32_t *t, double s, bool heat, float pan, float rim) /* s seconds of the same */
{
    for (; s > 0; s -= 0.1) { *t += 100u; (void)glass_step(g, *t, heat, pan, rim); }
    return g->hot;
}
static void test_glass(void)
{
    glass_t g;
    uint32_t t = 0u - 200000u;
    glass_init(&g); /* a start of the program: hot until it was seen cool for 4 min, whatever the first reading: it lags, and reads low */
    assert(gl(&g, &t, 235, false, 22, NAN) && !gl(&g, &t, 10, false, 22, NAN) && !gl(&g, &t, 3600, false, 34, 21));
    assert(gl(&g, &t, 1, true, 24, 21)); /* a quick sear: the reading is still low, the glass is not */
    assert(gl(&g, &t, 235, false, 30, 25) && !gl(&g, &t, 10, false, 30, 25));
    assert(gl(&g, &t, 600, true, 180, 150) && gl(&g, &t, 9000, false, 43, 41) && gl(&g, &t, 9000, false, 41, 43)); /* either one */
    assert(gl(&g, &t, 200, false, 41, 41) && gl(&g, &t, 0.1, false, 41, 42.5f) && gl(&g, &t, 235, false, 41, 41) && !gl(&g, &t, 10, false, 41, 41));
    glass_init(&g); /* a restart over hot glass, over glass that is no longer cold, and with a sensor that says nothing yet */
    assert(gl(&g, &t, 1, false, 120, NAN) && gl(&g, &t, 3 * 3600, false, 60, NAN));
    glass_init(&g);
    assert(gl(&g, &t, 235, false, 38, 37) && !gl(&g, &t, 10, false, 38, 37));
    glass_init(&g);
    assert(gl(&g, &t, 5, false, NAN, NAN) && gl(&g, &t, 235, false, 25, 22) && !gl(&g, &t, 10, false, 25, 22));
    for (int k = 0; k < 3; k++) { /* no pan sensor, no rim bead, neither: hot for 4 h after the last heat */
        const float pan = k == 1 ? 38 : NAN, rim = k == 0 ? 25 : NAN;
        glass_init(&g);
        assert(gl(&g, &t, 60, true, pan, rim) && gl(&g, &t, 4 * 3600 - 10, false, pan, rim) && !gl(&g, &t, 20, false, pan, rim));
        assert(!gl(&g, &t, 9 * 3600, false, pan, rim)); /* and it does not come back by itself */
        assert(gl(&g, &t, 1, true, pan, rim));
    }
}
static void test_alone(void)
{
    alone_t a;
    uint32_t t = 0u - 5000u, touches = 3;
    bool ends = false;
    alone_init(&a, t, touches);
    for (int s = 0; s < 14399; s++) ends |= alone_step(&a, t += 1000, touches, false);
    assert(!ends && alone_step(&a, t + 1000, touches, false));
    assert(!alone_step(&a, t + 1000, ++touches, false));
    for (int s = 0; s < 72 * 3600; s++) ends |= alone_step(&a, t += 1000, touches, true); /* its timer ends it */
    assert(!ends && !alone_step(&a, t + 14399000, touches, false) && alone_step(&a, t + 14400000, touches, false));
}
static void test_lock(void)
{
    const uint32_t hold[] = {100, 2900, 3100, 4900, 5100, 60000};
    for (unsigned k = 0; k < 6; k++) {
        lock_t l = {0};
        int change = 0;
        bool shown = false;
        for (uint32_t t = 0; t < 70000; t += 10) {
            const lock_event_t e = lock_step(&l, t, t >= 1000 && t < 1000 + hold[k]);
            change += e == LOCK_CHANGE;
            shown |= e == LOCK_LET_GO;
            if (e == LOCK_CHANGE) assert(t == 1000 + hold[k]);
        }
        assert(change == (k == 2 || k == 3) && shown == (k >= 2));
    }
}
static void test_fahrenheit(void)
{
    cook_settings_t s = {.target_c = 107, .timer_min = 5, .speed = 10};
    char t[32];
    assert(cook_shown(100, true) == 212 && cook_shown(100, false) == 100 && cook_shown(-10, true) == 14);
    cook_cut_text(&s, true, t, sizeof t);
    assert(!strcmp(t, "STOPPED: WAS 225 F") && strlen(t) <= 21);
    cook_max_text(100, false, t, sizeof t);
    assert(!strcmp(t, "SLOW SENSOR: MAX 100C") && strlen(t) <= 21);
    cook_max_text(100, true, t, sizeof t);
    assert(!strcmp(t, "SLOW SENSOR: MAX 212F") && strlen(t) <= 21);
    int most = 0; /* every whole degree F can be set to within 1 */
    for (int f = 100; f <= 450; f++) {
        int best = 99;
        for (int c = 30; c <= 240; c++) { const int d = abs(cook_shown((float)c, true) - f); if (d < best) best = d; }
        if (best > most) most = best;
    }
    assert(most == 1);
}
int main(void) { test_chime(); test_arrival(); test_cut(); test_glass(); test_alone(); test_lock(); test_fahrenheit(); puts("cook notes: ok"); return 0; }
