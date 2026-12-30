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

/* Bits: 0-8 whole degrees, 9-21 minutes, 22-23 ending, 24-27 speed, 28 probe; 29-31 are 101. */
#define MEMORY_TAG 5u
/* With a next step: 0-21 as above, 22-28 ending x 8 + speed - 3, 29 probe, 30-31 are 11. A program from before reads such a slot as empty. */
#define STEP_TAG 3u
uint32_t cook_memory_pack(const cook_settings_t *s)
{
    if (s->end >= COOK_END_M1)
        return (uint32_t)lroundf(s->target_c) | s->timer_min << 9 | ((uint32_t)s->end * 8u + s->speed - COOK_SPEED_MIN) << 22 |
               (s->by_probe ? 1u << 29 : 0u) | STEP_TAG << 30;
    return (uint32_t)lroundf(s->target_c) | s->timer_min << 9 | (uint32_t)s->end << 22 | (uint32_t)s->speed << 24 |
           (s->by_probe ? 1u << 28 : 0u) | MEMORY_TAG << 29;
}

bool cook_memory_unpack(uint32_t w, cook_settings_t *s)
{
    *s = (cook_settings_t){.target_c = (float)(w & 511u), .timer_min = w >> 9 & 8191u, .end = (cook_end_t)(w >> 22 & 3u),
                           .speed = (uint8_t)(w >> 24 & 15u), .by_probe = (w >> 28 & 1u) != 0u};
    const bool step = w >> 30 == STEP_TAG;
    if (step) {
        s->end = (cook_end_t)(w >> 25 & 15u);
        s->speed = (uint8_t)((w >> 22 & 7u) + COOK_SPEED_MIN);
        s->by_probe = (w >> 29 & 1u) != 0u;
        if (s->end < COOK_END_M1 || s->end >= COOK_END_COUNT) return false;
    }
    return (step || w >> 29 == MEMORY_TAG) && s->target_c >= 1.0f && s->target_c <= 300.0f && s->timer_min <= COOK_TIMER_MAX_MIN &&
           s->speed >= COOK_SPEED_MIN && s->speed <= COOK_SPEED_MAX;
}

static void memory_leave(cook_menu_t *m)
{
    m->field = COOK_FIELD_TEMP;
    m->slot = 0u;
    m->kept = 0;
    m->pressing = false;
}

void cook_menu_memory(cook_menu_t *m, const cook_memory_t *mem)
{
    m->mem = mem;
    if (mem == NULL && m->field >= COOK_FIELD_MEMORY) memory_leave(m);
}

/* BACK and the knob while a memory is on the screen. True when a slot's settings were loaded. */
static bool memory_step(cook_menu_t *m, cook_settings_t *s, float min_c, float max_c, uint32_t now_ms, bool back,
                        bool press, bool up, bool down)
{
    uint32_t w;
    if (press) {
        m->pressing = true;
        m->press_ms = now_ms;
    } else if (m->pressing && !back) { /* a tap */
        const bool load = m->slot > 0u && m->full && m->kept == 0, on = m->slot == 0u;
        if (load) {
            *s = m->found;
            s->target_c = fminf(fmaxf(s->target_c, min_c), max_c);
        }
        memory_leave(m);
        if (on) m->field = COOK_FIELD_UNIT; /* no slot chosen: the next setting */
        return load;
    } else if (m->pressing && m->slot > 0u && (uint32_t)(now_ms - m->press_ms) >= COOK_MEMORY_HOLD_MS) {
        m->pressing = false;
        m->kept = m->mem->save(m->slot, cook_memory_pack(s)) ? 1 : -1;
        m->full = m->mem->load(m->slot, &w) && cook_memory_unpack(w, &m->found);
    } else if (up != down && !back) {
        if (up && m->slot < COOK_MEMORY_SLOTS) m->slot++;
        if (down && m->slot > 0u) m->slot--;
        m->kept = 0;
        m->full = m->slot > 0u && m->mem->load(m->slot, &w) && cook_memory_unpack(w, &m->found);
    }
    return false;
}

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

