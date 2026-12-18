// U410's bus return hook. A model of GP1 interrupt-on-mismatch, not an ISR.
#include <stdint.h>
#include <stdbool.h>
static bool skip_poll(unsigned tick) { (void)tick; return false; }
static bool inject_fault(unsigned reg, uint8_t *value);
#include "handoff.inc"
#include "../main/state_handlers.h"

enum trial_case {
    HEALTHY, NONE, TOO_SHORT, MINIMUM, STUCK, FLAG_ONLY, GPIO_ONLY,
    CORRUPT_BOTH, BAD_POLL, RECOVER, FRESH, EXPIRED, PROFILE, POST_OK, POST_STUCK, FALSE_RELEASE,
    FALLBACK, COMMON, FALSE_BACK, FALSE_FLAG, BAD_READ, COUNT
};
enum { STOP = 2, BACK = 4 };
static bool active, proof;
static unsigned origin, accept_at, observed, flags, faults, back_reads;
static unsigned stop_demand, back_demand;
static enum trial_case trial_case;

static bool inject_fault(unsigned reg, uint8_t *v)
{
    if (!active || !bus.on_tick || (reg != 7 && reg != 9)) return false;
    unsigned tick = bus.tick;
    bool after = tick >= origin;
    bool bad = (trial_case == BAD_POLL || trial_case == RECOVER) && tick == 283;
    if (reg == 9 && (bad || (trial_case == BAD_READ && tick == origin))) {
        ++faults;
        return true;
    }
    unsigned length = trial_case == TOO_SHORT ? 14 : trial_case == MINIMUM ? 15 : 30;
    // Completing the release on tick 341 or 340 gives ages 999 and 1000.
    unsigned from = trial_case == FRESH ? 297 : trial_case == EXPIRED ? 296 : 235;
    bool exercise = tick >= from && tick < from + length;
    bool physical = exercise && trial_case != NONE && trial_case != PROFILE &&
                    trial_case != CORRUPT_BOTH && trial_case != FLAG_ONLY;
    if (trial_case == RECOVER && tick >= 304 && tick < 322) physical = true;
    if (trial_case == FALSE_RELEASE && tick >= 265) physical = true;
    if (after && (trial_case == POST_OK || trial_case == POST_STUCK ||
                  trial_case == FALLBACK || trial_case == COMMON)) physical = true;
    bool backup = (trial_case == FALLBACK || trial_case == COMMON) && tick >= origin + 10;
    stop_demand += after && physical;
    back_demand += backup;
    bool blind = trial_case == STUCK || (trial_case == FALSE_RELEASE && tick >= 265) ||
                 (after && (trial_case == POST_STUCK || trial_case == FALLBACK || trial_case == COMMON));
    bool low = physical && !blind;
    bool flag = low && trial_case != GPIO_ONLY;
    if (exercise && trial_case == FLAG_ONLY) flag = true;
    if (exercise && trial_case == CORRUPT_BOTH) low = flag = true;
    if (after && trial_case == FALSE_FLAG) flag = true;
    // POST_STUCK and FALLBACK model a held Stop that has become invisible.
    // COMMON also suppresses the second button on the shared bus.
    if (reg == 7) {
        assert(bus.reg[2] == STOP && bus.reg[3] == STOP && bus.reg[4] == STOP);
        *v = flag ? STOP : 0;
        flags += flag;
    } else {
        if (low) *v &= (uint8_t)~STOP;
        observed += low;
        if ((backup && trial_case != COMMON) || (trial_case == FALSE_BACK && tick >= origin + 10)) {
            *v &= (uint8_t)~BACK;
            ++back_reads;
        }
    }
    return false;
}

static void poll_end(unsigned t)
{
    if (t == accept_at - 20 && trial_case != PROFILE) bus.buttons = 0xfe;
    if (t == accept_at + 1) bus.buttons = 0xff;
    if (t < 300 || t % 10) return;
    mock_sm_set_time((uint32_t)clock_ms);
    if (t == accept_at && trial_case == PROFILE) state_machine_start_profile(profile_get_simmer());
    else state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    if (proof && trial_case == PROFILE) assert(!sm_get_context()->profile.active);
}

