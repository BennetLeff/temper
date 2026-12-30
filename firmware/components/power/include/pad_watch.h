/* The running bridge's read-back, without interrupts: one processor watches the capture units until every pad has shown what is asked of it.
 *
 * A capture unit keeps the time of the last edge of each pad, its direction, and a flag for it. All edges of the bridge come in one burst
 * of a dead time per half period; the next edge of the same pad is a half period away (8.3 us at 60 kHz). So whoever collects them must come
 * round once per half period. An interrupt for each edge is too slow for that (five of them per half period); this loop reads the flags again and again
 * with the processor's interrupts off, and an edge is waiting no longer than two passes.
 *
 * Nothing is judged in the loop, and nothing is left out: an edge that came too early, too late or twice is written down as it was. Two edges of a pad
 * within one pass become one; then the record does not alternate, from the pad's level at the start on, and is refused. So is a look that was held up
 * for longer than a half period.
 *
 * Pure but for the chip's registers, which the includer names: PAD_WATCH_RAW(g), PAD_WATCH_CLEAR(g, bits), PAD_WATCH_VALUE(g, c),
 * PAD_WATCH_FELL(g) (a bit for each channel whose last edge was a fall), PAD_WATCH_CYCLES() and PAD_WATCH_LEVELS() (the pads now, a bit for each pin). */
#pragma once
#include <stdbool.h>
#include <stdint.h>

#define CAP_EDGES 8
#define CAP_GROUP 3u                                          /* channels in a capture unit */
#define PAD_WATCH_BIT(c) (1u << (27u + (c)))                  /* MCPWM int_raw, int_clr: capture channel c */

typedef struct {
    uint32_t value[CAP_EDGES];
    uint8_t pos[CAP_EDGES];
    uint8_t n;
    uint8_t want, left; /* edges asked for, from the first rise on */
} cap_log_t;
typedef struct {
    uint32_t levels;    /* the pins at the start */
    uint32_t known;     /* channels that had no edge while the pins were read */
    uint32_t slowest;   /* the longest pass, cycles */
} pad_start_t;

static inline __attribute__((always_inline)) uint32_t pad_watch_group(cap_log_t *log, unsigned g, uint32_t hit)
{
    uint32_t done = 0;
    PAD_WATCH_CLEAR(g, hit); /* before the values are read: an edge from here on sets its flag again */
    for (unsigned c = 0; c < CAP_GROUP; c++) {
        if (!(hit & PAD_WATCH_BIT(c))) continue;
        cap_log_t *l = &log[g * CAP_GROUP + c];
        const uint32_t value = PAD_WATCH_VALUE(g, c);
        const bool rose = !(PAD_WATCH_FELL(g) & 1u << c);
        if (l->n < CAP_EDGES) { l->value[l->n] = value; l->pos[l->n] = rose; l->n++; }
        if (l->left && (rose || l->left < l->want) && --l->left == 0) done |= 1u << (g * CAP_GROUP + c);
    }
    return done;
}

/* list: a bit for each channel, 0 to 2 of unit 0, then of unit 1; their logs are emptied by the caller, with want == left > 0. Ends when each has its
 * edges, or after `cycles`. Interrupts off, code and logs in internal memory. */
static inline __attribute__((always_inline)) void pad_watch(cap_log_t *log, uint32_t list, uint32_t cycles, pad_start_t *s)
{
    const uint32_t m0 = (list & 7u) << 27, m1 = (list >> CAP_GROUP & 7u) << 27;
    uint32_t open = list, before = 0, slowest = 0, t;
    PAD_WATCH_CLEAR(0, m0); /* edges from before the watch */
    PAD_WATCH_CLEAR(1, m1);
    s->levels = PAD_WATCH_LEVELS();
    s->known = ~((PAD_WATCH_RAW(0) & m0) >> 27 | (PAD_WATCH_RAW(1) & m1) >> (27u - CAP_GROUP));
    const uint32_t t0 = PAD_WATCH_CYCLES();
    do {
        const uint32_t h0 = PAD_WATCH_RAW(0) & m0;
        if (h0) open &= ~pad_watch_group(log, 0, h0);
        const uint32_t h1 = PAD_WATCH_RAW(1) & m1;
        if (h1) open &= ~pad_watch_group(log, 1, h1);
        t = PAD_WATCH_CYCLES() - t0;
        if (t - before > slowest) slowest = t - before;
        before = t;
    } while (open && t < cycles);
    s->slowest = slowest;
}

/* First rise r0, the fall after it and the rise after that: lengths in capture ticks. False unless the pad went up and down in turn from the start to there,
 * and stayed up as long the second time: nothing short came after the edges that are measured either.
 * pin: the channel's own, for its level at the start. */
static inline bool pad_watch_edges(const cap_log_t *l, unsigned channel, unsigned pin, const pad_start_t *s, uint32_t *r0, uint32_t *high, uint32_t *period)
{
    const unsigned n = l->n;
    unsigned i = 0;
    if (n && (s->known >> channel & 1u) && l->pos[0] == (s->levels >> pin & 1u)) return false;
    if (n && !l->pos[0]) i = 1; /* it was high at the start */
    if (i + 3 >= n || !l->pos[i] || l->pos[i + 1] || !l->pos[i + 2] || l->pos[i + 3]) return false;
    *r0 = l->value[i];
    *high = l->value[i + 1] - l->value[i];
    *period = l->value[i + 2] - l->value[i];
    /* The fall seen before: low for as long as after the pulse, or it was not the pad's own fall alone. */
    const uint32_t low = l->value[1] - l->value[0], after = *period - *high;
    if (i && (low + 2 < after || low > after + 2)) return false;
    const uint32_t again = l->value[i + 3] - l->value[i + 2];
    if (again + 2 < *high || again > *high + 2) return false;
    return true;
}
