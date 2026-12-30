/* Is anybody there? Two questions with one answer. Over 230 C for 30 minutes since the START or the last answer: beeps and asks. Without an answer in
 * 2 minutes the heat ends. With a timer, too: a timer says how long, not that somebody looks. The Control Freak asks after 30 minutes over 246 C.
 * And without a timer, 10 minutes before the 4 h are over (alone_step(), cook_notes.h).
 *
 * The answer is one click of the knob, then BACK, and nothing else: water closes a button but does not turn a magnet, a cloth turns the knob but does
 * not press and let go. Not for certain: a knob that keeps moving beside a wet BACK can do it (test/test_cook_ask.c prints how often). An extra, not a
 * protection to count on. That click sets nothing; the next ones within 8 s do, so the heat can still be turned down.
 *
 * Pure, and small enough to stand here whole. Test: test/test_cook_ask.c. */
#ifndef COOK_ASK_H
#define COOK_ASK_H
#include <stdbool.h>
#include <stdint.h>

#define CLICK_REST_MS   2000u   /* BACK up for so long before the knob turns, */
#define CLICK_LEAST_MS  200u    /* pressed so long after its last step at least, */
#define CLICK_GAP_MS    8000u   /* no later than this, */
#define CLICK_DOWN_MS   1500u   /* and let go within this */
#define CLICK_TURN_MS   1000u   /* steps closer than this are one turn, */
#define CLICK_TURNS_MS  5000u   /* and a turn that goes on for so long is a cloth */
#define CLICK_STRAY     2u      /* so many times BACK closed by itself while it asked: wet, until one is forgotten, */
#define CLICK_FORGET_MS 120000u /* one every so long */
#define CLICK_ALONE_MS  3000u   /* closings nearer to the last one counted count with it */
#define CLICK_SEEN_MS   1000u   /* nobody looked for so long: from the start again */
/* all 0: begins. first: the knob was turned, now BACK. asked: it asked in the last pass, too */
typedef struct { bool on, asked, down, good, first; uint8_t stray; uint32_t edge_ms, stray_ms, knob_ms, turn_ms, seen_ms, forget_ms; } click_t;
typedef enum { CLICK_NONE = 0, CLICK_TAKEN, CLICK_PERSON } click_event_t; /* TAKEN: this click of the knob is half the answer and sets nothing. PERSON: the answer */

static inline bool click_wet(const click_t *c) { return c->stray >= CLICK_STRAY; }

/* Every pass. down: BACK's level; turned: a step of the knob; asks: the panel asks for it now. Before that nothing counts, only BACK's rest. */
static inline click_event_t click_step(click_t *c, uint32_t now_ms, bool down, bool turned, bool asks)
{
    if (!c->on || (uint32_t)(now_ms - c->seen_ms) > CLICK_SEEN_MS)
        *c = (click_t){.on = true, .down = down, .asked = c->asked, .stray = c->stray, .edge_ms = now_ms, .stray_ms = now_ms - CLICK_ALONE_MS - 1u, .knob_ms = now_ms - CLICK_TURN_MS, .forget_ms = now_ms};
    c->seen_ms = now_ms;
    if (!asks || !c->asked) {
        c->first = c->good = false;
        c->stray = 0u;
        c->forget_ms = now_ms;
    }
    c->asked = asks;
    if (c->stray > 0u && (uint32_t)(now_ms - c->forget_ms) >= CLICK_FORGET_MS) {
        c->forget_ms = now_ms;
        c->stray--;
    }
    click_event_t e = CLICK_NONE;
    if (turned) {
        if ((uint32_t)(now_ms - c->knob_ms) >= CLICK_TURN_MS) {
            c->turn_ms = now_ms;
            if (asks && !down && !click_wet(c)) {
                const bool rested = (uint32_t)(now_ms - c->edge_ms) >= CLICK_REST_MS;
                if (!c->first && rested) e = CLICK_TAKEN; /* beside a restless BACK it is no half of an answer: it sets */
                c->first = rested;
            }
        } else if ((uint32_t)(now_ms - c->turn_ms) > CLICK_TURNS_MS) c->first = false;
        c->knob_ms = now_ms;
    }
    if ((uint32_t)(now_ms - c->knob_ms) > CLICK_GAP_MS) c->first = false;
    if (down == c->down) return e;
    const uint32_t for_ms = now_ms - c->edge_ms;
    c->down = down;
    c->edge_ms = now_ms;
    if (!down) return c->good && for_ms <= CLICK_DOWN_MS ? CLICK_PERSON : e;
    c->good = c->first && (uint32_t)(now_ms - c->knob_ms) >= CLICK_LEAST_MS;
    c->first = false;
    if (!c->good && (uint32_t)(now_ms - c->stray_ms) > CLICK_ALONE_MS && !click_wet(c)) {
        c->stray_ms = now_ms;
        if (c->stray++ == 0u) c->forget_ms = now_ms;
    }
    return e;
}

#define ASK_OVER_C    230.0f    /* the pan's target, by hand, by probe or by a program */
#define ASK_AFTER_MS  1800000u
#define ASK_ANSWER_MS 120000u
#define ASK_BEEP_MS   3000u

/* over_ms: time over ASK_OVER_C since the START or the last answer. It stands still below that, and is not lost: a knob moved to and fro does not put the question off. */
typedef struct { bool on; uint32_t last_ms, over_ms; } ask_t; /* all 0: a new cook */
typedef enum { ASK_NO = 0, ASK_BEEP, ASK_WAITING, ASK_END } ask_event_t; /* BEEP: asks, and now a beep */

/* Every step while the pan is held (HEATING). person: click_step() said so; before it asks, that counts for nothing. */
static inline ask_event_t ask_step(ask_t *a, uint32_t now_ms, bool person, float target_c)
{
    const uint32_t dt = a->on ? now_ms - a->last_ms : 0u;
    a->on = true;
    a->last_ms = now_ms;
    if (person && a->over_ms >= ASK_AFTER_MS && target_c > ASK_OVER_C) a->over_ms = 0u;
    if (!(target_c > ASK_OVER_C)) return ASK_NO;
    const uint32_t was = a->over_ms;
    a->over_ms += dt < 1000u ? dt : 1000u; /* longer: it was not heating in between */
    if (a->over_ms < ASK_AFTER_MS) return ASK_NO;
    if (a->over_ms >= ASK_AFTER_MS + ASK_ANSWER_MS) return ASK_END;
    return was < ASK_AFTER_MS || (a->over_ms - ASK_AFTER_MS) / ASK_BEEP_MS != (was - ASK_AFTER_MS) / ASK_BEEP_MS ? ASK_BEEP : ASK_WAITING;
}
#endif
