/** @file cook_menu.c  See cook_menu.h. */
#include "cook_menu.h"

#include <math.h>
#include <stdio.h>
#include <string.h>

void cook_menu_init(cook_menu_t *m)
{
    memset(m, 0, sizeof *m);
    m->back_was = true; /* a BACK held from before must be let go first */
}

bool cook_menu_showing(const cook_menu_t *m) { return m->showing; }

/* 1 min to an hour, 5 min to six hours, then half hours. */
static uint32_t timer_next(uint32_t t, bool up)
{
    if (up) {
        t += t < 60u ? 1u : t < 360u ? 5u : 30u;
        return t > COOK_TIMER_MAX_MIN ? COOK_TIMER_MAX_MIN : t;
    }
    const uint32_t d = t <= 60u ? 1u : t <= 360u ? 5u : 30u;
    return t > d ? t - d : 0u;
}

static void change(cook_field_t field, cook_settings_t *s, float min_c, float max_c, bool up, int n)
{
    switch (field) {
    case COOK_FIELD_TIMER:
        while (n-- > 0) s->timer_min = timer_next(s->timer_min, up);
        break;
    case COOK_FIELD_END:
        if (up && s->end < COOK_END_REPEAT) s->end = (cook_end_t)(s->end + 1);
        if (!up && s->end > COOK_END_STOP) s->end = (cook_end_t)(s->end - 1);
        break;
    case COOK_FIELD_SPEED:
        if (up && s->speed < COOK_SPEED_MAX) s->speed++;
        if (!up && s->speed > COOK_SPEED_MIN) s->speed--;
        break;
    case COOK_FIELD_PROBE:
        s->by_probe = up;
        break;
    default:
        s->target_c = fminf(fmaxf(roundf(s->target_c) + (float)(up ? n : -n), min_c), max_c);
        break;
    }
}

bool cook_menu_step(cook_menu_t *m, cook_settings_t *s, float min_c, float max_c, uint32_t now_ms, bool back, bool up,
                    bool down)
{
    if (m->showing && (uint32_t)(now_ms - m->touched_ms) > COOK_MENU_SHOW_MS) m->showing = false;
    const bool press = back && !m->back_was;
    m->back_was = back;
    if (press || up || down) {
        if (!m->showing) m->field = COOK_FIELD_TEMP;
        else if (press) m->field = (cook_field_t)((m->field + 1) % COOK_FIELD_COUNT);
        m->showing = true;
        m->touched_ms = now_ms;
    }
    if (press || up == down) return false;
    const bool fast = m->stepped && (uint32_t)(now_ms - m->step_ms) <= COOK_FAST_STEP_MS;
    m->stepped = true;
    m->step_ms = now_ms;
    const cook_settings_t was = *s;
    change(m->field, s, min_c, max_c, up, fast ? 5 : 1);
    return was.target_c != s->target_c || was.timer_min != s->timer_min || was.end != s->end || was.speed != s->speed ||
           was.by_probe != s->by_probe;
}

void cook_menu_text(const cook_menu_t *m, const cook_settings_t *s, char *out, size_t n)
{
    static const char *const end[COOK_END_COUNT] = {"THEN STOP", "THEN KEEP WARM", "THEN CONTINUE", "THEN REPEAT"};
    if (n == 0u) return;
    switch (m->field) {
    case COOK_FIELD_TIMER:
        if (s->timer_min == 0u) (void)snprintf(out, n, "TIMER OFF");
        else if (s->timer_min < 60u) (void)snprintf(out, n, "TIMER %u MIN", (unsigned)s->timer_min);
        else (void)snprintf(out, n, "TIMER %u H %u MIN", (unsigned)(s->timer_min / 60u), (unsigned)(s->timer_min % 60u));
        break;
    case COOK_FIELD_END:
        (void)snprintf(out, n, "%s", end[s->end < COOK_END_COUNT ? s->end : COOK_END_STOP]);
        break;
    case COOK_FIELD_SPEED:
        (void)snprintf(out, n, "SPEED %u OF 10", (unsigned)s->speed);
        break;
    case COOK_FIELD_PROBE:
        (void)snprintf(out, n, "CONTROL: %s", s->by_probe ? "PROBE" : "PAN");
        break;
    default:
        (void)snprintf(out, n, "SET %d C", (int)lroundf(s->target_c));
        break;
    }
}

void cook_time_text(uint32_t ms, char *out, size_t n)
{
    const uint32_t sec = ms / 1000u + (ms % 1000u != 0u);
    if (n) (void)snprintf(out, n, "%u:%02u:%02u LEFT", (unsigned)(sec / 3600u), (unsigned)(sec / 60u % 60u), (unsigned)(sec % 60u));
}
