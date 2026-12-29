/**
 * @file pan_dry_guard.h
 * @brief How much power is safe if the pan is empty, or may have boiled dry: for the flat sensor under solid glass.
 *
 * That sensor reads the unheated middle of the pan 18 to 180 s late, and 2 to 60 C low. At 1800 W an empty pan's hot ring rises
 * 10 to 40 K a second, so the reading alone comes too late. The guard goes by the energy instead.
 *
 * 1. Every cook starts as if the pan were empty. Modelled empty pans (PAN[] in the .c file, PDG_RINGS rings each) are heated by the
 *    measured power, each twice: at its hottest, and at its slowest to show (least heat, most loss, worst sensor contact). The
 *    power is held so that the hottest ring of any pan it could still be stays under PDG_RING_C.
 *    A pan is ruled out when the sensor has read clearly less than that empty pan would show, and only once the reading has risen:
 *    before that the sensor may feel no pan at all. All ruled out: something in the pan takes the heat. Full power, over a minute.
 * 2. Heat over rise, below the boil and less the heaviest pan's own share, gives the least water there can be; PDG_LOAD_KG if that is
 *    more. Only heat that the pan still holds counts: a reading that falls takes some away, and little water that may have cooled at low
 *    power is not taken for water that never boiled. Heat from when the pan could be at the boil counts as steam. Some of it is taken back
 *    when a reading still climbs, or climbed as steadily as only warming water does until a moment ago, or says "below the boil" after a
 *    short wait at PDG_WAIT_W; but never more than the reading's rise to new heights can account for, and nothing once PDG_LEVEL_J went in
 *    and it rose no higher. When enough has gone in to boil the least water away, the pan may be dry: every pan is possible again, and that
 *    stays so until a person presses START. A pot that boiled cools too, once the power is down: to count anew then boiled pots dry in turns.
 * 3. Any STOP, or no power drawn for PDG_OFF_S: it may be another pan by now. Back to 1. The steam so far stays counted, through a START too,
 *    until the reading has been under PDG_COOL_C: to press START again and again brings no new water. Once all of it could be gone,
 *    dried off at a warm setting too, PDG_LOOK_W is the most.
 * 4. The cook ends in a fault when the sensor cannot be trusted: heat that would warm the fullest pot by 7 K, and no rise at all; or the
 *    reading levels off under heat at less than boiling water can read; or the bead beside it is much hotter; or no power is drawn in a wait.
 *
 * It only ever lowers the power. What it cannot do (hardware/cooker-set/OPEN.md R13): see water ladled out, or food taken off, while
 * the heat stays on; or tell a pot put on hot from a hot empty pan, so a pot that starts over about 45 C gets little power.
 */
#ifndef PAN_DRY_GUARD_H
#define PAN_DRY_GUARD_H
#include <stdbool.h>
#include <stdint.h>

