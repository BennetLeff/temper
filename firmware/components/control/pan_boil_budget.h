/**
 * @file pan_boil_budget.h
 * @brief How much of the water can have boiled away?
 *
 * While a pan boils dry the reading says nothing: the middle stays at 100 C, and the ring over the coil gets 60 to 200 K hotter before the
 * middle moves (model). So the heat is counted beforehand. The way up tells the most water there can be: 1 / a joules per kelvin are the
 * lightest pan (BOIL_PAN_J_K) and water, and to boil away water takes 2257 / 4.186 = 539 times the joules that warm it by 1 K. From BOIL_PART
 * of that heat the power is at most BOIL_CAP_W, still a boil and little enough for an empty thin pan, and falls to BOIL_END_W at BOIL_END:
 * that still simmers. Only ever less heat.
 *
 * A reading that falls does not end the count: a last puddle in the middle can cool while the ring glows round it. Something cold in the pan
 * (a fast fall) pays back only what that much water needs to boil away, and the next 20 K up give the pan's new gain. The count ends when the
 * reading leaves the boil upwards, when the heat was off, and at START (a pan still at the boil keeps its gain: pan_boil_budget_start).
 * Boiling water from a kettle does not show in the reading: the display says when the limit keeps the pan short of heat (low), and turning
 * the setting up then allows as much again. Liquid into a hot, dry pan is not counted: how much it is cannot be told, and held back too
 * early it takes many minutes longer.
 */
#ifndef PAN_BOIL_BUDGET_H
#define PAN_BOIL_BUDGET_H
#include <stdbool.h>

#define BOIL_LO_C    88.0f   /* as read: from here the heat may be boiling water (at 2250 m it boils at 92.5 C, and the sensor reads up to 3 % low) */
#define BOIL_BACK_C  85.0f   /* under this the pan does not boil */
#define BOIL_HI_C    106.0f  /* over this it is no longer water */
#define BOIL_HOT_C   115.0f  /* over this it was a hot, dry pan */
#define BOIL_NEW_C   60.0f   /* under this, at a setting for boiling, it counts as cold again */
#define BOIL_K       539.0f
#define BOIL_PAN_J_K 200.0f  /* the lightest pan with its wall; the rest can be water */
#define BOIL_PART    0.65f
#define BOIL_CAP_W   600.0f
#define BOIL_END_W   230.0f  /* over 200 W: with less, pan_heat_watch.h never tests a reading that has stopped */
#define BOIL_END     1.2f
#define BOIL_LOW     1.0f    /* all of it may be gone, and the pan takes all it may have for BOIL_LOW_S: say so */
#define BOIL_LOW_S   10.0f
#define BOIL_DRY     0.4f    /* left the boil after this much: water that is gone now, not just warm oil that passes */
#define BOIL_FAST_K  8.0f    /* cold water or food: this much in BOIL_FAST_S */
#define BOIL_FAST_S  10.0f
#define BOIL_BACK_K  7.0f    /* 539 K / (96 - 20) C: water at 20 C that cools the pan by 1 K takes this many K of heat to boil away */
#define BOIL_OFF_W   100.0f  /* the mean over BOIL_OFF_S: the heat was off (the slow bursts pause for less) */
#define BOIL_OFF_S   300.0f
#define BOIL_RISE_K  20.0f   /* the pan's gain is taken over rises of this much; of one climb the highest: near the boil steam already takes heat */
#define BOIL_RISE_W  300.0f  /* with less, the pan mostly coasted: that shows too high a gain */
#define BOIL_RISE_S  600.0f  /* a slower one was mostly loss */

typedef struct {
    float from_c, rise_j, rise_s; /* the rise that is running */
    bool climb;                   /* a rise of this climb has given a gain */
    float a_k_per_j;              /* of pan and water, over the coil's losses; 0: none yet */
    float boil_j;                 /* since the reading came to the boil */
    float high_c, high_s;         /* the highest reading of these BOIL_FAST_S */
    float off_j, off_s;           /* the heat of these BOIL_OFF_S */
    float cap_w, short_s;         /* the limit of the last step, 0: none; for so long the pan has taken all of it */
    bool low;                     /* to be said: see BOIL_LOW */
    bool boils;
    bool hot;                     /* liquid into a hot pan: not counted */
    bool dry;                     /* this step the reading left the boil after enough heat to have boiled something away */
} pan_boil_budget_t;

void pan_boil_budget_init(pan_boil_budget_t *b);
/** At START. pan_c: as read then. A pan still at the boil shows no way up again: it keeps the gain of the cook before, and starts a new count. */
void pan_boil_budget_start(pan_boil_budget_t *b, float pan_c);
/** Somebody turned the setting up: while the count limits the power, it starts over with the gain it has. */
void pan_boil_budget_again(pan_boil_budget_t *b);
/** Every period. setpoint_c: as set; pan_c: as read, NAN without a reading; power_w: what went in over the last dt_s. Returns the most power now, W. */
float pan_boil_budget_step(pan_boil_budget_t *b, float dt_s, float setpoint_c, float pan_c, float power_w, float most_w);
#endif
