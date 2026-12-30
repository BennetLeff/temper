/* cook_ask.h: what counts as a sure sign of a person, and the question over 230 C. Wet buttons go through the panel's own debouncing. */
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "../components/control/cook_ask.h"
#include "platform_logic.h"
#include "../main/platform/ui_board_map.h"

/* ---- the knob, then BACK ---- */
static click_t c;
static uint32_t t;
static bool asks;
static int taken;
static int level(bool down, uint32_t ms) /* every 10 ms; how often it was the answer */
{
    int n = 0;
    for (; ms >= 10u; ms -= 10u) {
        const click_event_t e = click_step(&c, t += 10u, down, false, asks);
        assert(e != CLICK_TAKEN);
        n += e == CLICK_PERSON;
    }
    return n;
}
static void knob(void)
{
    const click_event_t e = click_step(&c, t += 10u, c.down, true, asks);
    assert(e != CLICK_PERSON);
    taken += e == CLICK_TAKEN;
}
static void begin_click(uint32_t from)
{
    c = (click_t){0};
    t = from;
    taken = 0;
    asks = false;
    (void)level(false, 5000u);
    asks = true;
    (void)level(false, 100u);
}
static int answer(uint32_t wait, uint32_t held) /* one click of the knob, BACK after wait, for held */
{
    knob();
    return level(false, wait) + level(true, held) + level(false, 300u);
}
static void test_clicks(void)
{
    static const uint32_t T[] = {0u, 0xFFFFFFFFu - 6000u}; /* the clock runs over in the second */
    for (int i = 0; i < 2; i++) {
        begin_click(T[i]); assert(answer(400u, 200u) == 1 && taken == 1);
        begin_click(T[i]); assert(answer(7900u, 1400u) == 1);
        begin_click(T[i]); assert(answer(8200u, 200u) == 0);  /* too late, */
        begin_click(T[i]); assert(answer(100u, 200u) == 0);   /* at once: no hand is so quick */
        begin_click(T[i]); assert(answer(400u, 1700u) == 0);  /* held */
    }
    /* BACK alone, once or twice, and the knob alone: no answer */
    begin_click(0u);
    assert(level(true, 200u) + level(false, 400u) + level(true, 200u) + level(false, 5000u) == 0 && !c.first);
    begin_click(0u);
    knob();
    assert(c.first && level(false, 20000u) == 0 && !c.first);
    /* it counts when BACK is let go, once */
    begin_click(0u);
    knob();
    assert(level(false, 400u) + level(true, 200u) == 0 && level(false, 300u) == 1 && level(true, 200u) + level(false, 300u) == 0);
    /* BACK needs its rest before the knob; until then the knob sets, and the click after it does */
    begin_click(0u);
    assert(level(true, 200u) + level(false, 1000u) == 0);
    knob();
    assert(taken == 0 && !c.first && level(false, 1100u) == 0);
    knob();
    assert(taken == 1 && c.first && level(false, 400u) + level(true, 200u) + level(false, 300u) == 1);
    /* a hand that turns on: the first click is taken, the others set, and BACK still answers */
    begin_click(0u);
    for (int i = 0; i < 6; i++) { knob(); assert(level(false, i % 2 ? 200u : 1500u) == 0); }
    assert(taken == 1 && level(true, 200u) + level(false, 300u) == 1);
    /* a knob that turns and turns is a cloth */
    begin_click(0u);
    for (int i = 0; i < 60; i++) { knob(); assert(level(false, 100u) == 0); }
    assert(!c.first && level(false, 300u) + level(true, 200u) + level(false, 300u) == 0);
    /* with BACK down the knob is only a knob */
    begin_click(0u);
    (void)level(true, 5000u);
    knob();
    assert(taken == 0 && !c.first);
}
static void test_before_it_asks(void) /* nothing done before counts, not even half of it */
{
    begin_click(0u);
    asks = false;
    assert(answer(400u, 200u) == 0 && taken == 0);
    knob();
    assert(level(false, 300u) == 0);
    asks = true; /* the knob was turned just before */
    assert(!c.first && level(false, 100u) + level(true, 200u) + level(false, 300u) == 0);
    begin_click(0u);
    asks = false;
    (void)(level(false, 3000u) + level(true, 200u));
    asks = true; /* it comes with BACK down */
    assert(level(true, 100u) + level(false, 300u) == 0);
    /* a wet BACK before it asks is no stray */
    asks = false;
    for (int i = 0; i < 5; i++) (void)(level(true, 100u) + level(false, 5000u));
    asks = true;
    assert(level(false, 100u) == 0 && !click_wet(&c) && answer(400u, 200u) == 1);
}
static void test_a_wet_back(void)
{
    begin_click(0u);
    (void)level(false, 4000u);
    assert(level(true, 100u) + level(false, 4000u) == 0 && !click_wet(&c));
    assert(level(true, 100u) + level(false, 4000u) == 0 && click_wet(&c)); /* twice by itself */
    assert(answer(400u, 200u) == 0 && taken == 0); /* not believed, and the knob only sets */
    /* and over a lifted pan: nobody looked for some seconds */
    t += 5000u;
    assert(level(false, 3000u) == 0 && click_wet(&c));
    assert(level(false, 125000u) == 0 && !click_wet(&c) && answer(400u, 200u) == 1); /* one is forgotten in 2 minutes */
    /* closings in quick succession are one */
    begin_click(0u);
    (void)level(false, 4000u);
    for (int i = 0; i < 6; i++) (void)(level(true, 100u) + level(false, 500u));
    assert(!click_wet(&c));
    /* but a BACK that goes on closing every second is wet, and the knob sets beside it from the first click on */
    begin_click(0u);
    (void)level(false, 4000u);
    taken = 0;
    for (int i = 0; i < 8; i++) { (void)(level(true, 100u) + level(false, 500u)); knob(); (void)level(false, 400u); }
    assert(click_wet(&c) && taken == 0);
    /* nobody looked for some seconds after the knob: from the start */
    begin_click(0u);
    knob();
    t += 2000u;
    assert(level(false, 100u) + level(true, 200u) + level(false, 300u) == 0);
}

