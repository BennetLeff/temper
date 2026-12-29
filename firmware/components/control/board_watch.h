/**
 * @file board_watch.h
 * @brief What U15's spare inputs say about the box (controller R2): the beads a second time, the 15 V adapter, the air over relay K1,
 * and whether the rim bead is plugged in. Pure; stepped every 0.1 s by thermal_io.c.
 *
 * - Heatsink and coil: a cold kitchen puts them above the processor's own range (coil under 8 C). U15 reads them down to about -6 C,
 *   so a cold bead is no longer taken for an open one. In range the two readings must agree, or the bead counts as not read.
 * - 15 V: outside 13.5 to 16.0 V no START; for 3 s, the same stop as a fan that has stopped.
 * - Air bead between K1 and the board: warning and full fans at 52 C, less power up to 62 C, stop at 65 C. The limits come from
 *   hardware/cooker-set/enclosure/air_bead.py: with the openings nearly shut the copper under K1 is at its laminate's 130 C with the
 *   bead at only 49 to 57 C. In the place drawn for it (bead_place.txt) it reads less still: thermostat K18 on
 *   the copper opens before these limits act. CALCULATED; not known: what K1's own heat adds to the bead. A fan that blows the wrong way makes the air
 *   come in past K1, so this bead reads cool and does not see it.
 * - Rim bead (J12): open and cold read alike, so "open" counts only once a fitted bead must be warm: the pan was hot for long enough, or
 *   the processor's own input reads the bead. Then a stop, and no START until it reads right or everything is cold again: with U15
 *   broken inside, that input shifts the rim's hardware trip by 6 K, and this is how that is found (controller-r8via/FIRMWARE.md).
 */
#ifndef BOARD_WATCH_H
#define BOARD_WATCH_H
#include <stdbool.h>
#include <stdint.h>
#include "thermal_mgmt.h"

#define AIR_BEAD_WARN_C 52.0f
#define AIR_BEAD_FULL_C 52.0f   /* all the power up to here, */
#define AIR_BEAD_NONE_C 62.0f   /* none from here */
#define AIR_BEAD_STOP_C 65.0f
#define V15_MIN_V       13.5f
#define V15_MAX_V       16.0f
#define V15_NONE_V      5.0f    /* under this there is no adapter; over it, a wrong or a failing one */
#define BOARD_WATCH_HOLD_S      3.0f    /* 15 V out, air hot or its bead unreadable: stop after this long */
#define BOARD_WATCH_DIFFER_S    1.0f
#define BOARD_WATCH_DIFFER_K    5.0f
#define BOARD_WATCH_DIFFER_MV   60.0f   /* the processor's ADC may be 50 mV out, U15 and the divider 5 */
#define BOARD_WATCH_COLD_C      30.0f   /* over this the processor's own input must read the bead */
#define RIM_MISSING_CODE        4068.0f
#define RIM_MISSING_PAN_C       70.0f
#define RIM_COLD_PAN_C          35.0f   /* under this nothing can be said */
#define RIM_MISSING_S           240.0f

typedef struct {
    bool fresh;                       /* every channel read within the last 0.2 s */
    uint16_t ref, air, v15, sink, coil;
    float rim_mean;                   /* of 16 codes, NaN before that */
    float sink_pin_mv, coil_pin_mv;   /* the processor's own ADC, NaN: none */
    bool rim_pin_ok;                  /* the processor reads a temperature there */
    float pan_c;                      /* NaN: none */
} board_watch_in_t;

typedef struct {
    ntc_status_t state;               /* NTC_BAD_ARG: not read */
    float temp_c;
    bool differ;                      /* the two readings have not agreed for BOARD_WATCH_DIFFER_S */
} board_bead_t;

typedef enum { BOARD_AIR_OK = 0, BOARD_AIR_NO_BEAD, BOARD_AIR_HOT } board_air_t;

typedef struct {
    float supply_mv, v15_v, air_c;    /* NaN: none */
    board_bead_t sink, coil;
    bool v15_out;                     /* now, or not read: no START */
    bool v15_stop;
    bool air_ready;                   /* a reading now: START needs it */
    bool air_warm;                    /* fans full */
    board_air_t air_stop;
    uint8_t cap_pct;                  /* 0 before the first reading */
    bool rim_missing;                 /* stop */
} board_watch_out_t;

typedef struct {
    float sink_s, coil_s, v15_s, air_none_s, air_hot_s, rim_s, rim_pin_s;
    board_watch_out_t out;
} board_watch_t;

void board_watch_init(board_watch_t *w);
void board_watch_step(board_watch_t *w, const board_watch_in_t *in, float dt_s);
/** U15's reading alone; differ is false. */
board_bead_t board_bead_read(bool coil, bool fresh, uint16_t code);
/** The bead's reading for everything else: the processor's, or U15's where the bead is colder than the processor can read. Differ: NaN.
 * state and temp_c are the processor's own (ntc_channel_temp_c); *cold_or_open as before. True with a temperature. */
bool board_bead_merge(const board_bead_t *u15, ntc_status_t state, float temp_c, float *out_c, bool *cold_or_open);
/** The rim bead by U15, also where the processor cannot read it (under about 92 C). mean: of 16 codes. NaN: open, or colder than about 18 C. */
float board_rim_read(float mean);
/** Why the box must not heat now, for the panel, or NULL. (The 15 V is told apart: it ends as a fan's stop does.) */
const char *board_watch_stop(const board_watch_out_t *o);
/** The 15 V adapter in words, or NULL. The board's own input lets up to about 18 V through. */
const char *board_watch_v15(const board_watch_out_t *o);
/** For the panel while cooking, or NULL. */
const char *board_watch_notice(const board_watch_out_t *o);
#endif
