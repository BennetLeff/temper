#ifndef TEMPER_WALL_CURRENT_H
#define TEMPER_WALL_CURRENT_H
/*
 * Wall-current sensor of power board s59: T2 (Talema AC1020, 1000:1) into 50 ohm, on J16, by cable to the controller's
 * J14. Pure functions, no HAL. hardware/cooker-set/power-s59/circuit.txt: 45.69 mV/A at the pin at 60 Hz (its 47 k pull-up loads the 1 k source), idle 1.54 V.
 * The ADC task undoes the input filter on the pin's samples (8.06 kS/s) and sums them; the binding closes a sum at each line zero.
 *
 * The filter (101 k with 10 nF, 158 Hz) passes 45.69 mV/A at 60 Hz but 32.2 at 180 and 22.7 at 300. Without the correction a
 * peaked current reads low: 14.17 A for 15.05 A true rms in a sine to the fifth power. With it every waveform is read alike;
 * what the capacitor's tolerance leaves is in hardware/cooker-set/tank/wall_wave.txt. The loop holds 15 A true rms.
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

#define WALL_MV_PER_A     45.69f
#define WALL_FILTER_S     1.0103e-3f /* controller R2: R94 100 k with R150, T2's load and R93 (1.03 k), times C72 10 nF C0G: tank/wall_wave.py reads it off the boards */
#define WALL_UNFILTER_60  1.07003f  /* what the correction does to a 60 Hz sine: divided out, so the trim still belongs to a sine */
#define WALL_FS_HZ        8064.5f   /* wall_fs_hz(80000): what the ADC really runs J14 at when 80 kS/s is asked for */
#define WALL_IDLE_MV      1540.0f
#define WALL_IDLE_TOL_MV  200.0f
#define WALL_LOW_MV       50.0f    /* any sample outside these: off the scale */
#define WALL_HIGH_MV      2850.0f
#define WALL_MIN_SAMPLES  50u      /* per half; 67 as built, 61 at the slowest shadow clock */
#define WALL_ERROR        0.02f    /* after the one-point gain trim */
#define WALL_ERROR_RAW    0.03f    /* with no trim, which also keeps the 15 A target refused (n21_binding.c config_ok) */
/* Stands in for an off-scale reading: any figure over the 16.5 A trip will do. Not a measurement. The pin leaves its scale at 29.1 A
 * peak on the high side and 33 on the low, which is 20.6 A rms of a sine and 16.8 of a sine to the fifth power. */
#define WALL_CLIPPED_A    23.0f
#define WALL_FAULT_HALVES 12u      /* 100 ms of a missing, wrong or disagreeing sensor */
#define WALL_GAP_FRAMES   6u       /* ADC frames spoilt by a lost one: four older ones may still be queued ahead of the hole */
#define WALL_SETTLE_US    3000000u /* after init: its 20 uF bias capacitors charge with 0.44 s */

/* lo and hi are the pin as it is; the sums are of the corrected samples. */
typedef struct { double sum, sumsq; uint32_t n; float lo, hi; bool seen, invalid; } wall_sum_t;
/* The two samples before, carried from sum to sum: one per stream of samples. Zero it after a gap. fs_hz 0 means WALL_FS_HZ. */
typedef struct { float x1, x2, fs_hz; uint8_t have; } wall_unfilter_t;
typedef struct { uint32_t lost; uint8_t left; } wall_gap_t; /* zero-initialise */
typedef struct {
    wall_sum_t last; /* the half before */
    double n_avg;    /* samples in a line cycle, averaged: a window closed late holds more, but no more current */
} wall_t;             /* zero-initialise */
typedef enum { WALL_NO_DATA = 0, WALL_OK, WALL_UNPLUGGED, WALL_CLIPPED } wall_state_t;

/* Samples a second of J14 when the ADC driver is asked for this many conversions a second. The driver runs the ADC from 80 MHz / 16 / 2
 * and cuts the divider to a whole number (ESP-IDF 5.3.6, hal/adc_hal.c adc_hal_digi_sample_freq_config), so it is never slower. */
float wall_fs_hz(uint32_t requested_hz);
/* Once per ADC frame, with a count of the holes in the stream so far: true if this frame's sum must be marked invalid. */
bool wall_gap(wall_gap_t *, uint32_t lost);
void wall_sum_add(wall_sum_t *, wall_unfilter_t *, float mv);
void wall_sum_merge(wall_sum_t *, const wall_sum_t *);
/* Closes one half. *rms_a is NAN unless WALL_OK. gain_trim 0 means 1. */
wall_state_t wall_close(wall_t *, const wall_sum_t *half, float gain_trim, float *rms_a);
/* The current to regulate on: the sensor with its error (more without a trim), never under the estimate less its error.
 * est_ps_a: the power stage's estimated share (input_estimate_t.i_ps_a); fixed_a: the least the rest draws. */
float wall_bound(float wall_a, bool trimmed, float est_ps_a, float fixed_a, float est_error);
/* Sensor and estimate cannot both be right. est_bound_a: the estimate with its error (inlet_bound_a). */
bool wall_disagrees(float wall_a, float est_ps_a, float fixed_a, float est_error, float est_bound_a);
#endif
