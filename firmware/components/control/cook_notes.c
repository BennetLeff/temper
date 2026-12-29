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

void cook_cut_text(const cook_settings_t *s, uint32_t left_ms, char *out, size_t n)
{
    const unsigned min = (left_ms + 59999u) / 60000u;
    if (n == 0u) return;
    if (min == 0u) (void)snprintf(out, n, "CUT OFF AT %dC", (int)lroundf(s->target_c));
    else (void)snprintf(out, n, "CUT OFF %dC %u:%02u", (int)lroundf(s->target_c), min / 60u % 100u, min % 60u);
}