static void one(unsigned phase)
{
    accept_at = (trial_case == EXPIRED || trial_case == FRESH) ? 1340 : trial_case == RECOVER ? 420 : 340;
    origin = accept_at + 1 + phase;
    observed = flags = faults = back_reads = 0;
    stop_demand = back_demand = 0;
    test_case = CLEAN;
    actual_post = false;
    attempts = requested = first = withdrawn = 0;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    assert(attempts == 1 && state_machine_get_state() == STATE_IDLE);
    state_machine_set_target_temp(100.0f);
    run_task(accept_at + 41, poll_end);
    bool blocked = trial_case == NONE || trial_case == TOO_SHORT || trial_case == STUCK ||
                   trial_case == FLAG_ONLY || trial_case == GPIO_ONLY || trial_case == BAD_POLL ||
                   trial_case == EXPIRED || trial_case == PROFILE;
    bool cancel = trial_case == POST_OK || trial_case == FALSE_FLAG || trial_case == BAD_READ ||
                  (proof && (trial_case == FALLBACK || trial_case == FALSE_BACK));
    if (requested != !(proof && blocked) || !!withdrawn != cancel)
        fprintf(stderr, "trial_case %u phase %u request %u withdrawn %u\n", trial_case, phase, requested, withdrawn);
    assert(requested == !(proof && blocked));
    assert(first == (requested ? accept_at : 0));
    assert(!!withdrawn == cancel);
    if (cancel) assert(withdrawn == accept_at + (back_reads ? 20 : 10));
    assert(mock_sm_get_power_level() == (requested && !withdrawn ? 5u : 0u));
    assert(state_machine_get_state() == (mock_sm_get_power_level() ? STATE_PAN_DET : STATE_IDLE));
    if (trial_case == FLAG_ONLY) assert(flags && !observed);
    if (trial_case == GPIO_ONLY) assert(!flags && observed);
    if (trial_case == STUCK || trial_case == NONE) assert(!observed && !flags);
    assert(!!stop_demand == (trial_case == POST_OK || trial_case == POST_STUCK ||
                             trial_case == FALSE_RELEASE || trial_case == FALLBACK || trial_case == COMMON));
    assert(!!back_demand == (trial_case == FALLBACK || trial_case == COMMON));
    assert(!!back_reads == (trial_case == FALLBACK || trial_case == FALSE_BACK));
    assert(!!faults == (trial_case == BAD_POLL || trial_case == BAD_READ || trial_case == RECOVER));
}

int main(int argc, char **argv)
{
    assert(argc == 2 && UI_BIT_BTN_STOP == STOP && UI_BIT_BTN_BACK == BACK && UI_DEBOUNCE_POLLS == 15);
    if (!strcmp(argv[1], "transport")) return transport_tests();
    proof = !strcmp(argv[1], "proof");
    assert(proof || !strcmp(argv[1], "capture"));
    spacing = 10;
    run(POST, 320, 0, 340, 86);
    assert(!requested && attempts == 1);
    run(NO_FAN, 320, 0, 340, 86);
    assert(!requested);
    active = true;
    const char *label[COUNT] = {
        "healthy","no_press","14_polls","15_polls","stuck_high","flag_only","gpio_only",
        "forged_pair","poll_error","new_cycle","age_999_ms","age_1000_ms","profile","stop","late_stuck","false_release",
        "late_stuck_back","both_stuck","false_back","false_flag","read_error"
    };
    puts("case\truns\trequests\twithdrawals\tstill_requested");
    for (trial_case = 0; trial_case < COUNT; ++trial_case) {
        unsigned total = 0, stops = 0;
        unsigned n = trial_case >= POST_OK && trial_case != FALSE_RELEASE ? 10 : 1;
        for (unsigned phase = 0; phase < n; ++phase) {
            one(phase);
            total += requested;
            stops += !!withdrawn;
        }
        printf("%s\t%u\t%u\t%u\t%u\n", label[trial_case], n, total, stops, total - stops);
    }
    return 0;
}
