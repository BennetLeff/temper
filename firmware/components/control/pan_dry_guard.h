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
 *    more. Heat from when the pan could be at the boil counts as steam. A reading that still climbs, or that after a short wait at
 *    PDG_WAIT_W says "below the boil", takes some of it back, but never more than the reading's rise to new heights can account for: a
 *    reading that drifts up and down takes back nothing; nor does any, once PDG_LEVEL_J went in and it rose no higher. A load that cools holds less heat, and no more water once it is
 *    warm again. When enough has gone in to boil the least water away, the pan may be dry: every pan is possible again. That ends
 *    when it turns out not to boil yet, or with the cook.
 * 3. Any STOP, or no power drawn for PDG_OFF_S: it may be another pan by now. Back to 1.
 * 4. The cook ends in a fault when the sensor cannot be trusted: heat that would warm the fullest pot by 7 K, and no rise at all; or the
 *    reading levels off under heat at less than boiling water can read; or the bead beside it is much hotter.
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
#define PDG_WAIT_J    25e3f   /* the heat of one wait */
#define PDG_FELL_K    2.0f    /* a reading that falls this much in a wait is of a quick sensor. If it still climbed before the wait, at */
#define PDG_CLIMB_K_S 0.05f   /* this rate over a minute, the pan was not at the boil until PDG_CLIMB_S before it at the earliest */
#define PDG_CLIMB_S   80.0f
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
    uint8_t bead_s;
    float was_j[PDG_WAS];             /* water_j every 10 s, the oldest first */
    uint8_t was_n;
    float was_y[PDG_WAS_Y];           /* the reading every 10 s */
    float mark_y, mark_j;             /* top_y when it last rose by PDG_LEVEL_K, and the least heat since */
    bool flat;                        /* PDG_LEVEL_J and no higher: the pan has come to the boil */
    float base_y, top_y;              /* the reading when the pan could first be at the boil, and the highest since */
    float even_w, even_top_w, even_y, even_j; /* the power, reading and steam_j when the power last changed much */
    uint8_t even_n;                   /* 10 s each since then */
    float kg;                         /* at least this much water */
    bool feels;                       /* the reading rose since it was last cool */
    float low_y;                      /* the lowest reading */
    float seen_y, unseen_j;           /* the reading when it last rose, and the heat since */
    bool waited, last_wait;           /* near the boil; and with only a wait's heat left */
    uint8_t wait_s;                   /* left of the wait */
    float wait_y, wait_rate, wait_top_w; /* the reading as it began, how fast that rose, K/s, and the power until then */
    bool spent;                       /* it could be dry: no more full power in this cook */
    bool dead;                        /* the sensor does not feel the pan */
    uint8_t off_s, look_s;
    float rest_s;                     /* without power */
    float most_w;                     /* what it allows now */
    bool loaded;
    uint32_t restarts;                /* back to 1 within a cook, for the log and the tests */
} pan_dry_guard_t;

/** Power-up. rested: the coil is known to have been off for 15 min (pan_soak_store.h); if not, a pan may be as hot as allowed. */
void pan_dry_guard_init(pan_dry_guard_t *g, bool rested);
/** A cook begins at this reading (NAN: none). */
void pan_dry_guard_begin(pan_dry_guard_t *g, float pan_c);
/** No heat for s seconds, between cooks: the modelled pans cool. Call once a second: a reading still rising is a pan hotter than it shows. */
void pan_dry_guard_idle(pan_dry_guard_t *g, float s, float pan_c);
/** One control step of s seconds. low_w, high_w: the least and the most the stage drew in it; asked: some was asked for.
 *  Returns the most to ask for now, W. */
float pan_dry_guard_step(pan_dry_guard_t *g, float s, float pan_c, bool rim_valid, float rim_c, float low_w, float high_w, bool asked);
#endif
