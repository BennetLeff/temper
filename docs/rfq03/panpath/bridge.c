#include "handoff.inc"
#include "../main/state_handlers.h"
#include "../config.h"
extern void choose_pan(unsigned);
extern void verify_pan(unsigned);
extern unsigned checks;
static unsigned mode, preheat, returned;
static void calls(unsigned tick)
{
    if (tick == 320) bus.buttons = 0xfe;
    if (tick < 300 || tick % 10) return;
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    system_state_t st = state_machine_get_state();
    if (!mode) {
        assert(st == STATE_FAULT && state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
    } else if (st == STATE_PREHEAT) {
        assert(mode == 1 && !preheat);
        preheat = tick;
    } else if (st == STATE_IDLE) {
        if (tick >= 340 && !returned) returned = tick;
    } else {
        assert(st == STATE_PAN_DET && tick >= 340);
        if (mode >= 2) assert(sm_get_context()->pan_detect_confidence == 0);
    }
}
int main(int argc, char **argv)
{
    assert(argc == 2);
    const char *label[] = {"unbound_post","mock_present","native_default","dummy_timer","dummy_handles"};
    for (mode = 0; mode < 5; ++mode) if (!strcmp(label[mode],argv[1])) break;
    assert(mode < 5);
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
    assert(state_machine_get_state() == (actual_post ? STATE_FAULT : STATE_IDLE));
    state_machine_set_target_temp(100.0f);
    run_task(mode == 1 ? 371 : (mode == 0 ? 421 : 7391),calls);
    assert(requested == !actual_post && first == (mode ? 340u : 0u));
    if (!mode) assert(!checks && !withdrawn);
    if (mode == 1) assert(preheat == first + 10 * PAN_CONFIDENCE_REQUIRED &&
                           checks == PAN_CONFIDENCE_REQUIRED && !withdrawn);
    if (mode >= 2) {
        assert(withdrawn == first + PAN_DETECT_TIMEOUT_MS + 10);
        assert(returned == withdrawn + MESSAGE_DISPLAY_TIME_MS);
        assert(!preheat && checks == (withdrawn-first)/10);
    }
    printf("%s\t%u\t%u\t%u\t%u", label[mode], first, preheat, withdrawn, returned);
    verify_pan(mode);
    return 0;
}