#define PDG_PANS      13u
#define PDG_RINGS     8u
#define PDG_RING_C    205.0f  /* the hottest ring allowed in the model; the goal for the real one is under 220 */
#define PDG_BAND_K    20.0f   /* the power falls to 0 over the last 20 K */
#define PDG_FRIDGE_C  2.0f    /* the coldest pan put on; taken for that cold when the reading first falls */
#define PDG_UNDER_K   1.5f    /* read this much under an empty pan's least, for PDG_UNDER_S: not that pan */
#define PDG_UNDER_S   3u
#define PDG_OFF_S     10u
#define PDG_WARM_C    70.0f   /* read this high, the sensor feels the pan; boiling water can read as little as 73 */
#define PDG_LOOK_S    30u     /* a pan put on hot shows as a rising reading by then: PDG_LOOK_W at most */
#define PDG_LOOK_W    300.0f
#define PDG_RISE_K    0.8f    /* a reading that rose this much feels the pan; before that no pan is ruled out */
#define PDG_COOL_C    40.0f
#define PDG_DEAD_J    200e3f  /* 7 K in 27 kJ/K: 6 kg of water and its pan. A bigger pot may be taken for a sensor that feels none */
#define PDG_WAS       5u
#define PDG_WAS_Y     7u
#define PDG_LEAST_KG  0.05f   /* less water than this shows as an empty pan */
#define PDG_LOAD_KG   0.25f   /* a load has at least this much: less, and 1.5 kg of water would lose its full power before the boil */
#define PDG_ICE_C     27.0f   /* heat from before the reading passed this may have melted ice: it says nothing about water */
#define PDG_LEVEL_J   100e3f  /* so much heat and no higher level: the pan is at the boil. 6 kg would rise 3.7 K, 2.4 as read */
#define PDG_LEVEL_K   1.0f
#define PDG_LEVEL_C   75.0f   /* flat at less than this: the sensor is worse than 1 mm of air. Covered ones go flat at 76 or more, in the models */
#define PDG_LEVEL_W   900.0f  /* with less, the middle of a boiling pan is cooler */
#define PDG_LEVEL_J_K 41e3f   /* the most heat that 1 K of level can stand for: 27 kJ/K, 0.66 of the rise as read */
#define PDG_BEAD_K    20.0f   /* the bead this much hotter than the sensor, for PDG_BEAD_S: the sensor hangs free. A good one: 17 at most */
#define PDG_BEAD_S    5u
#define PDG_WAIT_W    200.0f  /* the wait: enough for the stage to feel the pan */
#define PDG_WAIT_S    120u    /* at most */
#define PDG_WAIT_KG   0.6f
#define PDG_COOL_J_K  1350.0f /* the heat of 1 K in PDG_LOAD_KG of water and a thin pan */
#define PDG_LOW_S     660.0f  /* power kept at PDG_LOOK_W or less for this long: the display says so. A big pot may take 600 s to be known as a load */
#define PDG_MEAN_S     15.0f
#define PDG_LIFT_S    2.0f    /* asked for and no power drawn for this long in a wait ends the cook: the pan may be another. Under 2 PDG_NONE_W asked for: it starts over with what is left */
#define PDG_NONE_W    50.0f   /* less is no power drawn, when at least twice this was asked for: into 1.4 ohm the stage gives 73 W at least */
#define PDG_NEAR_C    84.0f   /* it waits when the pan can be this hot by the reading alone; */
#define PDG_SOON_C    60.0f   /* or this, while steam is counted at an even power */
#define PDG_WAIT_J    25e3f   /* the heat of one wait */
#define PDG_FELL_K    2.0f    /* a reading that falls this much in a wait is of a quick sensor. If it still climbed before the wait, at */
#define PDG_CLIMB_K_S 0.05f   /* this rate over a minute, the pan was not at the boil until PDG_CLIMB_S before it at the earliest */
#define PDG_CLIMB_S   80.0f
#define PDG_NEW       11u     /* 100 s of readings, every 10 s: a pan at the boil slows down in it. Its reading nears its end by a lag of 180 s at */
#define PDG_NEW_RATIO 0.9f    /* most, so 50 s later it climbs by 0.76 of that; water that still warms, at an even power: as fast as before */
#define PDG_NEW_LAST  0.85f   /* and its last 20 s as fast as any 20 s before: a pan pushed to where the sensor reads more climbs too, but ever slower */
#define PDG_NEW_FASTER 1.3f   /* and no faster than this times before: a pan that has just gone dry climbs too, and speeds up */
#define PDG_NEW_K_S   0.08f   /* slower than this it could be a drift, */
#define PDG_NEW_J_K   6.5e3f  /* and faster for its heat, less than 1.5 kg */
#define PDG_NEW_S     150.0f  /* what may have boiled all the same: such a climb holds on for 50 s after the boil began, 160 s for little water and the slowest sensor */
#define PDG_NEW_AGO   1u      /* 10 s each: seen no longer ago than this when the last wait began, else it may boil by now */
#define PDG_NEW_FREE_W 200.0f /* drawn so much less than allowed: the guard did not set that power */
#define PDG_NEW_FELL_K 3.0f   /* fallen so far under heat: something was put in */
#define PDG_UP_W_S    30.0f   /* the power goes up no faster than this */

