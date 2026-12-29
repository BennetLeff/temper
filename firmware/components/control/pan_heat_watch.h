/**
 * @file pan_heat_watch.h
 * @brief Stops heating when the pan reading does not follow the heat: a stuck or drifting reading.
 *
 * It keeps "how hot could the pan be if the reading had stopped telling the truth": from the reading at the last proof, up by the
 * power into the lightest pan. At PHW_LIMIT_C it takes the power off (a dip) and looks for the bend that this makes in a true
 * reading: 1 to 4 s after a clad pan, 8 to 40 s after iron or steel, whose middle is heated only from the ring. A bend is proof; no
 * bend is a fault. A pan proven to rise by so much per joule, and still rising so, counts at 1.5 times that, not as the lightest.
 * A pan proven steady at some power counts only the energy beyond it, while the rim bead does not start to rise. Steady is a reading that
 * stands still before the dip, or that has not risen from one proof to the next: that round's mean power holds the pan.
 * It does not see a reading that is wrong by a constant factor, or a sensor that reads the glass instead of the pan.
 */
#ifndef PAN_HEAT_WATCH_H
#define PAN_HEAT_WATCH_H
#include <stdbool.h>
#include <stdint.h>

#define PHW_LIGHT_K_PER_J  2.0e-3f /* 0.92 / 464 J/K: the 2 mm steel pan, empty */
#define PHW_LOSS_K_PER_S_K 1.7e-3f /* 0.8 W/K over 464 J/K: less than any modelled pan loses */
#define PHW_LIMIT_C        265.0f
#define PHW_ROOM_K         12.0f   /* the least it allows above the reading */
#define PHW_BEND_K         0.8f    /* and 0.04 K per second of the dip: the line's own error grows */
#define PHW_DIP_S          45u
#define PHW_BACK_S         10u     /* after lost contact: heat for so long before a test, or twice that with breaks */
#define PHW_SHORT_S        6u      /* the reading's last seconds before a dip */
#define PHW_BLOCKS         20u
#define PHW_FLAT_K_S       0.02f   /* 20 s flatter than this: they are the line, for 10 s and 6 s of noise can hide the bend of a heavy pan at low power */
#define PHW_ROUND_S        20u     /* the shortest round that says anything */
#define PHW_OLD_S          600u    /* "steady" is believed for so long, then tested again: a reading that stops in a steady hold shows in nothing else */
#define PHW_OLD_C          100.0f  /* over this */
#define PHW_STEADY_K_S     0.05f

typedef enum { PHW_RUN = 0, PHW_DIP, PHW_STUCK } phw_state_t;

typedef struct {
    phw_state_t state;
    float y_acc, p_acc;
    uint8_t n_y, n_p;
    float y[PHW_BLOCKS], p[PHW_BLOCKS], rim[PHW_BLOCKS]; /* one a second, the newest last */
    uint8_t blocks;
    float could_be_c;     /* the hottest the pan could be */
    float gain;           /* proven rise per joule, 0: none */
    float steady_w;       /* proven steady at this power, 0: not */
    float steady_c, steady_rim_rate;
    float extra_j;        /* put in since, beyond that power */
    bool steady_cold;     /* the bead was too cold to read then */
    float round_c, round_j; /* the reading at the last proof, and the energy since */
    uint16_t round_s;     /* the time since, 0: no proof to count from */
    uint16_t proof_s;     /* for so long it has counted as steady */
    float line_c, line_rate; /* the reading before the dip */
    float short_c, short_rate; /* and in its last seconds */
    uint8_t dip_s, bent, bent_long;
    bool unsure;          /* bent only away from the longer line */
    bool back;            /* contact has just come back: a test now would find no bend, for there was no heat before it */
    uint8_t back_on_s, back_all_s; /* power since, in one go and in all */
    uint32_t dips;
    uint32_t dip_total_s;
} pan_heat_watch_t;

void pan_heat_watch_init(pan_heat_watch_t *w);
/** Something else says the pan is hotter than the reading (pan_bead_check.h): test the reading as soon as may be. */
void pan_heat_watch_doubt(pan_heat_watch_t *w);
/** A test is due within seconds: its line is being measured now, so the heat must not go on and off for other reasons (slow_burst.h). */
#define PHW_SOON_K 20.0f
bool pan_heat_watch_soon(const pan_heat_watch_t *w);
/** The sensor does not touch the pan, as far as is known (contact_check.h). Call in each step while it is so. */
void pan_heat_watch_no_contact(pan_heat_watch_t *w);
/** One 0.1 s step. power_w: what the last period drew. may_dip: no other test is running.
 *  True: hold the power at 0. */
bool pan_heat_watch_step(pan_heat_watch_t *w, bool fresh, float pan_c, bool rim_valid, float rim_c, float power_w, bool may_dip);
#endif
