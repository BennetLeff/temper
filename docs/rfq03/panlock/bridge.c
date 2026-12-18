#include <stdlib.h>
#include "handoff.inc"
#include "../main/state_handlers.h"
#include "../config.h"
#include "variant.h"
extern void choose_pan(unsigned);
extern void verify_pan(unsigned);
extern bool power_service_pan_pulse_supported(void);
extern bool pan_detect_has_inputs(void);
extern unsigned checks;

enum scenario { UNBOUND_POST, MOCK_PRESENT, NATIVE_DEFAULT, DUMMY_TIMER, DUMMY_HANDLES,
                LATCHED, LOSS_BEFORE, LOSS_AFTER, COUNT };
static unsigned mode, preheat, returned, delay;
static bool profile, deny;
bool offered;

static void calls(unsigned tick)
{
    if (!profile && tick == 320) bus.buttons = 0xfe;
    if (tick == 341) bus.buttons = 0xff;
    if (tick < 300 || tick % 10 || (tick > 340 && tick < 340 + delay)) return;
    mock_sm_set_time((uint32_t)clock_ms);
    if (tick == 340 && mode == LOSS_BEFORE) {
        assert(pan_detect_has_inputs());
        offered = false;
    }
    if (mode == LATCHED && tick == 340 + delay) {
        assert(sm_get_context()->message_pending);
        state_machine_report_latched_fault(FAULT_PROBE_OPEN);
    }
    if (profile && tick == 340) state_machine_start_profile(profile_get_simmer());
    else state_machine_update();
    if (tick == 340 && mode == LOSS_AFTER) {
        assert(requested && pan_detect_has_inputs());
        offered = false;
        assert(!pan_detect_has_inputs());
    }
    power_service_tick();
    assert(!power_service_pan_pulse_supported());
    assert_inhibited();
    check_fake_pads();
    system_state_t st = state_machine_get_state();
    if (actual_post) {
        assert(st == STATE_FAULT && state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
        return;
    }
    if (mode == LATCHED && tick >= 340 + delay) {
        assert(st == STATE_FAULT && state_machine_get_fault() == FAULT_PROBE_OPEN);
        assert(!sm_get_context()->message_pending);
        return;
    }
    assert(state_machine_get_fault() == FAULT_NONE);
    if (tick == 340 && deny) {
        assert(sm_get_context()->message_pending && !sm_get_context()->profile.active);
        assert(!sm_get_context()->pan_detect_confidence && !sm_get_context()->countdown_timer_ms);
        assert(sm_get_context()->initial_pan_impedance == 0.0f);
    }
    if (tick == 340 && profile && !deny) assert(sm_get_context()->profile.active);
    if (st == STATE_PREHEAT) {
        assert(mode == MOCK_PRESENT && !preheat);
        preheat = tick;
    } else if (st == STATE_IDLE) {
        if (tick >= 340 && !returned) returned = tick;
    } else assert(st == STATE_PAN_DET && tick >= 340);
}

int main(int argc, char **argv)
{
    assert(argc == 4);
    const char *label[] = {"unbound_post","mock_present","native_default","dummy_timer",
                           "dummy_handles","latched","loss_before","loss_after"};
    for (mode = 0; mode < COUNT; ++mode) if (!strcmp(label[mode],argv[2])) break;
    assert(mode < COUNT);
    profile = !strcmp(argv[1], "profile");
    delay = (unsigned)atoi(argv[3]);
    offered = CONTROL;
    actual_post = mode == UNBOUND_POST;
    deny = !actual_post && (!CONTROL || mode == NATIVE_DEFAULT || mode == DUMMY_TIMER || mode == LOSS_BEFORE);
    test_case = actual_post ? POST : CLEAN;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    unsigned inputs = mode > DUMMY_HANDLES ? DUMMY_HANDLES : mode;
    choose_pan(inputs);
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    state_machine_set_target_temp(100.0f);
    bool positive = mode == MOCK_PRESENT && !deny;
    run_task(positive ? 361 + delay : 2351 + delay, calls);
    assert(requested == (!actual_post && !deny));
    assert(first == (requested ? 340u : 0u));
    if (actual_post || mode == LATCHED) assert(!checks && !withdrawn && !returned && !preheat);
    else if (positive) assert(preheat == 360 + delay && checks == 3 && !withdrawn);
    else {
        assert(checks == !deny && !preheat);
        assert(withdrawn == (deny ? 0 : first + delay));
        assert(returned == 340 + MESSAGE_DISPLAY_TIME_MS + (deny ? 0 : delay));
        assert(!sm_get_context()->profile.active);
    }
    printf("%s\t%s\t%s\t%u\t%u\t%u\t%u\t%u", CONTROL ? "control" : "native",
           argv[1], label[mode], delay, first, withdrawn, returned, preheat);
    verify_pan(inputs);
}
