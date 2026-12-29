/**
 * @file probe_loop.h
 * @brief Food probe control: turns the liquid's target into a target for the pan loop. Pure; test_probe_loop.c.
 *
 * It only ever chooses a pan target at or below pan_max_c. The pan loop, its sensor checks and every pan limit stay in
 * charge of the power. A probe that is lost, or that does not warm up while the pan is hot, ends heating.
 */
#ifndef PROBE_LOOP_H
#define PROBE_LOOP_H
#include <stdbool.h>
#include <stdint.h>

#define PROBE_PAN_OVER_C     50.0f    /* the pan may be this much above the liquid's target */
#define PROBE_LOST_MS        2000u
#define PROBE_IDLE_MS        300000u  /* hot pan, liquid far off, and the probe rose less than PROBE_IDLE_RISE_C */
#define PROBE_IDLE_REACHED_MS 120000u /* sooner once the liquid has been at its target: the probe was lifted out */
#define PROBE_IDLE_RISE_C    1.0f
#define PROBE_REACHED_C      1.0f
#define PROBE_TOO_HOT_C      250.0f   /* the probe's PTFE cable. A 100 k grill probe reads far too hot as well */
#define PROBE_COOK_MAX_MS    (4u * 60u * 60u * 1000u) /* heating by the probe, on top of the timer's time: a wet plug reads cold, and cold means heat */

typedef enum { PROBE_LOOP_OK = 0, PROBE_LOOP_LOST, PROBE_LOOP_NOT_IN_FOOD, PROBE_LOOP_TOO_HOT, PROBE_LOOP_TIME_OUT } probe_loop_status_t;

typedef struct {
    float integ_k, pan_sp_c, idle_ref_c, slow_c; /* slow_c: the probe through a lag, for its rate */
    uint32_t timer_ms; /* set after probe_loop_init(): the timer, added to PROBE_COOK_MAX_MS */
    uint32_t begun_ms, last_ms, lost_since_ms, idle_since_ms;
    bool started, lost, reached, has_slow;
} probe_loop_t;

void probe_loop_init(probe_loop_t *p);
/* pan_c: the pan loop's estimate. pan_sp_c is NAN unless OK. */
probe_loop_status_t probe_loop_step(probe_loop_t *p, float target_c, bool probe_ok, float probe_c, float pan_c,
                                    float pan_min_c, float pan_max_c, uint32_t now_ms, float *pan_sp_c);
#endif
