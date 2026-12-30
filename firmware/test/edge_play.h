/* What the pulse hardware makes of edge_words(), and what the read-back sees of it: shared by test_edge_shot.c and test_edge_fire.c. */
#include "edge_shot.h"
#include <assert.h>
#include <string.h>

/* Everything the image offers, one after the other: 50 V at 0, 10, 20 A and 100 V at 0 A. Written out here, apart from the program's table. */
enum { PLAY_CELLS = 4, PLAY_ALL = 4 * PLAY_CELLS };
static inline edge_order_t play_nth(int k)
{
    static const uint8_t CELL[PLAY_CELLS][2] = {{0, 0}, {0, 1}, {0, 2}, {1, 0}};
    return (edge_order_t){(uint8_t)(k / PLAY_CELLS), CELL[k % PLAY_CELLS][0], CELL[k % PLAY_CELLS][1]};
}
/* The level of one pad at ns after the start, from its own words, 12.5 ns a tick; low once they have ended. */
static bool play_level(const uint32_t *w, size_t n, double ns)
{
    double t = 0;
    for (size_t k = 0; k < 2 * n; k++) {
        const uint32_t half = k & 1u ? w[k / 2] >> 16 : w[k / 2] & 0xFFFFu;
        if (!(half & 0x7FFFu)) return false; /* a length of nothing ends it */
        t += (half & 0x7FFFu) * 12.5;
        if (ns < t) return half >> 15 & 1u;
    }
    return false;
}
typedef struct {
    double permit_falls_ns;     /* from the start of the look; < 0: PERMIT stays as it is */
    double late_ns;             /* the look begins so late */
    int stuck_high, dead;       /* a pad, or -1 */
    double stretch_ns;          /* the one under test stays on longer */
    double step_ns;             /* between two looks */
    double slowest_ns;          /* one look that took longer; 0: none */
} play_t;
static const play_t PLAY_WELL = {.permit_falls_ns = -1, .stuck_high = -1, .dead = -1, .step_ns = 100};
static inline void play(const edge_plan_t *p, bool permit, const play_t *f, edge_seen_t *s)
{
    uint32_t w[EDGE_PADS][EDGE_WORDS_MAX];
    size_t n[EDGE_PADS];
    for (uint8_t q = 0; q < EDGE_PADS; q++) n[q] = edge_words(p, q, w[q]);
    memset(s, 0, sizeof *s);
    s->slowest_ns = (uint32_t)(f->slowest_ns > f->step_ns ? f->slowest_ns : f->step_ns);
    const double end = p->idle_ns + edge_on_ns(p) + 5000.0;
    uint8_t was = 0;
    for (double t = 0; t < end; t += f->step_ns) {
        uint8_t now = 0;
        for (uint8_t q = 0; q < EDGE_PADS; q++) {
            bool on = play_level(w[q], n[q], t + f->late_ns);
            if (q == p->pad && f->stretch_ns > 0) on |= play_level(w[q], n[q], t + f->late_ns - f->stretch_ns);
            if ((int)q == f->dead) on = false;
            if ((int)q == f->stuck_high) on = true;
            now |= (uint8_t)(on << q);
        }
        if (permit && !(f->permit_falls_ns >= 0 && t >= f->permit_falls_ns)) now |= 1u << EDGE_PERMIT;
        if (s->n && now == was) continue;
        if (s->n == EDGE_SEEN_MAX) { s->full = true; continue; }
        s->ns[s->n] = (uint32_t)t;
        s->lines[s->n++] = was = now;
    }
}
