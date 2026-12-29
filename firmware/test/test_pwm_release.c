/* pwm_release.h against a model of the timer, the two force registers and the raw waveforms of n21_hw_esp32.c.
 * The rule: every turn-off command the controller's flip-flops can see must end a whole half period that BOTH legs drove. */
#include "pwm_release.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

typedef struct {
    uint32_t period, dead, count, cost, now, reg[2], act[2]; /* act: levels in force now (bits 6 to 9) */
    unsigned on[4], bad, dry, turn_offs, writes, stall_after;     /* on: ticks each pad has been high */
    bool was[4], split, stuck, resumes;                      /* resumes: a freed pad takes its level at once, else at its next event */
    bool raw[2];
    int freed_at[2];
    bool q3; unsigned first;                                 /* the first pads that were high together, bits HA LA HB LB */
} m_t;
static m_t M;
enum { HA, LA, HB, LB };

static void latch_force(unsigned leg) { if (M.act[leg] && !(M.reg[leg] & 0x3C0u)) { M.freed_at[leg] = (int)M.now; if (!M.resumes) M.raw[leg] = !pwm_leg_high_first(leg, M.q3); } M.act[leg] = M.reg[leg] & 0x3C0u; }
static void tick(void)
{
    if (M.stuck) return;
    M.now++;
    if (++M.count >= M.period) {
        M.count = 0;
        for (unsigned l = 0; l < 2; l++) { if (M.reg[l] & 1u) latch_force(l); M.raw[l] = pwm_leg_high_first(l, M.q3); }
    } else if (M.count == M.period / 2) { for (unsigned l = 0; l < 2; l++) M.raw[l] = !pwm_leg_high_first(l, M.q3); }
    bool in_dead = M.count % (M.period / 2) < M.dead, pad[4];
    for (unsigned l = 0; l < 2; l++) {
        bool a = M.act[l] >> 6 & 1u ? false : M.raw[l], b = M.act[l] >> 8 & 2u ? true : M.raw[l];
        pad[2 * l] = a && !in_dead; pad[2 * l + 1] = !b && !in_dead;
    }
    assert(!(pad[HA] && pad[LA]) && !(pad[HB] && pad[LB]));
    if (!M.first) for (unsigned k = 0; k < 4; k++) M.first |= (unsigned)pad[k] << k;
    /* leg A's turn-offs are the ones sampled */
    for (unsigned k = 0; k < 2; k++)
        if (M.was[k] && !pad[k]) {
            M.turn_offs++;
            if (!M.on[k == HA ? LB : HB]) M.dry++;            /* the far leg never drove: no current at all */
            if (M.on[k] + 1 < M.period / 2 - M.dead || M.on[k == HA ? LB : HB] + 1 < M.period / 2 - M.dead) M.bad++;
        }
    for (unsigned k = 0; k < 4; k++) { if (pad[k]) M.on[k] = M.was[k] ? M.on[k] + 1 : 1; else if (!in_dead) M.on[k] = 0; M.was[k] = pad[k]; }
}
static void spend(void) { for (uint32_t k = 0; k < M.cost; k++) tick(); }
static uint32_t f_count(void *c) { (void)c; spend(); return M.count; }
static uint32_t f_read(void *c, unsigned l) { (void)c; spend(); return M.reg[l]; }
static void f_write(void *c, unsigned l, uint32_t v)
{
    (void)c;
    spend();
    M.reg[l] = v; M.writes++;
    if (!(v & 0x3Fu)) latch_force(l);
    if (M.stall_after == M.writes) for (uint32_t k = 0; k < M.period - 200; k++) tick(); /* the core held up between the writes */
}
static const pwm_release_ops_t OPS = {f_count, f_read, f_write, 0};

static bool Q3_FIRST;
static void reset(uint32_t period, uint32_t at, uint32_t cost, bool resumes)
{
    M = (m_t){.period = period, .dead = 41, .count = at, .cost = cost, .resumes = resumes, .freed_at = {-1, -1}};
    for (unsigned l = 0; l < 2; l++) { M.reg[l] = PWM_FORCED_OFF | 0xA5000000u; M.act[l] = PWM_FORCED_OFF; }
    M.q3 = Q3_FIRST;
    M.raw[0] = (at < period / 2) != M.q3; M.raw[1] = !M.raw[0];
}
static void run_on(void) { for (uint32_t k = 0; k < 4 * M.period; k++) tick(); }

