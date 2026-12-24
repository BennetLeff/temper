/**
 * @file preheat_progress.h
 * @brief After the 45 min preheat limit: is this a big pan on its way, or one that does not answer the heat?
 *
 * Only with TEMPER_BENCH_PREHEAT_BY_PROGRESS. At the limit the power goes off there and then, as without this check, for at most
 * PP_TEST_S: the pan sensor must then fall PP_BEND_K under its line and PP_FALL_K under where it was. A pan that answers may go on, and is tested again
 * every PP_AGAIN_S. One that does not: STOP, for the same latched fault as before. The rim bead does not count: it would let a pan
 * go on whose own sensor is dead. The price: a steel or iron pan with 6 kg of water, heated only in a ring, can still be stopped.
 */
#ifndef PREHEAT_PROGRESS_H
#define PREHEAT_PROGRESS_H
#include <stdbool.h>
#include <stdint.h>

#define PP_BLOCKS  4u      /* 10 s means: now and 30 s ago */
#define PP_TEST_S  45u
#define PP_BEND_K  1.2f
#define PP_FALL_K  0.5f    /* a reading that died just before stays where it was, and so also leaves its line */
#define PP_AGAIN_S 600u

typedef enum { PP_GO = 0, PP_POWER_OFF, PP_STOP } pp_result_t;

typedef struct {
    float acc;
    uint16_t n;
    float pan[PP_BLOCKS]; /* the newest last */
    uint8_t blocks;
    bool testing, stopped;
    float line_c, rate;   /* when the test began */
    float sum;            /* the running second */
    uint8_t n_s, bent;
    uint16_t test_s, since_s;
} preheat_progress_t;

void preheat_progress_init(preheat_progress_t *p);
/** One 0.1 s step. due: the preheat limit has passed. */
pp_result_t preheat_progress_step(preheat_progress_t *p, bool due, float pan_c);
#endif
