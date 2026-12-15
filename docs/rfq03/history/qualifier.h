/* Executable specification of a candidate edge qualifier. Host model only.
 * Inputs are a complete ordered stream of all_good and reset transitions.
 * Missing coverage must explicitly invalidate the stream. An expander poll
 * or GPIO read cannot provide this contract.
 */
#ifndef TEMPER_TRIAL_RESET_QUALIFIER_H
#define TEMPER_TRIAL_RESET_QUALIFIER_H
#include <stdbool.h>
#include <stdint.h>

typedef struct {
    uint64_t last, healthy_since;
    bool seen, healthy, reset_high, clock_error;
} qualifier_t;

/* Each tick spans at least 1 us in this example. Drop the first, potentially
 * partial tick. At 1001 elapsed counts at least 1000 whole ticks have passed.
 * A different clock or timebase needs its own worst-case timing allowance. */
static bool qualify_edge(qualifier_t *q, uint64_t tick, bool valid,
                         bool all_good, bool reset_n)
{
    if (q->seen && tick < q->last) q->clock_error = true;
    bool falling = q->reset_high && !reset_n;
    q->last = tick;
    q->seen = true;
    q->reset_high = valid && reset_n;
    if (q->clock_error || !valid || !all_good) {
        q->healthy = false;
        return false;
    }
    if (!q->healthy) {
        q->healthy_since = tick;
        q->healthy = true;
    }
    return falling && tick - q->healthy_since >= 1001;
}
#endif
