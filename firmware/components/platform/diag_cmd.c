/* Bench bring-up console, pure part (diag_cmd.h). No ESP-IDF here. */
#include "diag_cmd.h"

#include <stddef.h>
#include <math.h>
#include <string.h>

#define DIAG_TOK_MAX   5u  /* "diag" + at most 2 more; "stage repaired" takes 3; more make the line invalid */
#define DIAG_TOK_CHARS 12u /* longest valid token is "repaired" (8) */

bench_cmd_t bench_parse(const char *line, bool overflow)
{
    if (!line || overflow) return BENCH_NONE;
    if (!strcmp(line, "bench stop")) return BENCH_STOP;
    if (!strcmp(line, "bench qualify CONFIRM")) return BENCH_QUALIFY;
    if (!strcmp(line, "bench count CONFIRM")) return BENCH_COUNT;
    if (!strcmp(line, "bench count night CONFIRM")) return BENCH_COUNT_NIGHT;
    if (!strcmp(line, "bench reset CONFIRM")) return BENCH_RESET;
    if (!strcmp(line, "bench start 200 CONFIRM")) return BENCH_200MS;
    if (!strcmp(line, "bench start 2000 CONFIRM")) return BENCH_2S;
    return BENCH_NONE;
}

bool bench_cooling_update(bench_cooling_t *s, uint32_t now, uint32_t window,
                          bool drive_healthy, bool speed_ok)
{
    if (!drive_healthy) {
        *s = (bench_cooling_t){0};
        return false;
    }
    if (!s->tracking || now - s->last_tick > BENCH_COOLING_MAX_AGE_MS) {
        *s = (bench_cooling_t){.tracking = true, .since = now, .last_tick = now, .window = window};
        return false;
    }
    if (window != s->window) {
        /* The last start must be on or after the first healthy command.
         * Subtract from now so a millisecond counter rollover is harmless. */
        s->proven = window == now && now - s->window <= now - s->since && speed_ok;
        s->window = window;
    }
    s->last_tick = now;
    if (!speed_ok) s->proven = false;
    return s->proven;
}

static bool is_space(char c) { return c == ' ' || c == '\t'; }

/* Splits into at most DIAG_TOK_MAX tokens. A token longer than DIAG_TOK_CHARS - 1 is marked too long
 * (never truncated into a valid word). Returns the token count, DIAG_TOK_MAX + 1 if there are more. */
static unsigned tokenize(const char *s, char tok[DIAG_TOK_MAX][DIAG_TOK_CHARS], bool *too_long)
{
    unsigned n = 0;
    *too_long = false;
    for (;;) {
        while (is_space(*s)) s++;
        if (*s == '\0') return n;
        if (n == DIAG_TOK_MAX) return DIAG_TOK_MAX + 1u;
        size_t len = 0;
        while (*s != '\0' && !is_space(*s)) {
            if (len + 1u < DIAG_TOK_CHARS) tok[n][len] = *s;
            else *too_long = true;
            len++;
            s++;
        }
        tok[n][len < DIAG_TOK_CHARS ? len : DIAG_TOK_CHARS - 1u] = '\0';
        n++;
    }
}

/* Decimal digits only, 0..DIAG_PCT_MAX (leading zeros allowed, no sign, no junk, no overflow). */
static bool parse_pct(const char *t, uint8_t *pct)
{
    unsigned v = 0;
    if (*t == '\0') return false;
    for (; *t; t++) {
        if (*t < '0' || *t > '9') return false;
        v = v * 10u + (unsigned)(*t - '0');
        if (v > DIAG_PCT_MAX) return false;
    }
    *pct = (uint8_t)v;
    return true;
}