static void change(cook_field_t field, cook_settings_t *s, cook_end_t last, float min_c, float max_c, bool up, int n)
{
    switch (field) {
    case COOK_FIELD_TIMER:
        while (n-- > 0) s->timer_min = timer_next(s->timer_min, up);
        break;
    case COOK_FIELD_END:
        if (up && s->end < last) s->end = (cook_end_t)(s->end + 1);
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
    if (m->showing && (uint32_t)(now_ms - m->touched_ms) > COOK_MENU_SHOW_MS && !m->pressing) {
        m->showing = false;
        if (m->field == COOK_FIELD_MEMORY) memory_leave(m);
    }
    const bool press = back && !m->back_was;
    m->back_was = back;
    if (m->showing && m->field == COOK_FIELD_MEMORY) {
        if (press || up || down || m->pressing) m->touched_ms = now_ms;
        return memory_step(m, s, min_c, max_c, now_ms, back, press, up, down);
    }
    if (press || up || down) {
        if (!m->showing) m->field = COOK_FIELD_TEMP;
        else if (press) m->field = (cook_field_t)((m->field + 1) % (m->mem == NULL ? COOK_FIELD_MEMORY : m->wall ? COOK_FIELD_COUNT : COOK_FIELD_WALL));
        m->showing = true;
        m->touched_ms = now_ms;
    }
    if (press || up == down) return false;
    if (m->field == COOK_FIELD_UNIT || m->field == COOK_FIELD_WALL) { /* up F, down C; up more current, down less */
        const uint32_t at = m->prefs & COOK_PREF_WALL, one = 1u << COOK_PREF_WALL_POS;
        const uint32_t p = m->field == COOK_FIELD_UNIT ? (up ? m->prefs | COOK_PREF_F : m->prefs & ~COOK_PREF_F)
                         : up ? m->prefs - (at > 0u ? one : 0u) : m->prefs + (at < COOK_PREF_WALL ? one : 0u);
        if (p != m->prefs) m->mem->prefs_save(p);
        m->prefs = p;
        return false;
    }
    const bool fast = m->stepped && (uint32_t)(now_ms - m->step_ms) <= COOK_FAST_STEP_MS;
    m->stepped = true;
    m->step_ms = now_ms;
    const cook_settings_t was = *s;
    change(m->field, s, m->steps != NULL ? COOK_END_M5 : COOK_END_REPEAT, min_c, max_c, up, fast ? 5 : 1);
    return was.target_c != s->target_c || was.timer_min != s->timer_min || was.end != s->end || was.speed != s->speed ||
           was.by_probe != s->by_probe;
}

void cook_menu_steps(cook_menu_t *m, const uint32_t *slots) { m->steps = slots; }

bool cook_step_next(const uint32_t *slots, const cook_settings_t *s, float min_c, float max_c, cook_settings_t *next)
{
    if (slots == NULL || s->end < COOK_END_M1 || s->end >= COOK_END_COUNT || !cook_memory_unpack(slots[s->end - COOK_END_M1], next)) return false;
    next->target_c = fminf(fmaxf(next->target_c, min_c), max_c);
    return true;
}

bool cook_step_asks(const cook_settings_t *now, const cook_settings_t *next)
{
    return !(next->target_c <= now->target_c) || next->by_probe != now->by_probe || next->speed > now->speed;
}

cook_chain_t cook_chain(const uint32_t *slots, const cook_settings_t *s, unsigned *gap)
{
    cook_settings_t at = *s;
    uint32_t min = 0u;
    for (unsigned n = 0; n <= COOK_MEMORY_SLOTS; n++) {
        min += at.timer_min;
        if (at.end < COOK_END_M1) return at.end == COOK_END_REPEAT ? COOK_CHAIN_ROUND : min > COOK_TIMER_MAX_MIN ? COOK_CHAIN_LONG : COOK_CHAIN_ENDS;
        *gap = (unsigned)(at.end - COOK_END_M1) + 1u;
        cook_settings_t next;
        if (!cook_step_next(slots, &at, 0.0f, 1000.0f, &next)) return COOK_CHAIN_GAP;
        at = next;
    }
    return COOK_CHAIN_ROUND; /* six steps and still going: a slot came twice */
}

/* " 10 MIN", " 6 H" or " 1H30": with its unit, or 6:00 is read as six minutes. */
static void min_text(uint32_t min, char *out, size_t n)
{
    const unsigned h = (unsigned)(min / 60u) % 100u, m = (unsigned)(min % 60u);
    if (min == 0u) (void)snprintf(out, n, "%s", "");
    else if (h == 0u) (void)snprintf(out, n, " %u MIN", m);
    else if (m == 0u) (void)snprintf(out, n, " %u H", h);
    else (void)snprintf(out, n, " %uH%02u", h, m);
}

static bool waits(const cook_settings_t *s, const cook_settings_t *next) { return s->timer_min == 0u || cook_step_asks(s, next); }

bool cook_menu_asks(const cook_menu_t *m, const cook_settings_t *s)
{
    cook_settings_t next;
    return m->showing && m->field == COOK_FIELD_END && cook_step_next(m->steps, s, 0.0f, 1000.0f, &next) && waits(s, &next);
}

void cook_waits_text(const cook_settings_t *s, char *out, size_t n) { (void)snprintf(out, n, "M%u WAITS FOR START", (unsigned)(s->end - COOK_END_M1) + 1u); }

/* THEN M2 43C 6 H, when it goes on by itself; M2 ASKS 95C 10 MIN when it waits for START */
static void step_text(const uint32_t *slots, const cook_settings_t *s, bool f, char *out, size_t n)
{
    cook_settings_t next;
    const unsigned slot = (unsigned)(s->end - COOK_END_M1) + 1u;
    char t[12] = "";
    if (!cook_step_next(slots, s, 0.0f, 1000.0f, &next)) {
        (void)snprintf(out, n, "THEN M%u: EMPTY", slot);
        return;
    }
    min_text(next.timer_min, t, sizeof t);
    (void)snprintf(out, n, waits(s, &next) ? "M%u ASKS %d%c%s%s" : "THEN M%u %d%c%s%s", slot, cook_shown(next.target_c, f), f ? 'F' : 'C', t, next.by_probe ? " P" : "");
}

void cook_menu_text(const cook_menu_t *m, const cook_settings_t *s, char *out, size_t n)
{
    static const char *const end[COOK_END_M1] = {"THEN STOP", "THEN KEEP WARM", "THEN CONTINUE", "THEN REPEAT"};
    const bool f = (m->prefs & COOK_PREF_F) != 0u;
    if (n == 0u) return;
    switch (m->field) {
    case COOK_FIELD_UNIT:
        (void)snprintf(out, n, "SHOW DEGREES %c", f ? 'F' : 'C');
        break;
    case COOK_FIELD_WALL:
        (void)snprintf(out, n, "WALL LIMIT %u A", cook_wall_a(m->prefs));
        break;
    case COOK_FIELD_MEMORY:
        if (m->slot == 0u) (void)snprintf(out, n, "MEMORY: TURN KNOB");
        else if (m->kept != 0) (void)snprintf(out, n, "M%u %s", (unsigned)m->slot, m->kept < 0 ? "NOT SAVED" : s->timer_min > 0u ? "SAVED, TIMER ON" : "SAVED");
        else if (!m->full) (void)snprintf(out, n, "M%u EMPTY: HOLD BACK", (unsigned)m->slot);
        else {
            char t[12] = "";
            min_text(m->found.timer_min, t, sizeof t);
            const int at = snprintf(out, n, "M%u %d%c%s%s", (unsigned)m->slot, cook_shown(m->found.target_c, f), f ? 'F' : 'C', t,
                                    !m->found.by_probe ? "" : m->found.end >= COOK_END_M1 ? " P" : " PROBE");
            if (m->found.end >= COOK_END_M1 && at > 0 && (size_t)at < n)
                (void)snprintf(out + at, n - (size_t)at, ">M%u", (unsigned)(m->found.end - COOK_END_M1 + 1));
        }
        break;
    case COOK_FIELD_TIMER:
        if (s->timer_min == 0u) (void)snprintf(out, n, "TIMER OFF");
        else if (s->timer_min < 60u) (void)snprintf(out, n, "TIMER %u MIN", (unsigned)s->timer_min);
        else (void)snprintf(out, n, "TIMER %u H %u MIN", (unsigned)(s->timer_min / 60u), (unsigned)(s->timer_min % 60u));
        break;
    case COOK_FIELD_END:
        if (s->end >= COOK_END_M1) step_text(m->steps, s, f, out, n);
        else (void)snprintf(out, n, "%s", end[s->end]);
        break;
    case COOK_FIELD_SPEED:
        (void)snprintf(out, n, "SPEED %u OF 10", (unsigned)s->speed);
        break;
    case COOK_FIELD_PROBE:
        (void)snprintf(out, n, "CONTROL: %s", s->by_probe ? "PROBE" : "PAN");
        break;
    default:
        (void)snprintf(out, n, "SET %d %c", cook_shown(s->target_c, f), f ? 'F' : 'C');
        break;
    }
}

unsigned cook_wall_a(uint32_t prefs)
{
    static const uint8_t a[4] = {15u, 12u, 10u, 8u};
    return a[(prefs & COOK_PREF_WALL) >> COOK_PREF_WALL_POS];
}
/* What the board's model gives at 120 V: 1203, 987 and 765 W (test_wall_limit.c). The board holds the amps themselves. */
float cook_wall_w(uint32_t prefs) { return prefs & COOK_PREF_WALL ? ((float)cook_wall_a(prefs) - 1.0f) * 110.0f : INFINITY; }

int cook_shown(float c, bool f) { return (int)lroundf(f ? c * 1.8f + 32.0f : c); }

static void hms(uint32_t ms, unsigned t[3])
{
    const uint32_t sec = ms / 1000u + (ms % 1000u != 0u);
    t[0] = (unsigned)(sec / 3600u);
    t[1] = (unsigned)(sec / 60u % 60u);
    t[2] = (unsigned)(sec % 60u);
}
void cook_time_text(uint32_t ms, char *out, size_t n)
{
    unsigned t[3];
    hms(ms, t);
    if (n) (void)snprintf(out, n, "%u:%02u:%02u LEFT", t[0], t[1], t[2]);
}

void cook_up_text(uint32_t ms, char *out, size_t n)
{
    unsigned t[3];
    hms(ms / 1000u * 1000u, t);
    (void)snprintf(out, n, "%u:%02u:%02u COOKING", t[0], t[1], t[2]);
}

void cook_then_text(uint32_t ms, float c, bool f, char *out, size_t n)
{
    unsigned t[3];
    hms(ms, t);
    (void)snprintf(out, n, "%u:%02u:%02u THEN %d %c", t[0], t[1], t[2], cook_shown(c, f), f ? 'F' : 'C');
}
void cook_ask_text(float c, bool f, char *out, size_t n) { (void)snprintf(out, n, "PRESS START FOR %d %c", cook_shown(c, f), f ? 'F' : 'C'); }
void cook_low_text(float c, bool f, char *out, size_t n) { (void)snprintf(out, n, "KEEP WARM %d %c", cook_shown(c, f), f ? 'F' : 'C'); }
void cook_going_text(bool up, float c, bool f, char *out, size_t n)
{
    (void)snprintf(out, n, "%s TO %d %c", up ? "HEATING" : "COOLING", cook_shown(c, f), f ? 'F' : 'C');
}
