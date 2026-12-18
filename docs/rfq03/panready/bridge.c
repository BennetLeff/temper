#include <stdlib.h>
#include "handoff.inc"
#include "../main/state_handlers.h"
#include "../config.h"
#include "variant.h"
extern void choose_pan(unsigned);
extern void verify_pan(unsigned);
extern unsigned checks;
static unsigned mode, preheat, returned, delay;
static bool profile, deny;

static void calls(unsigned tick)
{
    if (!profile && tick == 320) bus.buttons = 0xfe;
    if (tick == 341) bus.buttons = 0xff;
    if (tick < 300 || tick % 10 || (tick > 340 && tick < 340 + delay)) return;
    mock_sm_set_time((uint32_t)clock_ms);
    if (profile && tick == 340) state_machine_start_profile(profile_get_simmer());
    else state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    system_state_t st = state_machine_get_state();
    if (!mode) {
        assert(st == STATE_FAULT && state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
        return;
    }
    assert(state_machine_get_fault() == FAULT_NONE);
    if (tick == 340 && deny) {
        assert(sm_get_context()->message_pending && !sm_get_context()->profile.active);
        assert(!sm_get_context()->pan_detect_confidence && !sm_get_context()->countdown_timer_ms);
    }
    if (tick == 340 && profile && !deny) assert(sm_get_context()->profile.active);
    if (st == STATE_PREHEAT) {
        assert(mode == 1 && !preheat);
        preheat = tick;
    } else if (st == STATE_IDLE) {
        if (tick >= 340 && !returned) returned = tick;
    } else assert(st == STATE_PAN_DET && tick >= 340);
}

int main(int argc, char **argv)
{
    assert(argc == 4);
    const char *label[] = {"unbound_post","mock_present","native_default","dummy_timer","dummy_handles"};
    for (mode = 0; mode < 5; ++mode) if (!strcmp(label[mode],argv[2])) break;
    assert(mode < 5);
    profile = !strcmp(argv[1], "profile");
    delay = (unsigned)atoi(argv[3]);
    deny = GUARDED && (mode == 2 || mode == 3);
    actual_post = mode == 0;
    test_case = actual_post ? POST : CLEAN;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    choose_pan(mode);
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    state_machine_set_target_temp(100.0f);
    run_task(mode == 1 ? 361 + delay : 2351 + delay, calls);
    assert(requested == (mode && !deny));
    assert(first == (requested ? 340u : 0u));
    if (!mode) assert(!checks && !withdrawn && !returned);
    if (mode == 1) assert(preheat == 360 + delay && checks == 3 && !withdrawn);
    if (mode >= 2) {
        assert(checks == !deny && !preheat);
        assert(withdrawn == (deny ? 0 : first + delay));
        assert(returned == 340 + MESSAGE_DISPLAY_TIME_MS + (deny ? 0 : delay));
        assert(!sm_get_context()->profile.active);
    }
    printf("%s\t%s\t%s\t%u\t%u\t%u\t%u\t%u", GUARDED ? "trial" : "prior",
           argv[1], label[mode], delay, first, withdrawn, returned, preheat);
    verify_pan(mode);
}