diag_cmd_kind_t diag_cmd_parse(const char *line, diag_cmd_t *out)
{
    diag_cmd_t c = {.kind = DIAG_CMD_NONE, .release = false, .pct = 0};
    char tok[DIAG_TOK_MAX][DIAG_TOK_CHARS];
    bool too_long = false;
    unsigned n = line ? tokenize(line, tok, &too_long) : 0u;
    if (n == 0u || strcmp(tok[0], "diag") != 0) goto done; /* a long first token is never "diag" */
    c.kind = DIAG_CMD_INVALID;
    if (too_long || n > (strcmp(tok[1], "stage") == 0 ? 4u : 3u)) goto done;
    if (n == 1u) {
        c.kind = DIAG_CMD_HELP;
    } else if (strcmp(tok[1], "help") == 0) {
        if (n == 2u) c.kind = DIAG_CMD_HELP;
    } else if (strcmp(tok[1], "status") == 0) {
        if (n == 2u) c.kind = DIAG_CMD_STATUS;
    } else if (strcmp(tok[1], "power") == 0) {
        if (n == 2u) c.kind = DIAG_CMD_POWER;
    } else if (strcmp(tok[1], "i2c") == 0) {
        if (n == 2u) c.kind = DIAG_CMD_I2C;
        else if (strcmp(tok[2], "scan") == 0) c.kind = DIAG_CMD_I2C_SCAN;
    } else if (strcmp(tok[1], "ui") == 0) {
        if (n == 2u) c.kind = DIAG_CMD_UI;
        else if (strcmp(tok[2], "test") == 0) c.kind = DIAG_CMD_UI_TEST;
    } else if (strcmp(tok[1], "food") == 0) {
        if (n == 3u && strcmp(tok[2], "ice") == 0) c.kind = DIAG_CMD_FOOD_ICE;
        else if (n == 3u && strcmp(tok[2], "clear") == 0) c.kind = DIAG_CMD_FOOD_CLEAR;
    } else if (strcmp(tok[1], "stage") == 0) {
        if (n == 2u) c.kind = DIAG_CMD_STAGE;
        else if (strcmp(tok[2], "repaired") == 0 && (n == 3u || strcmp(tok[3], "REPLACED") == 0)) {
            c.replaced = n == 4u;
            c.kind = DIAG_CMD_STAGE_REPAIRED;
        }
    } else if (strcmp(tok[1], "blower") == 0 || strcmp(tok[1], "facefan") == 0) {
        diag_cmd_kind_t k = tok[1][0] == 'b' ? DIAG_CMD_BLOWER : DIAG_CMD_FACEFAN;
        if (n != 3u) goto done;
        if (strcmp(tok[2], "auto") == 0) {
            c.release = true;
            c.kind = k;
        } else if (parse_pct(tok[2], &c.pct)) {
            c.kind = k;
        }
    }
done: /* release / pct are only ever set together with DIAG_CMD_BLOWER / DIAG_CMD_FACEFAN */
    if (out) *out = c;
    return c.kind;
}

const char *diag_cmd_usage(void)
{
    return "diag help | status | power | i2c [scan] | ui [test] | food <ice|clear> | blower <0..100|auto> | facefan <0..100|auto>"
           " | stage [repaired [REPLACED]]"
           "  (i2c, ui test, blower, facefan: RUN_EN low and IDLE/FAULT/RUNAWAY_FAULT only; overrides end "
           "after 60 s)";
}

bool diag_cmd_gated(const diag_cmd_t *c)
{
    if (c == NULL) return true;
    switch (c->kind) {
    case DIAG_CMD_I2C:
    case DIAG_CMD_I2C_SCAN:
    case DIAG_CMD_UI_TEST:
    case DIAG_CMD_STAGE_REPAIRED:
        return true;
    case DIAG_CMD_FOOD_ICE: /* they write the flash */
    case DIAG_CMD_FOOD_CLEAR:
        return true;
    case DIAG_CMD_BLOWER:
    case DIAG_CMD_FACEFAN:
        return !c->release;
    case DIAG_CMD_HELP:
    case DIAG_CMD_STATUS:
    case DIAG_CMD_POWER:
    case DIAG_CMD_UI:
    case DIAG_CMD_STAGE:
        return false;
    case DIAG_CMD_NONE:
    case DIAG_CMD_INVALID:
    default:
        return true; /* never run, but never ungated */
    }
}