/* What hw_pwm_outputs did before: HA, HB, LA, LB, each at once. */
static void one_by_one(void)
{
    static const unsigned order[4] = {HA, HB, LA, LB};
    for (unsigned k = 0; k < 4; k++) {
        unsigned l = order[k] / 2, low = order[k] % 2;
        spend();
        M.reg[l] &= ~(0x3Fu | (low ? 0x300u : 0xC0u));
        uint32_t keep = M.act[l] & (low ? 0xC0u : 0x300u);
        if (!M.resumes) M.raw[l] = !pwm_leg_high_first(l, M.q3);
        M.act[l] = keep;
    }
}

static bool off(void) { return M.act[0] == PWM_FORCED_OFF && M.act[1] == PWM_FORCED_OFF && !(M.reg[0] & 0x3Fu) && !(M.reg[1] & 0x3Fu); }

int main(void)
{
    static const uint32_t PERIOD[] = {1334, 1600, 2286}; /* 60, 50, 35 kHz */
    unsigned old_bad = 0, old_dry = 0, old_n = 0, runs = 0;
    for (unsigned q = 0; q < 2; q++) for (unsigned p = 0; p < 3; p++)
        for (uint32_t at = 0; at < PERIOD[p]; at += 3)
            for (unsigned r = 0; r < 2; r++) {
                Q3_FIRST = q;
                for (uint32_t cost = 8; cost <= 80; cost += 24) { /* 0.1 to 1 us an access */
                    reset(PERIOD[p], at, cost, r);
                    assert(pwm_release_at_zero(&OPS, M.period));
                    assert(M.freed_at[0] > 0 && M.freed_at[0] == M.freed_at[1]);           /* one zero for both */
                    assert(!(M.act[0] | M.act[1]) && (M.reg[0] & ~PWM_FORCE_MASK) == 0xA5000000u); /* out; other bits kept */
                    assert(M.now <= 2 * M.period + 6 * cost);                              /* interrupts are off so long */
                    run_on();
                    assert(M.turn_offs >= 6 && !M.bad);
                    assert(M.first == (q ? 1u << HB | 1u << LA : 1u << HA | 1u << LB)); /* the way the current goes first */
                    runs++;
                }
                reset(PERIOD[p], at, 40, r);
                one_by_one();
                run_on();
                old_bad += M.bad != 0;
                old_dry += M.dry != 0;
                old_n++;
            }
    assert(old_bad > old_n / 2 && old_dry > old_n / 50); /* the model does see what was wrong */

    Q3_FIRST = false;
    /* Refusals. The caller then forces the pads off. */
    reset(1600, 100, 20, true); M.stall_after = 1;
    assert(!pwm_release_at_zero(&OPS, 1600) && off());               /* a zero between the two writes */
    reset(1600, 100, 20, true); M.stuck = true;
    assert(!pwm_release_at_zero(&OPS, 1600) && off());               /* timer stopped, early in the period */
    reset(1600, 1500, 20, true); M.stuck = true;
    assert(!pwm_release_at_zero(&OPS, 1600) && !M.writes);           /* and late: nothing written */
    reset(1600, 100, 20, true); M.reg[1] = 0;
    assert(!pwm_release_at_zero(&OPS, 1600) && !M.writes);           /* not this bridge's operator */
    reset(960, 100, 20, true);
    assert(!pwm_release_at_zero(&OPS, 960) && !M.writes);
    printf("pwm_release: %u releases, all whole first pulses, half of them the other way round; one pad after another, 0.5 us a call: %.0f %% of %u start on part of a pulse, "
           "%.1f %% have a sampled turn-off with no current at all\n", runs, 100.0 * old_bad / old_n, old_n, 100.0 * old_dry / old_n);
    return 0;
}
