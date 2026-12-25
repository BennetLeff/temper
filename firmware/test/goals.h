/* Goals, kept apart from "no worse than now" limits. One letter a case, in the order run: '.' met, 'x' missed. Misses that are
 * known are listed in the same letters. A miss is always printed; one that is not on the list fails the test, and so does a listed one
 * that is now met: take it off the list, or it could come back unseen. goal_peak(): the worst number of a group, no worse than now. */
#ifndef GOALS_H
#define GOALS_H
#include <stdbool.h>
#include <stdio.h>
#include <string.h>
#include "unity/unity.h"
typedef struct { char now[4096]; int n, missed; float peak; } goal_t;
static inline void goal_case(goal_t *g, bool met)
{
    TEST_ASSERT_TRUE(g->n < (int)sizeof g->now - 1);
    g->now[g->n++] = met ? '.' : 'x';
    g->now[g->n] = '\0';
    g->missed += !met;
}
/* known: "" when every case has to meet the goal. */
static inline void goal_end(const goal_t *g, const char *what, const char *known)
{
    int fresh = 0, met = 0;
    TEST_ASSERT_TRUE(g->n > 0); /* nothing run is not a pass */
    if (g->missed) printf("GOAL MISSED: %s: %d of %d cases\n  %s\n", what, g->missed, g->n, g->now);
    else printf("goal met: %s: all %d cases\n", what, g->n);
    if (known[0] != '\0') TEST_ASSERT_EQUAL_INT((int)strlen(known), g->n);
    for (int i = 0; i < g->n; i++) if (g->now[i] == 'x' && (known[0] == '\0' || known[i] != 'x')) {
        printf("  NEW MISS: case %d of \"%s\"\n", i, what);
        fresh++;
    } else if (g->now[i] == '.' && known[0] != '\0' && known[i] == 'x') {
        printf("  NO LONGER MISSED: case %d of \"%s\": take it off the list\n", i, what);
        met++;
    }
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, fresh, what);
    TEST_ASSERT_EQUAL_INT_MESSAGE(0, met, what);
}
static inline void goal_worst(goal_t *g, float v) { if (g->n <= 1 || v > g->peak) g->peak = v; }
static inline void goal_peak(const goal_t *g, const char *what, float now)
{
    printf("worst of \"%s\": %.1f (no more than %.1f)\n", what, (double)g->peak, (double)now);
    TEST_ASSERT_TRUE(g->peak <= now);
}
#endif
