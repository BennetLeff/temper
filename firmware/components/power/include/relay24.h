#ifndef TEMPER_RELAY24_H
#define TEMPER_RELAY24_H
/*
 * K2: its contact feeds the 24 V supply, and with it the gate supplies and K1's coil.
 * Closed by EN_24V (GPIO46), open in reset. Pure, no HAL. One step per control tick; n21_relay_tick() gathers the inputs.
 *
 * Every start proves that the contact opens before it closes it. BUS_FAULT is the witness: the board holds it up while its 5 V
 * is missing (U14). Nothing else is needed on the board.
 *   WAIT   open. Mains without a break for OPEN_US, which is twice the supply's set-up time, so a contact that is stuck closed has
 *          raised the 24 V by then; no sign of 24 V and all checks good for GONE_US. A sign after WELD_US: the contact is bridged.
 *   RISE   closed. BUS_FAULT must clear in RISE_US. If not: open, say why, try again later (mains may still be on its way up).
 *   ON     closed until the controller stops. No ordinary stop and no other fault opens it.
 *   JUDGE  power flowed with the bridge off, RUN_EN and the PWM are low now: is it still flowing? Then open, whatever the answer.
 *   OFF    open until the next restart, and after it as long as the stored record says so.
 * Decay with K2 open, worked out from the parts: 0.7 s at most with 1000 uF inside the supply (its sheet does not say), 4.3 s if
 * K1's coil is open circuit as well. WELD_US leaves 6 s.
 */
#include <stdbool.h>
#include <stdint.h>

#define RELAY24_OPEN_US   3300000u /* PS2's data sheet: set-up 1.5 s */
#define RELAY24_GONE_US    200000u
#define RELAY24_WELD_US   6000000u
#define RELAY24_RISE_US   3300000u
#define RELAY24_BENCH_RISE_US 30000000u /* `bench`: a hand turns the supply or the mains up */
#define RELAY24_CLEAR_US   250000u /* BUS_FAULT low for this long is clear, and relay K1 has closed (n21_binding.h "Relay K1") */
#define RELAY24_LOST_US    300000u /* no mains for this long while closing: start over */
#define RELAY24_SETUP_US  1550000u /* ... for less: the supply may need its set-up time again, whatever BUS_FAULT says meanwhile */
#define RELAY24_SURGE_US 20000000u /* longest wait for a plug-in surge to bleed off the bus: it holds BUS_FAULT up as well */
#define RELAY24_JUDGE_US   300000u
#define RELAY24_RETRY_US 10000000u /* first pause; doubles up to 5 min */
#define RELAY24_RETRY_MAX_US 300000000u

typedef enum { RELAY24_WAIT = 0, RELAY24_RISE, RELAY24_ON, RELAY24_JUDGE, RELAY24_OFF } relay24_state_t;
typedef enum {
    RELAY24_FINE = 0,
    RELAY24_WELDED,   /* 24 V with K2 open. Stays until a restart */
    RELAY24_NO_24V,   /* K2 closed and no sign of the supply */
    RELAY24_BOARD     /* the bus reading is there, so the 24 V is too, but BUS_FAULT stands */
} relay24_why_t;
typedef struct {
    uint64_t now_us;
    bool mains;      /* LINE_ZC locked: it does not need the 24 V */
    bool checks;     /* everything that can be checked without the 24 V, and no power flowing */
    bool bus_fault;
    bool bus_seen;   /* the bus amplifier answers, which it cannot without the 24 V */
    bool surge;      /* it reads over its range */
    bool stuck;      /* the stuck-on fault is latched */
    bool still_on;   /* ... and stopping did not help */
    bool bench;      /* an image that does not cook (inhibited, bench): longer for the 24 V, and the pause between two tries does not grow */
} relay24_in_t;
typedef struct {     /* zero-initialise */
    relay24_state_t state;
    relay24_why_t why;
    bool begun;
    uint64_t from_us, sign_us, unchecked_us, clear_us, mains_us, close_us, retry_us;
    uint32_t pause_us, closings;
} relay24_t;

/* BUS_FAULT is up whenever the 24 V is away. It is a fault only while K2 is proven closed. */
static inline bool relay24_bus_fault_counts(relay24_state_t s) { return s == RELAY24_ON || s == RELAY24_JUDGE; }

/* Returns the level for EN_24V. */
bool relay24_step(relay24_t *, const relay24_in_t *);
#endif