/* ---------------------------------------------------------------- bench gate */
bool diag_state_non_heating(system_state_t s)
{
    /* An allow-list: a state added later is refused until it is reviewed here. */
    return s == STATE_IDLE || s == STATE_FAULT || s == STATE_RUNAWAY_FAULT;
}

diag_gate_t diag_gate(bool run_en_low, system_state_t s)
{
    if (!run_en_low) return DIAG_GATE_RUN_EN;
    if (!diag_state_non_heating(s)) return DIAG_GATE_STATE;
    return DIAG_GATE_OK;
}

const char *diag_gate_name(diag_gate_t g)
{
    switch (g) {
    case DIAG_GATE_OK: return "ok";
    case DIAG_GATE_RUN_EN: return "refused: RUN_EN not provably low";
    case DIAG_GATE_STATE: return "refused: state not IDLE/FAULT/RUNAWAY_FAULT";
    default: return "refused";
    }
}

/* ---------------------------------------------------------------- override */
bool diag_cooling_allowed(diag_ovr_t *o, system_state_t state, bool demand, bool fault,
                          float sink_c, float coil_c)
{
    if (state == STATE_IDLE && !demand && !fault && isfinite(sink_c) && isfinite(coil_c)) return true;
    diag_ovr_release(o);
    return false;
}

void diag_ovr_init(diag_ovr_t *o)
{
    memset(o, 0, sizeof *o);
}

diag_gate_t diag_ovr_start(diag_ovr_t *o, uint8_t pct, uint32_t limit_ms, uint32_t now_ms, bool run_en_low,
                           system_state_t s)
{
    diag_gate_t g = diag_gate(run_en_low, s);
    if (g != DIAG_GATE_OK) return g;
    o->active = true;
    o->pct = pct > DIAG_PCT_MAX ? (uint8_t)DIAG_PCT_MAX : pct;
    o->since_ms = now_ms;
    o->limit_ms = limit_ms;
    return DIAG_GATE_OK;
}

void diag_ovr_release(diag_ovr_t *o)
{
    diag_ovr_init(o);
}

diag_ovr_status_t diag_ovr_check(diag_ovr_t *o, uint32_t now_ms, bool run_en_low, system_state_t s)
{
    if (!o->active) return DIAG_OVR_IDLE;
    diag_ovr_status_t end = DIAG_OVR_HELD;
    diag_gate_t g = diag_gate(run_en_low, s);
    if (g == DIAG_GATE_RUN_EN) end = DIAG_OVR_END_RUN_EN;
    else if (g == DIAG_GATE_STATE) end = DIAG_OVR_END_STATE;
    else if ((uint32_t)(now_ms - o->since_ms) >= o->limit_ms) end = DIAG_OVR_END_TIMEOUT;
    if (end != DIAG_OVR_HELD) diag_ovr_release(o);
    return end;
}

uint32_t diag_ovr_remaining_ms(const diag_ovr_t *o, uint32_t now_ms)
{
    if (!o->active) return 0u;
    uint32_t el = (uint32_t)(now_ms - o->since_ms);
    return el >= o->limit_ms ? 0u : o->limit_ms - el;
}

const char *diag_ovr_status_name(diag_ovr_status_t st)
{
    switch (st) {
    case DIAG_OVR_IDLE: return "auto";
    case DIAG_OVR_HELD: return "override";
    case DIAG_OVR_END_RUN_EN: return "ended: RUN_EN not provably low";
    case DIAG_OVR_END_STATE: return "ended: state left IDLE/FAULT/RUNAWAY_FAULT";
    case DIAG_OVR_END_TIMEOUT: return "ended: bench timeout";
    default: return "?";
    }
}

/* ---------------------------------------------------------------- actuator mapping */
uint8_t diag_facefan_drive(uint8_t pct)
{
    unsigned p = pct > DIAG_PCT_MAX ? DIAG_PCT_MAX : pct;
    return (uint8_t)(p * 255u / 100u);
}

bool diag_blower_on(uint8_t pct) { return pct > 0u; }
