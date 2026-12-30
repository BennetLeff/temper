#ifndef TEMPER_EDGE_SHOT_H
#define TEMPER_EDGE_SHOT_H
/*
 * One hard switching edge on purpose, for EDGE-TEST.md step 2. Only the image "bench-edge" (Kconfig TEMPER_BENCH_EDGE) holds this.
 * Pure part, host-tested by test/test_edge_shot.c; the checks before a shot are n21_edge_fire() in n21_binding.c, the pads edge_hw_esp32.inc.
 *
 * A double pulse. Two of the four transistors stay off for the whole shot, whatever happens:
 *
 *   under test | stays on | carries the pause | never on
 *   Q2 (A high)| Q6       | Q3's body diode   | Q3, Q5
 *   Q3 (A low) | Q5       | Q2's body diode   | Q2, Q6
 *   Q5 (B high)| Q3       | Q6's body diode   | Q6, Q2
 *   Q6 (B low) | Q2       | Q5's body diode   | Q5, Q3
 *
 *   stays on    ____|-------------------------------------|____
 *   under test  ____________|--first--|_________|-second--|____
 *               idle   lead               pause            end: all four off, the coil empties into the bus
 *
 * No leg ever has both its transistors commanded, so no overlap of commands can short one. The sums: hardware/cooker-set/tank/edge_pulse.py.
 */
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { EDGE_HA, EDGE_LA, EDGE_HB, EDGE_LB, EDGE_PADS };     /* Q2, Q3, Q5, Q6: J4.5 to J4.8 */
#define EDGE_PERMIT EDGE_PADS                               /* the bit after the pads in edge_seen_t */

typedef struct {
    uint8_t pad;                /* EDGE_HA..EDGE_LB: the one under test */
    uint8_t volt, amp;          /* rows of EDGE_VOLT, EDGE_AMP */
} edge_order_t;

/* Offered: 50 V at 0, 10, 20 A and 100 V at 0 A. Nothing else has a plan: from 100 V and 10 A on the models do not finish the turn-on, and the
 * partner's body diode is driven past its 70 V/ns (gate check 3, 2026-12-30). More only with a new look at that check. */
#define EDGE_VOLTS 2u
#define EDGE_AMPS  3u
extern const uint16_t EDGE_VOLT[EDGE_VOLTS];                /* 50, 100 V true bus */
extern const uint8_t  EDGE_AMP[EDGE_AMPS];                  /* 0, 10, 20 A through the 20 uH air coil */
bool edge_offered(const edge_order_t *);

typedef struct {
    uint8_t pad, on;            /* under test; stays on */
    uint32_t idle_ns, lead_ns, first_ns, pause_ns, second_ns;   /* first_ns 0: no current, the second pulse alone */
} edge_plan_t;

/* Hard limits, checked on every plan apart from the table. */
#define EDGE_FIRST_MAX_NS   9000u
#define EDGE_SECOND_MAX_NS  1500u
#define EDGE_ON_MAX_NS      24000u      /* the transistor that stays on */
#define EDGE_PAUSE_MIN_NS   2000u       /* the one under test is off for sure, its partner's diode carries */
#define EDGE_FIRST_MIN_NS   1500u       /* a shorter one could end before the stand-in at J4.13 is up, and trip the direction detector */
#define EDGE_LEAD_MIN_NS    5000u
#define EDGE_WAIT_US        10000000u   /* between two shots, and after a restart */
#define EDGE_LINE_QUIET_US  2000000u    /* no edge from the mains' zero detector for so long */
#define EDGE_GUARD_MS       50u         /* everything off by the timer task, whatever else hangs */
#define EDGE_BUS_TOL        0.10f
#define EDGE_BUS_MAX_V      110.0f      /* over it no shot, whatever was typed: 100 V and its 10 %. 120 V of mains make 170 V */
#define EDGE_BUS_DEAD_V     25.0f       /* under it: a hand may have been at the coil; and no mains, which hold the bus near 170 V */
#define EDGE_BUS_GAP_US     100000u     /* the bus unread for so long: as if it had been dead */

bool edge_plan(const edge_order_t *, edge_plan_t *);        /* false: not offered, *plan cleared */
bool edge_plan_ok(const edge_plan_t *);
uint32_t edge_on_ns(const edge_plan_t *);                   /* how long the one that stays on is on */

/* The console's line: "edge q2 50 0 CONFIRM", exactly so. */
bool edge_parse(const char *line, bool overflow, edge_order_t *);

/* From the bottom up: 50 V at 0, 10, 20 A, then 100 V at 0 A. A shot is allowed once the same bus with the next lower
 * current, and the next lower bus with 20 A, went well since the bus was last down. So a wrong coil shows itself, or trips the board, at 50 V.
 * Any of the four transistors counts: the coil is the same. A coil changed with the bus up is not noticed by anything. */
typedef struct { uint16_t done; } edge_ladder_t;
bool edge_ladder_allows(const edge_ladder_t *, const edge_order_t *);
void edge_ladder_done(edge_ladder_t *, const edge_order_t *);

/* Words for the pulse hardware, 80 MHz: bit 15 and 31 the level, 15 bits of ticks each, as an RMT symbol. pad: any of the four; 0 words
 * for the two that stay off. The last level is low. */
#define EDGE_WORDS_MAX 8u
#define EDGE_TICKS_PER_US 80u
size_t edge_words(const edge_plan_t *, uint8_t pad, uint32_t words[EDGE_WORDS_MAX]);

/* What the pads and PERMIT really did, read back during the shot: one entry per change. bit EDGE_HA..EDGE_LB, EDGE_PERMIT. */
#define EDGE_SEEN_MAX 24u
#define EDGE_SEEN_TOL_NS 300u
#define EDGE_LOOK_MAX_NS 200u   /* the slowest look allowed; a slower one says nothing. Every time in the record is late by up to one look */
typedef struct {
    uint16_t n;
    uint32_t slowest_ns;        /* longest time between two looks */
    bool full;                  /* more changes than fit */
    uint32_t ns[EDGE_SEEN_MAX]; /* since the first look; ns[0] = 0 */
    uint8_t lines[EDGE_SEEN_MAX];
} edge_seen_t;
typedef enum {
    EDGE_AS_ORDERED = 0,
    EDGE_NOT_SEEN,      /* the look began too late, was too slow or was interrupted: says nothing about the pads */
    EDGE_WRONG,         /* a pad did something else than ordered, or PERMIT was up in a trial */
    EDGE_CUT,           /* live: PERMIT fell before the look ended. The board's own trip or the direction detector */
} edge_verdict_t;
/* live false: the trial with PERMIT low. *cut_ns: when PERMIT fell, from the first rise of the one that stays on. */
edge_verdict_t edge_judge(const edge_plan_t *, bool live, const edge_seen_t *, uint32_t *cut_ns);

typedef enum {
    EDGE_FIRED = 0,
    EDGE_NO_IMAGE_STATE, EDGE_NO_FAULT, EDGE_NO_WAIT, EDGE_NO_LADDER, EDGE_NO_MAINS, EDGE_NO_LINE_SENSE, EDGE_NO_BUS, EDGE_NO_HIGH_BUS, EDGE_NO_INTERLOCK,
    EDGE_NO_TRIAL, EDGE_NO_DEAD_BUS, EDGE_NO_START, EDGE_FIRED_UNSEEN, EDGE_FIRED_CUT, EDGE_FIRED_WRONG,
} edge_result_t;
const char *edge_result_name(edge_result_t);
#endif
