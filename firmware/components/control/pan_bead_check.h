/**
 * @file pan_bead_check.h
 * @brief Takes power away when the rim bead warms up though the pan reading does not: the sensor is losing the pan.
 *
 * C1 that slowly comes off the pan reads the glass beside it, which follows the pan 25 to 60 K lower. The loop then heats the pan
 * until the glass reads the setting, and every test of the reading passes: the glass, too, answers the power. But the bead is on
 * the same glass and has not moved: while the pan is held and the contact is good it stands still, and it rises 0.7 to 0.8 K for
 * every kelvin the pan gains unseen. The same holds for a reading that is stuck. So: remember where the bead stood when the hold
 * became steady, and lower the most power allowed, to 0, as it rises above that; from then on the pan
 * gets no more than 1.2 times the power that held it, until a hold is steady again. While the bead is up, the heat
 * watch is asked to test the reading (pan_heat_watch.h): that ends the cook if it is stuck. A reading no hotter than the glass for
 * 30 s means the contact is gone: power off, "must touch", and the usual retries (contact_check.h, cc_report_lost).
 * Blind in the first 30 s of a hold, under about 92 C (bead unreadable), and to contact that was already partly bad then. A pan that is
 * slid so that it sits closer to the glass looks the same, and is then held a few kelvin low.
 * After a doubt the limit grows with the setting if it is raised, as holding power does. If the pan then stands still under the setting, and the bead
 * agrees with the reading, it goes on from the power that holds it there (raised_since()). While the bead is too cold to read it is
 * PBC_BLIND times the holding power, at least 35 %.
 * Not covered: a bead that comes loose or drifts down in a cook hides fading contact (it needs a plausibility check of its own); one
 * that drifts up by 5 K an hour, or reads 15 K high, takes power from good cooks and may say "must touch"; contact that is gone within one to three
 * minutes is still found late in some cooks.
 * All bead numbers are study 08's model. To be measured on the first build: how far the bead drifts in a long, truly steady hold.
 */
#ifndef PAN_BEAD_CHECK_H
#define PAN_BEAD_CHECK_H
#include <stdbool.h>
#include <stdint.h>

#define PBC_FREE_K     5.0f   /* the bead may rise this far: noise, a hold that was not quite settled */
#define PBC_BAND_K     5.0f   /* and over this much more the power goes to 0 */
#define PBC_COIL_K     14.0f  /* the coil's own heat on the bead at full power, at most (study 08: 8 to 14) */
#define PBC_LAG_S      100.0f /* the bead lags by 18 to 99 s (gap under the pan 0 to 0.5 mm) */
#define PBC_UNDER_K    20.0f  /* checks and the cap near 250 C hold it low */
#define PBC_NEAR_K     10.0f  /* a hold: the reading this near the setting ... */
#define PBC_STILL_K    0.6f   /* ... and the bead slower than 0.03 K/s ... */
#define PBC_STEADY_S   30u    /* ... for this long */
#define PBC_SET_K      2.0f   /* the setting has changed; less is the food probe steering */
#define PBC_OFF_K      0.17f  /* with good contact the bead stands at least this much per kelvin ... */
#define PBC_OFF_C      118.0f /* ... over this below the pan: 19 K at 230 C. Not to learn a hold that is fading already */
#define PBC_TOUCH_K    12.0f  /* contact_check.h's glass_k: off the pan it reads no more than this over the bead */
#define PBC_HOT_C      190.0f /* 0.2 K less for each kelvin cooler: the good pan, too, is then nearer to the glass */
#define PBC_GLASS_S    30u    /* the bead is slower than C1: after cold food it is the hotter one for a while */
#define PBC_COOL_S     300u   /* so long, and it is not cold food: with the power held low, the whole pan cools and the bead with it */
#define PBC_FOOD_K     2.0f   /* cold food makes the bead colder than it was in the hold; fading contact never does */
#define PBC_ASK_S      180u   /* while the bead takes power away: ask the heat watch this often */
#define PBC_GENTLE     1.2f   /* for as long after that no more than this times the power that held the pan */
#define PBC_BLIND      2.5f   /* the same while the bead cannot be read, */
#define PBC_BLIND_LEAST 0.35f /* but no less than this share of full power */
#define PBC_STANDS_K   5.0f   /* slower than 0.05 K/s, with nearly all the power it may have, */
#define PBC_STANDS_S   120u   /* for this long: the pan gets no hotter at this limit */
#define PBC_NEW_PAN_K  30.0f  /* a reading this far down: food, or another pan. Learn again */

typedef struct {
    bool started, learned, settled, known;
    float set_c, set_now;     /* the setting it was learned at; the present one */
    float y, y_late, rim, rim_slow, part;  /* smoothed: 10 s, PBC_LAG_S, 10, 30 and 40 s */
    float ref_y, ref_rim, ref_part;
    float first_y, first_off; /* the first settled hold of the cook: reading, and reading less bead */
    bool anchored;            /* it is settled */
    uint32_t glass;           /* steps */
    bool reads_glass;         /* hot, and for PBC_GLASS_S no hotter than the glass: contact is gone */
    uint32_t steady, still;   /* steps */
    bool doubt;               /* for one step: is the reading stuck? */
    uint32_t ask_in;
    bool gentle;              /* in doubt since; until the hold is steady at the setting again */
    float doubt_set;          /* the setting when the doubt began, 0: none */
    float lift;               /* raised since, and the old limit does not get it there: this one, as a share of full power */
    uint32_t stands;          /* steps */
    float allow;              /* what the last step returned */
    float rise;               /* unexplained rise of the bead, K */
} pan_bead_check_t;

void pan_bead_check_init(pan_bead_check_t *b);
/** One 0.1 s step. Returns the share of full power allowed, 0 to 1. */
float pan_bead_check_step(pan_bead_check_t *b, float set_c, float pan_c, bool rim_valid, float rim_c, float power_part);
#endif
