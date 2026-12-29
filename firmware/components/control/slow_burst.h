/**
 * @file slow_burst.h
 * @brief Demand below the stage's least steady power: slowly on and off, so that the mean is right. Pure; test_slow_burst.c.
 *
 * The stage gives 113 to 252 W at 60 kHz, by the pan, and no less (its top frequency; hardware/cooker-set/tank). Asked for less, or for
 * 0 and 10 % in turn, it started up to five times a second, each time with half a mains cycle near 700 W.
 *
 * What the loop asked for and what the pan drew are added up. More than SLOW_BURST_J owed: on, at the least power. As much too much: off.
 * That gives at least 2.4 s on (600 J at 252 W), so a pan lifted off is noticed within one stretch (tank_freq.h: 2 s), and at least
 * SLOW_BURST_OFF_S off.
 *
 * It never adds to a limit and never delays one: a limit of 0, a stop, a fault, a check that wants the pan without power, and a pan over
 * its setting all give 0 in the same call. After any 0 it stays 0 for SLOW_BURST_OFF_S. Only the loop's own 0, near the setting, waits
 * until the heat is paid back: 7 s at most, at the least power.
 *
 * Checks that time their own heat get the loop's wish as it is (slow_burst_follow): the contact check, the current check's pulse, the frozen
 * reading's test and the 20 K before it, and the proof that the sensor is the fast one. With bursts in them, a lifted pan was missed
 * in 10 of 304 cooks, and a sensor that reads 10 to 15 % low passed for the fast one more often.
 */
#ifndef SLOW_BURST_H
#define SLOW_BURST_H
#include <stdbool.h>

#define SLOW_BURST_LEAST_W 180.0f /* 10 %: from here on the stage follows the request */
#define SLOW_BURST_J       300.0f /* 600 J from on to off warm 1.5 kg of water by 0.1 K, and a thin 220 mm steel pan by 3 K */
#define SLOW_BURST_OFF_S   3.0f
#define SLOW_BURST_READ_W  90.0f  /* a power read lower than this counts as this: a dead reading may not keep the heat on */

typedef struct {
    bool on;
    float owed_j, off_s;
} slow_burst_t;

void slow_burst_init(slow_burst_t *b);
/** One period of dt_s. ask_w: the loop's wish. most_w: what every limit allows, 0 for a stop. drew_w: the pan's power in the period
 *  that just ended (NAN: not known). Returns the power to ask the stage for: 0, or at least min(SLOW_BURST_LEAST_W, most_w). */
float slow_burst_step(slow_burst_t *b, float dt_s, float ask_w, float most_w, float drew_w);
/** Instead of a step: ask_w goes to the stage as it is, and nothing is owed. For the checks that time their own heat and pauses. */
void slow_burst_follow(slow_burst_t *b, float ask_w);
/** The power was taken away after the step. */
void slow_burst_cut(slow_burst_t *b);
#endif