/* ---- the question ---- */
static ask_t a;
static uint32_t now, beeps;
static ask_event_t run(uint32_t s, float target) /* the last answer */
{
    ask_event_t e = ASK_NO;
    for (; s > 0u; s--) {
        e = ask_step(&a, now += 1000u, false, target);
        beeps += e == ASK_BEEP;
    }
    return e;
}
static void begin(uint32_t from)
{
    a = (ask_t){0};
    now = from;
    beeps = 0u;
    (void)run(1u, 240.0f);
}
static void test_question(void)
{
    static const uint32_t T[] = {0u, 0xFFFFFFFFu - 900000u};
    for (int i = 0; i < 2; i++) {
        begin(T[i]);
        assert(run(1799u, 240.0f) == ASK_NO && run(1u, 240.0f) == ASK_BEEP && run(1u, 240.0f) == ASK_WAITING);
        assert(run(118u, 240.0f) != ASK_END && beeps == 40u && run(1u, 240.0f) == ASK_END);
        begin(T[i]);
        (void)run(1700u, 240.0f);
        assert(ask_step(&a, now += 1000u, true, 240.0f) == ASK_NO && run(98u, 240.0f) == ASK_NO && run(1u, 240.0f) == ASK_BEEP); /* before it asks: nothing */
        (void)run(100u, 240.0f);
        assert(ask_step(&a, now += 1000u, true, 240.0f) == ASK_NO && run(1798u, 240.0f) == ASK_NO && run(1u, 240.0f) == ASK_BEEP); /* an answer */
        assert(run(1u, 230.0f) == ASK_NO); /* 230 is not over 230: the question goes, */
        assert(run(3600u, 230.0f) == ASK_NO && run(118u, 240.0f) != ASK_END && run(2u, 240.0f) == ASK_END); /* and comes back where it was */
    }
    begin(0u); /* 231 to 230 and back every 20 minutes, a knob that somebody brushes against */
    uint32_t s = 0u;
    while (s < 6u * 3600u && run(1u, s / 1200u % 2u ? 230.0f : 231.0f) != ASK_END) s++;
    printf("setting moved between 231 and 230 every 20 min: heat ends after %u min\n", s / 60u);
    assert(s / 60u >= 51u && s / 60u <= 53u); /* 20 over, 20 not, 12 over */
    begin(0u);
    now += 3600000u; /* the pan was off for an hour */
    assert(run(1798u, 240.0f) == ASK_NO && run(3u, 240.0f) != ASK_NO);
}

