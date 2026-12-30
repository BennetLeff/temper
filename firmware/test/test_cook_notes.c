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
static ask_event_t al(alone_t *a, uint32_t *t, int s, bool timer, int *beeps) /* the last answer */
{
    ask_event_t e = ASK_NO;
    while (s-- > 0) *beeps += (e = alone_step(a, *t += 1000u, false, timer)) == ASK_BEEP;
    return e;
}
static void test_alone(void)
{
    alone_t a;
    uint32_t t = 0u - 5000u;
    int beeps = 0;
    alone_init(&a, t);
    assert(al(&a, &t, 13799, false, &beeps) == ASK_NO && al(&a, &t, 1, false, &beeps) == ASK_BEEP);
    (void)al(&a, &t, 2, false, &beeps);
    assert(beeps == 3 && al(&a, &t, 57, false, &beeps) == ASK_WAITING && beeps == 3); /* three at the start, */
    for (int k = 1; k <= 8; k++) assert(al(&a, &t, 1, false, &beeps) == ASK_BEEP && beeps == 3 + k && al(&a, &t, k < 8 ? 59 : 14, false, &beeps) == ASK_WAITING); /* one a minute, */
    for (int k = 1; k <= 7; k++) assert(al(&a, &t, 1, false, &beeps) == ASK_BEEP && beeps == 11 + k && al(&a, &t, 14, false, &beeps) == ASK_WAITING); /* every 15 s, */
    assert(beeps == 18 && al(&a, &t, 1, false, &beeps) == ASK_END); /* and 4 h */
    alone_init(&a, t);
    beeps = 0;
    (void)al(&a, &t, 13798, false, &beeps);
    assert(alone_step(&a, t, true, false) == ASK_NO && al(&a, &t, 2, false, &beeps) == ASK_BEEP); /* before it asks, no answer */
    (void)al(&a, &t, 500, false, &beeps);
    assert(alone_step(&a, t, true, false) == ASK_NO); /* counted from when BACK went down at the latest: never later than a touch did */
    beeps = 0;
    assert(al(&a, &t, 13798, false, &beeps) == ASK_NO && al(&a, &t, 1, false, &beeps) == ASK_BEEP && al(&a, &t, 599, false, &beeps) != ASK_END);
    assert(al(&a, &t, 1, false, &beeps) == ASK_END && beeps == 18);
    beeps = 0;
    assert(al(&a, &t, 72 * 3600, true, &beeps) == ASK_NO && beeps == 0); /* its timer ends it */
    assert(al(&a, &t, 13799, false, &beeps) == ASK_NO && al(&a, &t, 601, false, &beeps) == ASK_END);
    alone_init(&a, t); /* nobody looked for 5 h */
    assert(alone_step(&a, t + 5u * 3600000u, false, false) == ASK_END);
}

/* Against the rule it takes the place of (any touch counted), on random cooks: it never ends the heat later. */
static uint32_t rnd(uint32_t *s) { *s = *s * 1664525u + 1013904223u; return *s >> 8; }
static void test_never_later(void)
{
    int sooner = 0, same = 0, answered = 0;
    for (uint32_t seed = 1; seed <= 600u; seed++) {
        uint32_t r = seed * 7919u, t = rnd(&r) * 256u, was = t; /* was: its last touch, or its timer */
        const uint32_t mean_s = 20u + rnd(&r) % 7200u;
        const bool human = seed % 2u;
        alone_t a;
        click_t c = {0};
        alone_init(&a, t);
        bool timer = false, down = false, new_end = false, old_end = false, asks = false;
        int hold = 0, clicks = 0, wait = 0;
        for (long i = 0; i < 10 * 36000L && !old_end; i++) { /* 0.1 s; up to 10 h */
            t += 100u;
            const bool before = down;
            if (hold > 0) hold--;
            else if (down) { down = false; hold = 4; clicks--; }
            else if (clicks > 0) { down = true; hold = 1; }
            else if (wait > 0 && --wait == 0) clicks = 1;
            else if (asks && human && rnd(&r) % 3000u == 0u) wait = 6; /* the knob now, BACK in 0.6 s */
            else if (rnd(&r) % (mean_s * 10u) == 0u) { clicks = 1 + (int)(rnd(&r) % 3u); }
            const bool knob = wait == 6 || rnd(&r) % (mean_s * 10u) == 0u;
            if (rnd(&r) % 72000u == 0u) { timer = !timer; was = t; } /* set at the panel */
            if ((down && !before) || knob || timer) was = t;
            const bool person = click_step(&c, t, down, knob, asks) == CLICK_PERSON;
            const ask_event_t e = alone_step(&a, t, person, timer);
            answered += asks && person;
            asks = e == ASK_BEEP || e == ASK_WAITING;
            new_end = new_end || e == ASK_END;
            old_end = (uint32_t)(t - was) >= COOK_ALONE_MS;
            assert(!old_end || new_end);
            if (new_end) break;
        }
        sooner += new_end && !old_end;
        same += new_end && old_end;
    }
    printf("4 h without a timer, 600 random cooks of up to 10 h: ended sooner than by any touch %d, at the same time %d, later 0; questions answered %d\n", sooner, same, answered);
    assert(sooner > 40 && answered > 60);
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
int main(void) { test_chime(); test_arrival(); test_cut(); test_glass(); test_alone(); test_never_later(); test_lock(); test_fahrenheit(); puts("cook notes: ok"); return 0; }
