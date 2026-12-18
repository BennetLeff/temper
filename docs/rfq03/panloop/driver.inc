
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include "variant.h"
#include "../config.h"
#ifndef TEMPER_PAN_CONTROL_C1
#error C1 loop required
#endif
extern void select_input(const char *), inject_input(bool, bool);
extern unsigned checked_reads(void);
static unsigned tick, span, first_zero, first_off, positive, held;
static bool reject;

void observe_level(uint8_t level)
{
    if (!tick) return;
    if (!level && !first_zero) first_zero = tick;
    if (level && tick <= span) ++positive;
    if (reject) assert(!level);
}

int main(int argc, char **argv)
{
    assert(argc == 5);
    bool heating = !strcmp(argv[1], "heating");
    system_state_t stage = heating ? STATE_HEATING : STATE_PREHEAT;
    unsigned offset = (unsigned)atoi(argv[3]);
    span = (unsigned)atoi(argv[4]);
    reject = false;
    select_input(argv[2]);
    start(stage, 200.0f, 10u, 150.0f);
    s_hold_t = 150.0f;
    assert(heat_until_power(20u));
    run_ms(offset, hold, &s_clock);
    unsigned level = mock_sm_get_power_level();
    assert(state_machine_get_state() == stage && pan_control_is_running() && level);
    assert(s_clock % 20u == offset);
    assert(!sm_get_context()->message_pending);
    sm_get_context()->initial_pan_impedance = 5.0f;
    reject = TRIAL && strcmp(argv[2], "absent");
    unsigned last = reject ? MESSAGE_DISPLAY_TIME_MS / 10u + 1u : span + 1u;
    for (tick = 1; tick <= last; ++tick) {
        inject_input(tick <= span, false);
        run_ms(10u, hold, &s_clock);
        if (!pan_control_is_running() && !first_off) first_off = tick;
        assert(state_machine_get_fault() == FAULT_NONE);
        if (tick <= span && mock_sm_get_power_level()) ++held;
        if (reject) {
            assert(!mock_sm_get_power_level() && !pan_control_is_running());
            if (tick < last) {
                assert(sm_get_context()->message_pending);
                assert(sm_get_context()->message_next_state == STATE_COOLDOWN);
            } else assert(state_machine_get_state() == STATE_COOLDOWN);
        }
    }
    unsigned reads = checked_reads();
    if (reject) {
        assert(reads == 1 && !positive && first_zero == 1 && first_off == 1 && !held);
    } else {
        assert(reads == span);
        unsigned expected = heating ? (span > PAN_DEBOUNCE_COUNT ? 11 : 0) : 1;
        assert(first_zero == expected && first_off == expected);
        assert(held == (heating ? (span < 11 ? span : 10) : 0));
        assert(state_machine_get_state() == (expected ? STATE_PREHEAT : STATE_HEATING));
    }
    printf("%s\t%s\t%s\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%s\n",
           TRIAL ? "trial" : "prior", argv[1], argv[2], offset, span, level, reads,
           positive, first_zero, first_off, held, state_machine_get_state_string(state_machine_get_state()));
    return 0;
}