typedef struct {
    float share[PDG_PANS][PDG_RINGS]; /* of the heat */
    float hot[PDG_PANS][PDG_RINGS];   /* the hottest it can be, C: kept from cook to cook */
    float cold[PDG_PANS][PDG_RINGS];  /* the coolest */
    float shows[PDG_PANS];            /* the least the sensor would read over the coolest */
    float from_y;                     /* the reading at the start */
    bool cold_pan;
    uint8_t under_s[PDG_PANS];
    bool out[PDG_PANS];               /* ruled out in this cook */
    float acc, p_acc, hi_acc, t_acc;  /* one second's readings, power and time */
    uint8_t n;
    float y[11];                      /* a reading each second, the newest last */
    float now_c;                      /* the hottest the middle can be now: the reading and its lag */
    float steam_j;                    /* the most that can have gone into steam: all of it once the pan could be at the boil */
    float boil_j;                     /* the part of it that is no steam if the pan was not at the boil */
    float back_j;                     /* steam taken back since the count began: that heat warmed the load */
    float water_j;                    /* the least heat the pan holds: what raised the level, less what it lost since. At the boil, or melting ice, none does */
    float level_y, level_j;           /* the reading and its lag when that last rose, and the least heat since */
    float held_y, held_at, held_j;    /* for water_j: the reading and the level when heat last counted, less what the reading fell since; the least heat since */
    float short_j, cooled_j;          /* the most heat it can have lost, net, since it was last hottest; and what the sensor may still show of that */
    float lift_s;                     /* how long power was asked for and none drawn */
    float calm_c[2];                  /* the highest now_c of the 10 s before these, and of these */
    uint8_t bead_s;
    float was_j[PDG_WAS];             /* water_j every 10 s, the oldest first */
    uint8_t was_n;
    float was_y[PDG_WAS_Y];           /* the reading every 10 s */
    float mark_y, mark_j;             /* top_y when it last rose by PDG_LEVEL_K, and the least heat since */
    bool flat;                        /* PDG_LEVEL_J and no higher: the pan has come to the boil */
    float base_y, top_y;              /* the reading when the pan could first be at the boil, and the highest since */
    float even_w, even_top_w, even_y, even_j; /* the power, reading and steam_j when the power last changed much */
    uint8_t even_n;                   /* 10 s each since then */
    float last_w;                     /* the power a second ago */
    float new_y[PDG_NEW], new_w, new_top_w; /* the reading every 10 s, each a new height at an even power; and that power */
    uint8_t new_n;
    float warm_j;                     /* of steam_j, so much was none by that: it still warmed */
    uint8_t warm_n;                   /* 10 s each since that was last seen */
    bool eased;                       /* since the count began the power went down or up by itself, or the reading fell: it may have boiled, cooled, and warm again */
    float kg;                         /* at least this much water */
    bool feels;                       /* the reading rose since it was last cool */
    float low_y, low_mid;             /* the lowest reading, and the lowest middle one of three */
    float seen_y, unseen_j;           /* the reading when it last rose, and the heat since */
    bool waited, last_wait;           /* near the boil; and with only a wait's heat left */
    uint8_t wait_s;                   /* left of the wait */
    float wait_y, wait_rate, wait_top_w; /* the reading as it began, how fast that rose, K/s, and the power until then */
    bool spent;                       /* it could be dry: no more full power in this cook */
    bool dead;                        /* the sensor does not feel the pan */
    uint8_t off_s, look_s;
    float rest_s;                     /* without power */
    float most_w;                     /* what it allows now */
    float mean_w;                     /* what was asked for, over some slow bursts (slow_burst.h); for low_s */
    float low_s;                      /* how long it was this guard that kept the power low; for the display only */
    float want_w;                     /* what the loop wanted last, where that is more than was asked for (slow_burst.h); for the display only */
    bool loaded;
    bool again;                       /* it started over within the cook */
    bool cooled;                      /* the reading was under PDG_COOL_C since the last START */
    float left_j;                     /* and the most that could still boil away then, of the water known since the START, J */
    uint32_t restarts;                /* back to 1 within a cook, for the log and the tests */
} pan_dry_guard_t;

/** Power-up. rested: the coil is known to have been off for 15 min (pan_soak_store.h); if not, a pan may be as hot as allowed. */
void pan_dry_guard_init(pan_dry_guard_t *g, bool rested);
/** A cook begins at this reading (NAN: none). */
void pan_dry_guard_begin(pan_dry_guard_t *g, float pan_c);
/** The cook gets little heat because of this guard: it was cut, or has been kept low for PDG_LOW_S and reads 5 C under its
 *  setting. For the display; no heating depends on it. */
bool pan_dry_guard_low(const pan_dry_guard_t *g, float target_c);
/** No heat for s seconds, between cooks: the modelled pans cool. Call once a second: a reading still rising is a pan hotter than it shows. */
void pan_dry_guard_idle(pan_dry_guard_t *g, float s, float pan_c);
/** One control step of s seconds. low_w, high_w: the least and the most the stage drew in it; asked_w: what was asked for.
 *  Returns the most to ask for now, W. */
float pan_dry_guard_step(pan_dry_guard_t *g, float s, float pan_c, bool rim_valid, float rim_c, float low_w, float high_w, float asked_w);
#endif
