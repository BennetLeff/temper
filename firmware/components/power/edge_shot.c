/* edge_shot.h. Only compiled into the image "bench-edge" and the host tests. */
#include "edge_shot.h"
#include <string.h>

const uint16_t EDGE_VOLT[EDGE_VOLTS] = {50, 100};
const uint8_t EDGE_AMP[EDGE_AMPS] = {0, 10, 20};

/* First pulse, ns: 20 uH x amps / volts, and 500 because the gate comes up about that much later than it goes down (transistor model, not measured).
 * One coil for all, so none can be mixed up with another. */
static const uint16_t FIRST_NS[EDGE_VOLTS][EDGE_AMPS] = {{0, 4500, 8500}, {0}};
static const uint8_t AMPS_AT[EDGE_VOLTS] = {3, 1}; /* how many of EDGE_AMP are offered there */
#define IDLE_NS   20000u        /* all low while the read-back gets going */
#define LEAD_NS   10000u        /* the nodes come to rest before the first pulse */
#define PAUSE_NS  3000u
#define SECOND_NS 1500u         /* about 1 us after the node has moved: a turn-on that falls back does so in the first 0.2 */

/* The other leg's transistor across the coil. */
static const uint8_t ACROSS[EDGE_PADS] = {[EDGE_HA] = EDGE_LB, [EDGE_LA] = EDGE_HB, [EDGE_HB] = EDGE_LA, [EDGE_LB] = EDGE_HA};

bool edge_offered(const edge_order_t *o) { return o->pad < EDGE_PADS && o->volt < EDGE_VOLTS && o->amp < AMPS_AT[o->volt]; }

uint32_t edge_on_ns(const edge_plan_t *p)
{
    return p->lead_ns + (p->first_ns ? p->first_ns + p->pause_ns : 0u) + p->second_ns;
}

bool edge_plan_ok(const edge_plan_t *p)
{
    return p->pad < EDGE_PADS && p->on < EDGE_PADS && p->on == ACROSS[p->pad] &&
           p->idle_ns >= 5000u && p->idle_ns <= 50000u && p->lead_ns >= EDGE_LEAD_MIN_NS && p->lead_ns <= EDGE_ON_MAX_NS &&
           (p->first_ns == 0u || (p->first_ns >= EDGE_FIRST_MIN_NS && p->first_ns <= EDGE_FIRST_MAX_NS)) &&
           p->pause_ns >= EDGE_PAUSE_MIN_NS && p->pause_ns <= EDGE_ON_MAX_NS &&
           p->second_ns >= 1000u && p->second_ns <= EDGE_SECOND_MAX_NS && edge_on_ns(p) <= EDGE_ON_MAX_NS;
}

bool edge_plan(const edge_order_t *o, edge_plan_t *p)
{
    memset(p, 0, sizeof *p);
    if (!edge_offered(o)) return false;
    *p = (edge_plan_t){.pad = o->pad, .on = ACROSS[o->pad], .idle_ns = IDLE_NS, .lead_ns = LEAD_NS,
                       .first_ns = FIRST_NS[o->volt][o->amp], .pause_ns = PAUSE_NS, .second_ns = SECOND_NS};
    if (edge_plan_ok(p)) return true;
    memset(p, 0, sizeof *p);
    return false;
}

bool edge_parse(const char *line, bool overflow, edge_order_t *o)
{
    static const char *const LINES[EDGE_PADS] = {"q2", "q3", "q5", "q6"};
    static const char *const VOLTS[EDGE_VOLTS] = {"50", "100"}, *const AMPS[EDGE_AMPS] = {"0", "10", "20"};
    if (!line || overflow) return false;
    for (uint8_t q = 0; q < EDGE_PADS; q++) for (uint8_t v = 0; v < EDGE_VOLTS; v++) for (uint8_t a = 0; a < EDGE_AMPS; a++) {
        const char *const word[] = {"edge ", LINES[q], " ", VOLTS[v], " ", AMPS[a], " CONFIRM"};
        const char *at = line;
        size_t k = 0;
        for (; k < sizeof word / sizeof word[0] && !strncmp(at, word[k], strlen(word[k])); k++) at += strlen(word[k]);
        if (k == sizeof word / sizeof word[0] && *at == '\0') {
            const edge_order_t is = {q, v, a};
            if (!edge_offered(&is)) return false;
            *o = is;
            return true;
        }
    }
    return false;
}

static uint16_t rung(unsigned v, unsigned a) { return (uint16_t)(1u << (v * EDGE_AMPS + a)); }
bool edge_ladder_allows(const edge_ladder_t *l, const edge_order_t *o)
{
    if (!edge_offered(o)) return false;
    return (o->amp == 0u || (l->done & rung(o->volt, o->amp - 1u))) && (o->volt == 0u || (l->done & rung(o->volt - 1u, EDGE_AMPS - 1u)));
}
void edge_ladder_done(edge_ladder_t *l, const edge_order_t *o)
{
    if (edge_ladder_allows(l, o)) l->done |= rung(o->volt, o->amp);
}