/* ---- nobody there, and something touches the controls: 4 h at 240 C ---- */
static uint32_t seed;
static float u(void) { seed = seed * 1664525u + 1013904223u; return (float)(seed >> 8) / 16777216.0f; }
static uint32_t ex(uint32_t mean) { return (uint32_t)(-logf(1.0f - 0.9999f * u()) * (float)mean); }
/* every_ms: BACK closes for down_ms, evenly or at random with that mean between; knob_ms: the knob moves by itself, at random. Minutes until the heat
 * ends, 0: not in 4 h. As in the program, it asks from the next pass on. */
static unsigned wet(uint32_t every_ms, uint32_t down_ms, bool at_random, uint32_t knob_ms, unsigned *answered)
{
    platform_debounce_t d;
    platform_debounce_init(&d);
    c = (click_t){0};
    a = (ask_t){0};
    asks = false;
    uint32_t next = every_ms, turn = knob_ms ? ex(knob_ms) : 0xFFFFFFFFu;
    for (uint32_t ms = 1u; ms <= 4u * 3600000u; ms++) {
        const bool down = ms > next && ms <= next + down_ms;
        if (ms > next + down_ms) next += down_ms + (at_random ? ex(every_ms) : every_ms - down_ms);
        const uint8_t in = platform_debounce_step(&d, down ? 0xFEu : 0xFFu, UI_DEBOUNCE_POLLS);
        if (ms % 10u) continue;
        const bool turned = ms >= turn;
        if (turned) turn = ms + ex(knob_ms);
        const bool person = click_step(&c, ms, !(in & 1u), turned, asks) == CLICK_PERSON;
        *answered += person;
        const ask_event_t e = ask_step(&a, ms, person, 240.0f);
        if (e == ASK_END) return ms / 60000u;
        asks = e != ASK_NO;
    }
    return 0u;
}
static void test_wet(void)
{
    static const uint32_t MEAN[] = {1000u, 2500u, 5000u, 10000u, 20000u, 60000u, 300000u, 1200000u};
    static const uint32_t DOWN[] = {20u, 100u, 400u, 900u};
    unsigned n = 0u;
    for (int i = 0; i < 8; i++) for (uint32_t k = 0; k < 24u; k++) {
        seed = 1u + 7919u * k;
        assert(wet(MEAN[i], DOWN[k % 4u], k >= 4u, 0u, &n) == 32u && n == 0u);
    }
    assert(wet(3600000u, 3600000u, false, 0u, &n) == 32u && wet(3600000u * 5u, 20u, false, 5000u, &n) == 32u && n == 0u); /* it lies in water; only the knob */
    printf("BACK wet, evenly or at random, every 1 s to 20 min, or the knob alone: heat ends after 32 min each time\n");
    static const uint32_t KNOB[] = {600000u, 60000u, 10000u, 3000u};
    for (int j = 0; j < 4; j++) {
        unsigned none = 0u, late = 0u, all = 0u;
        for (int i = 1; i < 6; i++) for (uint32_t k = 0; k < 20u; k++) {
            seed = 1u + 7919u * k;
            n = 0u;
            const unsigned m = wet(MEAN[i], DOWN[k % 4u], true, KNOB[j], &n);
            none += m == 0u;
            late += n > 0u;
            all++;
        }
        printf("and the knob moving by itself, every %3u s in the mean: of %u, taken for a person %2u, not ended in 4 h %u\n", KNOB[j] / 1000u, all, late, none);
        assert(j > 1 || none == 0u); /* not kept out for certain, and nothing here says so */
    }
}

int main(void)
{
    test_clicks();
    test_before_it_asks();
    test_a_wet_back();
    test_question();
    test_wet();
    puts("cook ask: ok");
}
