#ifndef TEMPER_WALL_CURRENT_H
#define TEMPER_WALL_CURRENT_H
/*
 * Wall-current sensor of power board s59: T2 (Talema AC1020, 1000:1) into 50 ohm, on J16, by cable to the controller's
 * J14. Pure functions, no HAL. hardware/cooker-set/power-s59/circuit.txt: 45.0 mV/A at the pin at 60 Hz (its 47 k pull-up loads the 1 k source), idle 1.54 V.
 * The ADC task sums the pin's samples (8 kS/s); the binding closes a sum at each line zero.
 *
 * A reading covers the last two halves, one whole line cycle, so the idle level is measured and not assumed.
 *
 * What a broken sensor does:
 *   unplugged reads the 3.3 V supply, shorted reads 0 V  -> the idle level is wrong: WALL_UNPLUGGED
 *   one of the two 100 ohm loads open reads double       -> safe direction; wall_disagrees()
 *   broken winding reads zero current at a good idle     -> wall_bound() never goes under the firmware's own estimate less
 *                                                           its error, and wall_disagrees() stops the bridge
 */
#include <stdbool.h>
#include <stdint.h>

#define WALL_MV_PER_A     45.0f
#define WALL_IDLE_MV      1540.0f
#define WALL_IDLE_TOL_MV  200.0f
#define WALL_LOW_MV       50.0f    /* any sample outside these: off the scale */
#define WALL_HIGH_MV      2850.0f
#define WALL_MIN_SAMPLES  50u      /* per half; 67 at 80 kS/s, 60 at the slowest shadow clock */
#define WALL_ERROR        0.02f    /* after the one-point gain trim; 3 % before it */
#define WALL_CLIPPED_A    23.0f    /* what an off-scale reading means at least: 33 A peak */
#define WALL_FAULT_HALVES 12u      /* 100 ms of a missing, wrong or disagreeing sensor */
#define WALL_SETTLE_US    3000000u /* after init: its 20 uF bias capacitors charge with 0.44 s */

typedef struct { double sum, sumsq; uint32_t n; float lo, hi; bool invalid; } wall_sum_t;
typedef struct {
    wall_sum_t last; /* the half before */
    double n_avg;    /* samples in a line cycle, averaged: a window closed late holds more, but no more current */
} wall_t;             /* zero-initialise */
typedef enum { WALL_NO_DATA = 0, WALL_OK, WALL_UNPLUGGED, WALL_CLIPPED } wall_state_t;

void wall_sum_add(wall_sum_t *, float mv);
void wall_sum_merge(wall_sum_t *, const wall_sum_t *);
/* Closes one half. *rms_a is NAN unless WALL_OK. gain_trim 0 means 1. */
wall_state_t wall_close(wall_t *, const wall_sum_t *half, float gain_trim, float *rms_a);
/* The current to regulate on: the sensor with its error, never under the estimate less its error.
 * est_ps_a: the power stage's estimated share (input_estimate_t.i_ps_a); fixed_a: the least the rest draws. */
float wall_bound(float wall_a, float est_ps_a, float fixed_a, float est_error);
/* Sensor and estimate cannot both be right. est_bound_a: the estimate with its error (inlet_bound_a). */
bool wall_disagrees(float wall_a, float est_ps_a, float fixed_a, float est_error, float est_bound_a);
#endif
