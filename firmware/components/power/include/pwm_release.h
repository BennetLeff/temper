/* Release of the four bridge pads together, at a zero of the PWM timer.
 *
 * The controller's capacitive-mode flip-flops sample the tank current at every turn-off command, and one wrong sample
 * latches PERMIT off until the operator resets it. Releasing the pads one call after another, anywhere in the period,
 * makes such a sample by itself:
 *   - a pad released just before its own turn-off gives a sliver of a pulse, too short to turn the current round;
 *   - a zero (or half) of the timer between two calls gives one leg a period without the other: a turn-off at no current.
 * Released together at a timer zero, the first pulse is a whole one.
 *
 * Pure: the register access is the caller's. Call with interrupts off on this core; bounded by PWM_RELEASE_POLLS. */
#pragma once
#include <stdbool.h>
#include <stdint.h>

/* ESP32-S3 MCPWM_GENn_FORCE, bits 0 to 9 (soc/mcpwm_struct.h): update method, then the forced level of A and of B. */
#define PWM_FORCE_MASK      0x3FFu
#define PWM_FORCED_OFF      (1u << 6 | 2u << 8) /* now; A (high side) low, B (low side, inverted) high: both pads low */
#define PWM_FREE_AT_ZERO    1u                  /* at the timer's zero; neither forced */
#define PWM_RELEASE_GUARD   480u                /* ticks (6 us at 80 MHz) kept between the two writes and the next zero */
#define PWM_RELEASE_POLLS   4000u

/* Which leg's raw waveform is high in the first half of the timer's period; the other one is high in the second half. The first pulse after a
 * release goes from this leg's upper transistor to the other leg's lower one: Q2 and Q6, or (q3) Q5 and Q3. Each leg's two pads come from its
 * one raw waveform through the dead-time stage, so they cannot meet either way. */
static inline bool pwm_leg_high_first(unsigned leg, bool q3) { return (leg == 0u) != q3; }

typedef struct {
    uint32_t (*count)(void *);                       /* timer value, 0 to period - 1, counting up */
    uint32_t (*read_force)(void *, unsigned leg);
    void (*write_force)(void *, unsigned leg, uint32_t);
    void *ctx;
} pwm_release_ops_t;

/* true: both legs are running, from the same timer zero, which has passed. false: they are forced off again; the caller must
 * still do its own. */
static inline bool pwm_release_at_zero(const pwm_release_ops_t *o, uint32_t period)
{
    if (period <= 2u * PWM_RELEASE_GUARD) return false;
    for (unsigned leg = 0; leg < 2u; leg++)
        if ((o->read_force(o->ctx, leg) & PWM_FORCE_MASK) != PWM_FORCED_OFF) return false;
    uint32_t at = o->count(o->ctx);
    unsigned n = 0;
    while (at + PWM_RELEASE_GUARD > period) {
        if (++n > PWM_RELEASE_POLLS) return false;
        at = o->count(o->ctx);
    }
    for (unsigned leg = 0; leg < 2u; leg++)
        o->write_force(o->ctx, leg, (o->read_force(o->ctx, leg) & ~PWM_FORCE_MASK) | PWM_FREE_AT_ZERO);
    uint32_t was = o->count(o->ctx);
    for (n = 0; was >= at && n < PWM_RELEASE_POLLS; n++) { /* was < at: a zero between the writes, the legs may be a period apart */
        uint32_t now = o->count(o->ctx);
        if (now < was) return true;
        was = now;
    }
    /* Split, or the timer stands still. One word a leg, so that nothing is free for a moment. */
    for (unsigned leg = 0; leg < 2u; leg++)
        o->write_force(o->ctx, leg, (o->read_force(o->ctx, leg) & ~PWM_FORCE_MASK) | PWM_FORCED_OFF);
    return false;
}
