// One physical-button simulation per process. Exercise PAN_DET, PREHEAT,
// removal, and replacement through the actual state-machine dispatcher.
#include <assert.h>
#include <math.h>
#include <stdbool.h>
#include <stdlib.h>
#include <string.h>
#define TEMPER_UI_WAKE_REPLAY 1
#define xSemaphoreCreateBinaryStatic(b) (*(b) = 2)
static void event(unsigned addr) { (void)addr; }
#include "bridge.inc"
#include "state_handlers.h"
#include "../config.h"
#include "variant.h"

extern void mock_sm_reset(void), mock_sm_set_time(uint32_t);
extern void power_service_bootstrap(void), power_service_tick(void);
extern void assert_inhibited(void), init_inhibited_binding(void), check_fake_pads(void);
extern bool mock_pwm(void), simulated_blower(void);
extern void mock_request(uint8_t), unbound_request(uint8_t);
bool test_pwm_generation(void) { return mock_pwm(); }
bool thermal_blower_start_permitted(void) { return simulated_blower(); }

static const char *pattern;
static unsigned initial, replacement, age, latency, sampled, resumed, reads;
static unsigned started, zero;
static uint32_t removed_at;
static bool finished;
static float reference;

void power_set_level(uint8_t level)
{
    if (level) {
        assert(bus.tick == 340 && level == 5 && !started);
        started = bus.tick;
    } else if (started && !zero) zero = bus.tick;
    mock_request(level);
    unbound_request(level);
    assert_inhibited();
}

unsigned sample_edges(void)
{
    if (bus.tick < 380) return initial;
    if (bus.tick == 380) return 8; // Actual classifier returns NONE.
    ++reads;
    if (sampled == 2) clock_ms += latency;
    switch (pattern[sampled]) {
        case 'p': return replacement;
        case 'a': return 8;
        case 'f': return 0;
        default: abort();
    }
}

static void step(unsigned tick)
{
    if (tick == 320) bus.buttons = 0xfe;
    if (tick == 341) bus.buttons = 0xff;
    if (finished || tick < 300 || (tick <= 380 && tick % 10)) return;
    if (tick > 380) {
        // UI polling continues normally while the control dispatch is held.
        if (tick != 380 + age + 10 * sampled) return;
        assert(state_machine_get_state() == STATE_NO_PAN);
        assert((uint32_t)(get_time_ms() - sm_get_context()->state_entry_time) == tick - 380);
    }
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    system_state_t after = state_machine_get_state();
    if (tick == 370) assert(after == STATE_PREHEAT);
    if (tick == 380) {
        assert(after == STATE_NO_PAN && zero == 380);
        removed_at = get_time_ms();
        assert(removed_at > UINT32_MAX - 200u);
        assert(sm_get_context()->initial_pan_impedance == 1000.0f / (float)initial);
        sm_get_context()->initial_pan_impedance = reference;
    }
    if (tick <= 380) return;
    ++sampled;
    if (after == STATE_PREHEAT) resumed = get_time_ms() - removed_at;
    if (sm_get_context()->message_pending)
        assert(sm_get_context()->message_next_state == STATE_COOLDOWN);
    finished = after != STATE_NO_PAN || sm_get_context()->message_pending || !pattern[sampled];
    assert(after == STATE_NO_PAN || after == STATE_PREHEAT || after == STATE_COOLDOWN);
}

int main(int argc, char **argv)
{
    assert(argc == 6 && NO_PAN_TIMEOUT_MS == 3000 && PAN_CONFIDENCE_REQUIRED == 3);
    initial = (unsigned)atoi(argv[1]);
    replacement = (unsigned)atoi(argv[2]);
    age = (unsigned)atoi(argv[3]);
    pattern = argv[4];
    latency = (unsigned)atoi(argv[5]);
    if (!initial) {
        initial = 5;
        if (!strcmp(argv[1], "zero")) reference = 0;
        else if (!strcmp(argv[1], "negative")) reference = -1;
        else if (!strcmp(argv[1], "nan")) reference = NAN;
        else if (!strcmp(argv[1], "infinity")) reference = INFINITY;
        else abort();
    } else reference = 1000.0f / (float)initial;
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    mock_sm_set_time(get_time_ms());
    state_machine_init();
    state_machine_update();
    state_machine_set_target_temp(30.0f);
    run_task(381 + age + 10 * (strlen(pattern) - 1), step);
    assert(finished && sampled && started == 340 && zero == 380);

    // Oracle uses the equality of discrete edge classes. None of the other
    // 20 ordered pairs is within 10 percent of its reference.
    unsigned expected = 0;
    if (!TRIAL) {
        if (reference <= 0 || (isfinite(reference) && initial == replacement))
            expected = age + (unsigned)strspn(pattern, "a") * 10;
    } else if (isfinite(reference) && reference > 0 && initial == replacement) {
        const char *triple = strstr(pattern, "ppp");
        if (triple && !strchr(pattern, 'f')) {
            unsigned candidate = age + (unsigned)(triple - pattern + 2) * 10 + latency;
            if (candidate < 3000) expected = candidate;
        }
    }
    assert(resumed == expected);
    if (TRIAL && age >= 3000) assert(!reads && state_machine_get_state() == STATE_COOLDOWN);
    printf("%s\t%s\t%u\t%u\t%s\t%u\t%u\t%u\t%s\n", TRIAL ? "trial" : "prior",
           argv[1], replacement, age, pattern, latency, reads, resumed,
           sm_get_context()->message_pending ? "pending_cooldown" :
           state_machine_get_state_string(state_machine_get_state()));
    return 0;
}
