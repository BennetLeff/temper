// Consumer runs just after publication. The semaphore stub must never wait.
#include <assert.h>
#include <stdbool.h>
#define TEMPER_UI_WAKE_REPLAY 1
#define xSemaphoreCreateBinaryStatic(b) (*(b) = 2)
static void event(unsigned addr);
#include "bridge.inc"

extern void mock_sm_reset(void);
extern void mock_sm_set_time(uint32_t);
extern void mock_sm_set_blower_start_permitted(bool);
extern uint32_t mock_sm_get_power_level(void);
extern void power_service_bootstrap(void);
extern void power_service_tick(void);
extern void assert_inhibited(void);
extern bool unbound_pwm(void), mock_pwm(void);
extern void mock_request(uint8_t), unbound_request(uint8_t);

extern void init_inhibited_binding(void), check_fake_pads(void);
extern void mock_sm_set_bias_good(bool);
extern bool simulated_blower(void);

enum test {
    POST, CLEAN, NO_FAN, NO_PRESS, DURING_STOP, DURING_BACK, DURING_RELEASE,
    AFTER_STOP, AFTER_BACK, AFTER_RELEASE, PULSE, LIFT, GAP, DISABLE, EXPIRE, RETRY, FAN_LOSS, BIAS_LOW
};
static enum test test_case;
static unsigned start, phase, release, inject, requested, first, withdrawn, changes;
static bool actual_post;
static unsigned seen, spacing;
static bool alternating;
static unsigned triplet[3];

static unsigned attempts, blower_checks;
bool test_pwm_generation(void)
{
    attempts++;
    return actual_post ? unbound_pwm() : mock_pwm();
}

bool thermal_blower_start_permitted(void)
{
    if (test_case == FAN_LOSS && ++blower_checks >= 2) return false;
    return simulated_blower();
}

void power_set_level(uint8_t level)
{
    if (level) {
        assert(level == 5 && !requested);
        first = bus.tick;
        requested++;
    } else if (requested && !withdrawn) {
        withdrawn = bus.tick;
    }
    mock_request(level);
    unbound_request(level);
    assert_inhibited();
}

static void event(unsigned addr)
{
    // Direction read between the two U366 post-Hall GPIO snapshots.
    if (bus.on_tick && bus.tick == inject && bus.sensor_tick && addr == 0 && micros == 490 &&
        test_case >= DURING_STOP && test_case <= DURING_RELEASE) {
        const uint8_t pins[] = {0xfc, 0xfa, 0xff};
        bus.buttons = pins[test_case - DURING_STOP];
        changes++;
    }
}

