// Script the detector only. Exercise the U404 button path and unbound service.
#include <assert.h>
#include <stdbool.h>
#include <stdlib.h>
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
extern bool unbound_pwm(void), mock_pwm(void), simulated_blower(void);
extern void mock_request(uint8_t), unbound_request(uint8_t);
extern void select_input(const char *), inject_input(bool, bool);
extern unsigned checked_reads(void);

enum stage { FIRST, THIRD, PREHEAT, HEATING, REPLACEMENT };
static unsigned stage, begin, width, end;
static unsigned started, commanded, zero, no_pan, preheat;
static bool post, halt;

bool test_pwm_generation(void) { return post ? unbound_pwm() : mock_pwm(); }
bool thermal_blower_start_permitted(void) { return simulated_blower(); }

void power_set_level(uint8_t level)
{
    if (level && !started) {
        assert(bus.tick == 340 && level == 5);
        started = bus.tick;
    }
    if (level && bus.tick >= begin && bus.tick < end) ++commanded;
    if (!level && started && !zero) zero = bus.tick;
    mock_request(level);
    unbound_request(level);
    assert_inhibited();
}

static void step(unsigned tick)
{
    if (tick == 320) bus.buttons = 0xfe;
    if (tick == 341) bus.buttons = 0xff;
    if (tick < 300 || tick % 10) return;
    mock_sm_set_time((uint32_t)clock_ms);
    inject_input(tick >= begin && tick < end, stage == REPLACEMENT && tick == 380);
    system_state_t before = state_machine_get_state();
    if (tick == begin && !post) {
        const system_state_t origins[] = {STATE_PAN_DET, STATE_PAN_DET, STATE_PREHEAT, STATE_HEATING, STATE_NO_PAN};
        assert(before == origins[stage]);
        if (stage == THIRD) assert(sm_get_context()->pan_detect_confidence == 2);
        if (stage >= PREHEAT) assert(sm_get_context()->initial_pan_impedance == 5.0f);
    }
    state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    system_state_t after = state_machine_get_state();
    if (post) {
        assert(after == STATE_FAULT && state_machine_get_fault() == FAULT_SELF_TEST_FAILED);
        return;
    }
    assert(after != STATE_FAULT && after != STATE_RUNAWAY_FAULT);
    if (after == STATE_NO_PAN && !no_pan) no_pan = tick;
    if (tick >= begin && after == STATE_PREHEAT && before != after && !preheat) preheat = tick;
    if (halt && tick >= begin) {
        assert(!sm_get_context()->pan_detect_confidence && !sm_get_context()->initial_pan_impedance);
        assert(!sm_get_context()->profile.active);
        system_state_t next = stage <= THIRD ? STATE_IDLE : STATE_COOLDOWN;
        if (tick < begin + MESSAGE_DISPLAY_TIME_MS) {
            assert(sm_get_context()->message_pending && sm_get_context()->message_next_state == next);
        } else assert(after == next && !sm_get_context()->message_pending);
    }
}

int main(int argc, char **argv)
{
    assert(argc == 4);
    const char *names[] = {"first", "third", "preheat", "heating", "no_pan"};
    const unsigned starts[] = {350, 370, 380, 390, 390};
    for (stage = 0; stage <= REPLACEMENT; ++stage) if (!strcmp(argv[2], names[stage])) break;
    assert(stage <= REPLACEMENT);
    begin = starts[stage];
    width = (unsigned)atoi(argv[3]);
    end = begin + 10 * width;
    post = !strcmp(argv[1], "post");
    halt = TRIAL && !post && strcmp(argv[1], "absent");
    setup(0);
    mock_sm_reset();
    power_service_bootstrap();
    init_inhibited_binding();
    select_input(argv[1]);
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_init();
    state_machine_update();
    state_machine_set_target_temp(30.0f); // Reach HEATING via PREHEAT at mock 25 C.
    unsigned last = halt ? begin + MESSAGE_DISPLAY_TIME_MS : end + 20;
    if (!halt && width == 501) last = 5350 + MESSAGE_DISPLAY_TIME_MS;
    run_task(last + 1, step);
    unsigned reads = checked_reads();
    system_state_t final = state_machine_get_state();
    assert(started == (post ? 0u : 340u));
    if (!post && !halt) assert(commanded == (stage == HEATING ? width : 0));
    if (post) {
        assert(!started && !reads && !zero);
    } else if (halt) {
        assert(reads == 1 && !commanded && !preheat);
        assert(zero == (stage == REPLACEMENT ? 380 : begin));
    } else if (width == 501) {
        assert(reads == 501 && zero == 5350 && !preheat && final == STATE_IDLE);
    } else {
        assert(reads == width);
        if (stage <= THIRD) assert(!zero && preheat == end + 20 && final == STATE_PREHEAT);
        else if (stage == HEATING && width <= PAN_DEBOUNCE_COUNT) {
            assert(!zero && !no_pan && !preheat && final == STATE_HEATING);
        } else {
            assert(zero == (stage == HEATING ? begin + PAN_DEBOUNCE_COUNT * 10 : 380));
            assert(no_pan == zero && preheat == end);
        }
    }
    printf("%s\t%s\t%s\t%u\t%u\t%u\t%u\t%u\t%u\t%u\t%s\n",
        TRIAL ? "trial" : "base", names[stage], argv[1], width, post ? 0 : begin, reads, commanded,
        zero, no_pan, preheat, state_machine_get_state_string(final));
    return 0;
}
