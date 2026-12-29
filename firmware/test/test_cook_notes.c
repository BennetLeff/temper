/* cook_notes.c: beeps and the memory of a cook that was cut off. */
#include "../components/control/cook_notes.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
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
    cook_cut_text(&r, left, t, sizeof t);
    assert(!strcmp(t, "CUT OFF 140C 0:23"));
    cook_cut_text(&s, 0, t, sizeof t);
    assert(!strcmp(t, "CUT OFF AT 140C"));
    s.timer_min = COOK_TIMER_MAX_MIN;
    assert(cook_cut_unpack(cook_cut_pack(&s, COOK_TIMER_MAX_MIN * 60000u), &r, &left) && left == COOK_TIMER_MAX_MIN * 60000u);
    cook_cut_text(&r, left, t, sizeof t);
    assert(!strcmp(t, "CUT OFF 140C 72:00") && strlen(t) <= 21);
    assert(!cook_cut_unpack(0, &r, &left) && !cook_cut_unpack(~0ull, &r, &left));
    for (int b = 60; b < 64; b++) assert(!cook_cut_unpack(cook_cut_pack(&s, 1000) ^ 1ull << b, &r, &left));
}
int main(void) { test_chime(); test_arrival(); test_cut(); puts("cook notes: ok"); return 0; }