static void calls(unsigned tick)
{
    if (tick == start && test_case != NO_PRESS) bus.buttons = 0xfe;
    if (tick == release) bus.buttons = 0xff;
    if (test_case == RETRY && tick == 360) bus.buttons = 0xfb;
    if (tick == inject) {
        if (test_case == AFTER_STOP || test_case == PULSE) bus.buttons = 0xfc;
        if (test_case == AFTER_BACK) bus.buttons = 0xfa;
        if (test_case == AFTER_RELEASE) bus.buttons = 0xff;
        if (test_case == LIFT) m.x = m.y = m.z = 0;
    }
    if (tick == inject + 1) {
        if (test_case == PULSE) bus.buttons = 0xfe;
        if (test_case == GAP) bus.fail_input = true;
        if (test_case == DISABLE) button_set_enabled(BUTTON_START, false);
    }
    if (tick == inject + 2) {
        if (test_case == GAP) bus.fail_input = false;
        if (test_case == DISABLE) button_set_enabled(BUTTON_START, true);
    }
    if (tick < 300) return;
    if (!seen) {
        if (tick % 10 != phase) return;
        if (s_ui.start_frame) {
            seen = tick;
        }
    } else {
        unsigned since = tick - seen;
        if (triplet[0]) {
            if (since != triplet[0] && since != triplet[1] &&
                (since < triplet[2] || (since - triplet[2]) % 10 != 0)) return;
        } else if (alternating) {
            if (since % 20 != spacing && since % 20 != 0) return;
        } else if (since < spacing || (since - spacing) % 10 != 0) return;
    }
    if (test_case == EXPIRE && tick > inject && tick < inject + 40) return;
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    if (actual_post) {
        assert(state_machine_get_state() == STATE_FAULT);
        assert(state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
    } else if (test_case == BIAS_LOW || test_case == FAN_LOSS) {
        assert(state_machine_get_state() == (blower_checks || first ? STATE_PAN_DET : STATE_IDLE));
    } else {
        assert(state_machine_get_state() == (mock_sm_get_power_level() ? STATE_PAN_DET : STATE_IDLE));
    }
}

static unsigned run(enum test which, unsigned begin, unsigned slot, unsigned when, unsigned hold)
{
    test_case = which;
    actual_post = which == POST || which == RETRY;
    attempts = blower_checks = 0;
    start = begin;
    phase = slot;
    inject = when;
    release = begin + hold;
    seen = 0;
    requested = first = withdrawn = changes = 0;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    assert(state_machine_get_state() == (actual_post ? STATE_FAULT : STATE_IDLE));
    state_machine_set_target_temp(100.0f);
    if (which == BIAS_LOW) mock_sm_set_bias_good(false);
    if (which == NO_FAN) mock_sm_set_blower_start_permitted(false);
    run_task(release + 20, calls);
    assert(changes == (unsigned)(which >= DURING_STOP && which <= DURING_RELEASE));
    if (which == CLEAN && first) assert(seen && first >= seen);
    if (actual_post || which == NO_FAN || which == NO_PRESS) assert(!requested);
    return first;
}

int main(int argc, char **argv)
{
    spacing = 10;
    // Isolate latched faults and pending display messages across cases.
    if (argc == 2) {
        if (!strcmp(argv[1], "back")) {
            run(RETRY, 320, 0, 340, 86);
            assert(attempts > 1 && !requested);
            printf("unbound_back\tself_tests\t%u\trequests\t0\n", attempts);
        } else if (!strcmp(argv[1], "blower")) {
            run(FAN_LOSS, 320, 0, 340, 86);
            assert(blower_checks >= 3 && !requested);
            printf("blower_drop\tchecks\t%u\trequests\t0\n", blower_checks);
        } else {
            assert(!strcmp(argv[1], "bias"));
            run(BIAS_LOW, 320, 0, 340, 86);
            assert(first && withdrawn == first + 10);
            printf("bias_low\trequest\t%u\twithdraw\t%u\n", first, withdrawn);
        }
        return 0;
    }
    assert(argc == 1);
    const char *names[] = {"unbound_post", "clean", "no_blower", "no_start", "dir_stop",
        "dir_back", "dir_release", "late_stop", "late_back", "late_release", "stop_one_poll",
        "lift", "input_failure", "disable_enable", "skip_three"};
    printf("scenario\tinput_tick\trequest_tick\twithdraw_tick\tfinal_request_pct\n");
    for (unsigned i = POST; i <= EXPIRE; ++i) {
        run(i, 320, 0, 340, 86);
        printf("%s\t340\t%u\t%u\t%u\n", names[i], first, withdrawn, mock_sm_get_power_level());
    }
    unsigned accepted = run(CLEAN, 320, 0, 340, 86);
    assert(accepted);
    run(AFTER_STOP, 320, 0, accepted, 86);
    assert(first == accepted && withdrawn == first + 10);
    printf("stop_at_acceptance\t%u\t%u\t%u\t%u\n", accepted, first, withdrawn, mock_sm_get_power_level());
    for (unsigned length = 36; length <= 86; length += 25) {
        unsigned hits = 0, latest = 0;
        for (unsigned i = 320; i < 339; ++i) for (unsigned j = 0; j < 10; ++j) {
            unsigned at = run(CLEAN, i, j, 0, length);
            if (!at) continue;
            assert(at > i && at <= i + length);
            if (at - i > latest) latest = at - i;
            hits++;
        }
        printf("hold_ms\t%u\thits\t%u/190\tlatest_ms\t%u\n", length, hits, latest);
    }
    // Shift one subsequent read, then retain that phase or alternate
    // opposite timing errors. 19 press origins x 10 initial consumer phases.
    for (unsigned alternate = 0; alternate <= 1; ++alternate) {
        alternating = alternate;
        for (spacing = 6; spacing <= 15; ++spacing) {
            unsigned hits = 0, latest = 0;
            for (unsigned i = 320; i < 339; ++i) for (unsigned j = 0; j < 10; ++j) {
                unsigned at = run(CLEAN, i, j, 0, 86);
                assert(seen && seen <= i + 44);
                if (!at) continue;
                assert(at >= seen && at - seen <= 35);
                if (at - seen > latest) latest = at - seen;
                hits++;
            }
            printf("%s\t%u\thits\t%u/190\tlatest_gap_ms\t%u\n",
                   alternate ? "alternating" : "phase_step", spacing, hits, latest);
        }
    }
    unsigned captured = 0;
    for (unsigned a = 9; a <= 11; ++a) for (unsigned b = 9; b <= 11; ++b)
        for (unsigned c = 9; c <= 11; ++c) {
            triplet[0] = a;
            triplet[1] = a + b;
            triplet[2] = a + b + c;
            run(CLEAN, 320, 0, 0, 86);
            assert(seen == 340);
            if (first) ++captured;
            printf("intervals\t%u,%u,%u\trequest\t%u\tgap_ms\t%u\n",
                   a, b, c, first, first ? first - seen : 0);
        }
    printf("captured\t%u/27\n", captured);
    return 0;
}