typedef struct { uint32_t *w; size_t half; } words_t;
static void put(words_t *w, bool high, uint32_t ns)
{
    uint32_t left = ns * EDGE_TICKS_PER_US / 1000u;
    while (left) {
        const uint32_t t = left > 0x7FFFu ? 0x7FFFu : left, v = t | (high ? 0x8000u : 0u);
        if (w->half >= 2u * EDGE_WORDS_MAX) { w->half++; return; } /* too long: edge_words() then gives nothing */
        if (w->half & 1u) w->w[w->half / 2u] |= v << 16; else w->w[w->half / 2u] = v;
        w->half++;
        left -= t;
    }
}
size_t edge_words(const edge_plan_t *p, uint8_t pad, uint32_t words[EDGE_WORDS_MAX])
{
    memset(words, 0, EDGE_WORDS_MAX * sizeof words[0]);
    if (!edge_plan_ok(p) || (pad != p->pad && pad != p->on)) return 0;
    words_t w = {words, 0};
    put(&w, false, p->idle_ns);
    if (pad == p->on) {
        put(&w, true, edge_on_ns(p));
    } else {
        put(&w, false, p->lead_ns);
        if (p->first_ns) {
            put(&w, true, p->first_ns);
            put(&w, false, p->pause_ns);
        }
        put(&w, true, p->second_ns);
    }
    put(&w, false, 1000u);
    if (w.half & 1u) put(&w, false, 1000u); /* a half symbol of no length would end it there: fill it */
    if (w.half > 2u * EDGE_WORDS_MAX) {
        memset(words, 0, EDGE_WORDS_MAX * sizeof words[0]);
        return 0;
    }
    return w.half / 2u;
}

static bool near(uint32_t a, uint32_t b) { return (a > b ? a - b : b - a) <= EDGE_SEEN_TOL_NS; }
edge_verdict_t edge_judge(const edge_plan_t *p, bool live, const edge_seen_t *s, uint32_t *cut_ns)
{
    const uint8_t dut = (uint8_t)(1u << p->pad), on = (uint8_t)(1u << p->on), pads = (1u << EDGE_PADS) - 1u, permit = 1u << EDGE_PERMIT;
    *cut_ns = 0;
    if (s->n == 0 || s->n > EDGE_SEEN_MAX) return EDGE_NOT_SEEN;
    /* The two that must stay off, and PERMIT in a trial: at any moment, also in a broken look. */
    for (unsigned k = 0; k < s->n; k++)
        if ((s->lines[k] & pads & ~(dut | on)) || (!live && (s->lines[k] & permit))) return EDGE_WRONG;
    if (s->full || s->slowest_ns > EDGE_LOOK_MAX_NS || (s->lines[0] & pads)) return EDGE_NOT_SEEN;
    /* The wanted steps of the two, one after the other; both fall together at the end. */
    struct { uint32_t ns; uint8_t lines; } want[6];
    unsigned n = 0;
    uint32_t t = 0;
    want[n].ns = t; want[n++].lines = on; t += p->lead_ns;
    if (p->first_ns) {
        want[n].ns = t; want[n++].lines = on | dut; t += p->first_ns;
        want[n].ns = t; want[n++].lines = on; t += p->pause_ns;
    }
    want[n].ns = t; want[n++].lines = on | dut; t += p->second_ns;
    want[n].ns = t; want[n++].lines = 0;
    unsigned at = 0;
    uint32_t t0 = 0;
    bool cut = live && !(s->lines[0] & permit);
    uint8_t was = 0;
    for (unsigned k = 1; k < s->n; k++) {
        const uint8_t now = s->lines[k] & pads;
        if (live && !cut && !(s->lines[k] & permit)) { cut = true; *cut_ns = at ? s->ns[k] - t0 : 0; }
        if (now == was) continue;
        if (at == 0) t0 = s->ns[k];
        if (at < n && now == want[at].lines && near(s->ns[k] - t0, want[at].ns)) { at++; was = now; continue; }
        /* the last fall may be caught between the two pads */
        if (at == n - 1u && (now == on || now == dut) && near(s->ns[k] - t0, want[at].ns)) { was = now; continue; }
        return EDGE_WRONG;
    }
    if (at != n) return EDGE_WRONG;
    return cut ? EDGE_CUT : EDGE_AS_ORDERED;
}

const char *edge_result_name(edge_result_t r)
{
    static const char *const NAME[] = {
        "FIRED as ordered", "refused: not ready (qualify first, cooling proven, state idle)", "refused: a fault stands, switch off and on",
        "refused: 10 s between two shots, and after a restart", "refused: first 50 V at 0, 10, 20 A in turn, then 100 V at 0 A. All steps are forgotten once the bus was under 25 V",
        "refused: MAINS SEEN by the zero detector. Pull the mains plug", "refused: the mains' zero detector does not answer (J4.16)",
        "refused: the bus is not within 10 % of the volts asked for",
        "refused: the bus is over 110 V. Supply B set wrong, or MAINS: pull the plug", "refused: interlock, relay K2 or gate supply not as they must be",
        "refused: the trial with the drivers off did not show the pulses",
        "refused: the bus must be under 25 V with K1 shut. Supply B down, mains plug out, then again", "refused: the drivers did not come on as they must",
        "FIRED, but the read-back missed it or was too slow: does not count", "FIRED, but PERMIT fell: the board's trip or the direction detector. Switch off and on",
        "FIRED WRONG: a pad did not follow. Stop, switch off",
    };
    return (unsigned)r < sizeof NAME / sizeof NAME[0] ? NAME[r] : "?";
}
