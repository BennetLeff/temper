// Reuse the U381 peripheral and unbound power fixtures, but script a real
// button retry after partial detection, then vary the fan-permission sample.
#include <assert.h>
#include <stdbool.h>
#define TEMPER_UI_WAKE_REPLAY 1
#define xSemaphoreCreateBinaryStatic(b) (*(b) = 2)
static void event(unsigned addr) { (void)addr; }
#include "bridge.inc"
#include "state_handlers.h"
#include "../config.h"

extern void mock_sm_reset(void), mock_sm_set_time(uint32_t), set_pan(bool);
extern void power_service_bootstrap(void), power_service_tick(void);
extern void assert_inhibited(void), init_inhibited_binding(void), check_fake_pads(void);
extern bool unbound_pwm(void), mock_pwm(void);
extern void mock_request(uint8_t), unbound_request(uint8_t);

enum route { BUTTON, PROFILE, FORCE };
enum loss { ON_ENTRY, PERSIST, GOOD, UNBOUND };
enum { FIRST = 340, RETRY = 440, RELEASE = 2530, FRESH = 2600 };
static enum route route;
static enum loss loss;
static bool fixed;
static int prior;
static unsigned width;
static unsigned requests, denied, preheat, recovered, retry_checks, good_request;
static const cooking_profile_t recipe = {.name = "trial", .num_stages = 1,
                                          .stages = {{.target_temp = 100.0f}}};

bool test_pwm_generation(void) { return loss == UNBOUND ? unbound_pwm() : mock_pwm(); }

bool thermal_blower_start_permitted(void)
{
    if (loss == GOOD || bus.tick < RETRY || bus.tick >= RELEASE) return true;
    unsigned first_entry = route == BUTTON ? 2u : 1u;
    if (++retry_checks == first_entry) {
        assert(state_machine_get_state() == STATE_PAN_DET);
        denied = bus.tick;
        return false;
    }
    return !denied || loss != PERSIST;
}

void power_set_level(uint8_t level)
{
    if (level) {
        assert(level == 5 && (!denied || bus.tick >= FRESH));
        requests++;
        if (bus.tick >= FRESH) good_request = bus.tick;
    }
    mock_request(level);
    unbound_request(level);
    assert_inhibited();
}

static void step(unsigned tick)
{
    if (tick == 320 && prior >= 0) bus.buttons = 0xfe;
    if (prior >= 0 && tick == FIRST + 10u * (unsigned)prior) bus.buttons = 0xfc;
    if (prior >= 0 && tick == FIRST + 10u * (unsigned)prior + width) bus.buttons = 0xff;
    if (tick == RETRY && route == BUTTON) bus.buttons = 0xfe;
    if (tick == RELEASE) bus.buttons = 0xff;
    if (tick == FRESH) bus.buttons = 0xfe;
    if (tick < 300 || tick % 10 || preheat) return;
    mock_sm_set_time((uint32_t)clock_ms);
    set_pan(tick < RELEASE);
    if (tick == RETRY && route != BUTTON) {
        if (route == PROFILE) state_machine_start_profile(&recipe);
        else state_machine_force_state(STATE_PAN_DET);
    } else state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    system_state_t state = state_machine_get_state();
    if (loss == UNBOUND) {
        assert(state == STATE_FAULT && state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
        return;
    }
    assert(state == STATE_IDLE || state == STATE_PAN_DET || state == STATE_PREHEAT);
    if (tick == FIRST && prior >= 0) assert(state == STATE_PAN_DET && requests == 1);
    if (tick == 400) {
        assert(state == STATE_IDLE);
        assert(sm_get_context()->pan_detect_confidence == (prior < 0 ? 0 : prior));
    }
    if (state == STATE_PREHEAT) preheat = tick;
    if (denied && fixed && tick < FRESH) {
        assert(sm_get_context()->pan_detect_confidence == 0);
        assert(sm_get_context()->countdown_timer_ms == 0);
        assert(!sm_get_context()->profile.active);
        if (tick < denied + MESSAGE_DISPLAY_TIME_MS) {
            assert(sm_get_context()->message_pending && sm_get_context()->message_next_state == STATE_IDLE);
        } else assert(state == STATE_IDLE);
    }
    if (denied && state == STATE_IDLE && !recovered) recovered = tick;
}

static void run(void)
{
    requests = denied = preheat = recovered = retry_checks = good_request = 0;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    state_machine_set_target_temp(100.0f);
    run_task(FRESH + 90, step);
    if (loss == UNBOUND) {
        assert(!requests && !preheat);
    } else if (width > 10 && route != BUTTON && loss == ON_ENTRY && !fixed) {
        // A held Stop is sampled again after cancellation. A profile call
        // doesn't consume the pending Stop, so the next check returns to IDLE.
        assert(denied == RETRY && recovered == RETRY + 10);
        assert(!preheat && good_request > FRESH && requests == 2);
    } else if (loss == GOOD) {
        assert(!denied && preheat && requests == (unsigned)(1 + (prior >= 0)));
    } else {
        assert(denied >= RETRY && denied <= RETRY + 50);
        if (fixed) {
            assert(!preheat && recovered == denied + MESSAGE_DISPLAY_TIME_MS);
            assert(good_request > FRESH && requests == (unsigned)(1 + (prior >= 0)));
        } else if (loss == ON_ENTRY && prior >= 0) {
            assert(preheat == denied + 10 * (PAN_CONFIDENCE_REQUIRED - prior));
            assert(requests == 1 && !good_request);
        } else assert(!preheat);
    }
    const char *paths[] = {"button", "profile", "force"};
    const char *supplies[] = {"entry", "persistent", "available", "unbound_POST"};
    printf("%s\t%s\t%s\t%d\t%u\t%u\t%u\t%u\t%u\t%u\n", fixed ? "fixed" : "base",
           paths[route], supplies[loss], prior, prior < 0 ? 0 : width, denied, preheat, recovered, good_request, requests);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    fixed = !strcmp(argv[1], "fixed");
    if (!fixed) puts("mode\tpath\tblower\tprevious_hits\tstop_polls\tdenial\tpreheat\tidle\tfresh_request\trequests");
    width = 1;
    for (route = BUTTON; route <= FORCE; route++)
        for (loss = ON_ENTRY; loss <= GOOD; loss++)
            for (prior = -1; prior < 3; prior++) run();
    width = 15;
    loss = ON_ENTRY;
    for (route = BUTTON; route <= FORCE; route++)
        for (prior = 0; prior < 3; prior++) run();
    route = BUTTON;
    loss = UNBOUND;
    prior = -1;
    run();
    return 0;
}
