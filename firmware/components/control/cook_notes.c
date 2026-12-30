/* See cook_notes.h. */
#include "cook_notes.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

void chime_start(chime_t *c, uint32_t now_ms, uint32_t touches)
{
    *c = (chime_t){.on = true, .since_ms = now_ms, .next_ms = now_ms, .touches = touches};
}

bool chime_step(chime_t *c, uint32_t now_ms, uint32_t touches)
{
    if (!c->on) return false;
    if (touches != c->touches || (uint32_t)(now_ms - c->since_ms) >= CHIME_FOR_MS) {
        c->on = false;
        return false;
    }
    if ((int32_t)(now_ms - c->next_ms) < 0) return false;
    c->next_ms = now_ms + CHIME_EVERY_MS;
    return true;
}

void arrival_init(arrival_t *a) { *a = (arrival_t){.target_c = NAN}; }

bool arrival_step(arrival_t *a, float target_c, float near_c, float reading_c)
{
    if (target_c > a->target_c) a->said = reading_c >= target_c - near_c; /* turned up, and still as hot as that: nothing to wait for */
    a->target_c = target_c;
    if (a->said || !(reading_c >= target_c - near_c)) return false;
    a->said = true;
    return true;
}

/* Bits 0-31: the settings as a memory keeps them; 32-50: seconds left; 60-63: 1010. */
#define CUT_TAG 10u
uint64_t cook_cut_pack(const cook_settings_t *s, uint32_t left_ms)
{
    const uint32_t sec = left_ms / 1000u + (left_ms % 1000u != 0u);
    return (uint64_t)cook_memory_pack(s) | (uint64_t)(sec & 0x7FFFFu) << 32 | (uint64_t)CUT_TAG << 60;
}

bool cook_cut_unpack(uint64_t w, cook_settings_t *s, uint32_t *left_ms)
{
    const uint32_t sec = (uint32_t)(w >> 32) & 0x7FFFFu;
    *left_ms = sec * 1000u;
    return w >> 60 == CUT_TAG && cook_memory_unpack((uint32_t)w, s) && sec <= COOK_TIMER_MAX_MIN * 60u;
}

void cook_cut_text(const cook_settings_t *s, bool f, char *out, size_t n)
{
    (void)snprintf(out, n, "STOPPED: WAS %d %c", cook_shown(s->target_c, f), f ? 'F' : 'C');
}
void cook_cut_left_text(uint32_t left_ms, char *out, size_t n)
{
    const unsigned min = (left_ms + 59999u) / 60000u;
    if (min > 0u) (void)snprintf(out, n, "TIMER: %u:%02u LEFT", min / 60u % 100u, min % 60u);
    else if (n > 0u) out[0] = '\0';
}
void cook_max_text(float max_c, bool f, char *out, size_t n)
{
    (void)snprintf(out, n, "SLOW SENSOR: MAX %d%c", cook_shown(max_c, f), f ? 'F' : 'C');
}

void glass_init(glass_t *g) { memset(g, 0, sizeof *g); }

bool glass_step(glass_t *g, uint32_t now_ms, bool heating, float pan_c, float rim_c)
{
    const bool read = isfinite(pan_c) && (isfinite(rim_c) || pan_c < GLASS_COLD_C);
    const bool warm = heating || pan_c >= GLASS_COOL_C || rim_c >= GLASS_COOL_C;
    if (!g->begun) {
        g->begun = true;
        g->heat_ms = g->warm_ms = now_ms;
        g->hot = true;
    }
    if (warm) {
        g->hot = true;
        g->heat_ms = g->warm_ms = now_ms;
    } else if (read) {
        if ((uint32_t)(now_ms - g->warm_ms) >= GLASS_HOLD_MS) g->hot = false;
    } else {
        g->warm_ms = now_ms; /* unread time is no proof */
        if (g->hot && (uint32_t)(now_ms - g->heat_ms) >= GLASS_BLIND_MS) g->hot = false;
    }
    return g->hot;
}

void alone_init(alone_t *a, uint32_t now_ms) { *a = (alone_t){.since_ms = now_ms}; }

/* How many beeps are due so long after the question came. */
static uint32_t alone_beeps(uint32_t ms)
{
    if (ms < 3000u) return ms / 1000u + 1u;
    if (ms < COOK_ALONE_ASK_MS - 120000u) return 3u + ms / 60000u;
    return 3u + (COOK_ALONE_ASK_MS - 120000u) / 60000u + (ms - (COOK_ALONE_ASK_MS - 120000u)) / 15000u;
}

ask_event_t alone_step(alone_t *a, uint32_t now_ms, bool person, bool timer_ends_it)
{
    const uint32_t asks_at = COOK_ALONE_MS - COOK_ALONE_ASK_MS;
    if (timer_ends_it) alone_init(a, now_ms);
    if (person && (uint32_t)(now_ms - a->since_ms) >= asks_at) alone_init(a, now_ms - CLICK_DOWN_MS); /* from when BACK went down */
    const uint32_t gone = now_ms - a->since_ms;
    if (gone < asks_at) return ASK_NO;
    if (gone >= COOK_ALONE_MS) return ASK_END;
    const uint32_t due = alone_beeps(gone - asks_at);
    if (due <= a->beeps) return ASK_WAITING;
    a->beeps = (uint8_t)due;
    return ASK_BEEP;
}

lock_event_t lock_step(lock_t *l, uint32_t now_ms, bool back)
{
    const uint32_t held = l->down ? now_ms - l->since_ms : 0u;
    const bool right = held >= LOCK_HOLD_MS && held < LOCK_JAM_MS;
    if (!back || !l->down) *l = (lock_t){back, now_ms};
    return !right ? LOCK_NONE : back ? LOCK_LET_GO : LOCK_CHANGE;
}
