/**
 * @file pan_sensor_proof.h
 * @brief Is the pan sensor the fast one that touches the pan (C1), or a slow one under the glass?
 *
 * One sensor alone cannot tell: a slow sensor on a pan with a little oil reads like a fast one on a dry pan. But the rim bead
 * always reads through the glass. With T the pan, y the pan sensor (lag tau1) and z the bead (lag tau2, share w of the pan):
 *     z + tau2 z' = w (y + tau1 y') + g P + c
 * so tau1 and tau2 follow from y, z and the power P alone, whatever pan it is. The check moves the pan slowly between two
 * temperatures and fits that line over many 30 s windows. Each is weighted with sin^2, so nothing has to be differentiated.
 * Proven: tau1 surely short AND tau2 surely long. A flat sensor has a long tau1; one that lags just like the bead gives a short tau2.
 * The bead reads nothing below about 92 C, so the check itself has to hold the pan at 106 to 122 C as read. A pan that never
 * gets there (water) is never decided. Nor is one whose middle follows the power like a single lump: then T' and P are the same
 * signal and tau1 cannot be told from g. An undecided sensor is treated as the flat one.
 * On the way up a flat sensor also falls far behind the bead (PROOF_BEHIND_K). That decides at once, and only against C1.
 */
#ifndef PAN_SENSOR_PROOF_H
#define PAN_SENSOR_PROOF_H
#include <stdbool.h>
#include <stdint.h>

#define PROOF_HI_C        122.0f  /* as read; the unproven sensor's stop is 130 */
#define PROOF_LO_C        106.0f
#define PROOF_START_C     100.0f  /* until the pan reads warm: a slow sensor lags most while the pan heats up */
#define PROOF_BEHIND_K    12.0f   /* until then: this far under the bead for 2 s, and it does not touch the pan. C1 at most 8 (poor contact, bead 5
                                 * high), a flat one 10 to 100 */
#define PROOF_TIME_S      600.0f  /* with the pan hot enough to tell, up to twice that at the boil; then it counts as flat */
#define PROOF_TAU1_MAX_S  8.0f    /* C1 -1 to 4 s in the model, flat 18 s and up */
#define PROOF_TAU2_MIN_S  10.0f   /* the bead: 18 to 99 s */
#define PROOF_SIGMAS      3.0f
#define PROOF_W_MAX       0.93f   /* the bead's share of the pan; two flat sensors side by side give 1 */
#define PROOF_MOVED_K_S   0.10f   /* the pan reading's rate must have varied this much, rms, or nothing can be told */
#define PROOF_WINDOWS_MIN 60u   /* one every 2 s. With 40 the flat sensor passed in 9 of 10080 cooks, on iron with oil; with 60 in none */
#define PROOF_N           5
#define PROOF_WIN         60      /* half seconds in a window */

typedef enum { PROOF_CHECKING = 0, PROOF_FAST, PROOF_NOT_FAST } proof_state_t;

typedef struct {
    proof_state_t state;
    bool warm, high;
    float clock_s, phase_s, behind_s;
    /* half-second means, the newest last; a bead that did not read is NAN */
    float y[PROOF_WIN], z[PROOF_WIN], pw[PROOF_WIN];
    float acc[3];
    uint8_t n_acc, have, since_window, good;
    bool acc_ok;
    /* sums over the windows */
    double a[PROOF_N][PROOF_N], b[PROOF_N], zz;
    uint32_t windows;
    float w, tau1_s, tau1_sd, tau2_s, tau2_sd, moved; /* the last fit, for the log */
} pan_sensor_proof_t;

void pan_sensor_proof_init(pan_sensor_proof_t *p);
/** One 0.1 s step. Returns the temperature the loop should hold for the check. */
float pan_sensor_proof_step(pan_sensor_proof_t *p, float pan_c, bool rim_valid, float rim_c, float power_w);
#endif
