// U381's unbound service, request recorder, simulated POST and real state updates.
#include <stdint.h>
#include <stdbool.h>
static bool skip_poll(unsigned t);
static bool inject_fault(unsigned reg, uint8_t *value);
#include "handoff.inc"

enum fault { GOOD, GPIO_ERR, DIR_ERR, POL_ERR, DIR_BAD, POL_BAD, HIDDEN_DIR,
             HIDDEN_POL, SILENT_HIGH, COUNT };
static const char *const labels[] = {"clean", "gpio_err", "dir_err", "pol_err", "dir_bad",
    "pol_bad", "masked_bad_dir", "masked_bad_pol", "silent_high"};
enum { ACCEPT = 340, END = 520 };
static struct {
    enum fault fault;
    unsigned after, width, ui, control, skips, faults, masks, polls, blocked;
    bool active, before, visible;
} f;
enum variant { BASE, GUARD, AGE };
static enum variant variant;

// Derive the first available signal from the schedule, independently of
// what the SPI stub returned or the firmware latched. No catch-up ticks.
static unsigned due(void)
{
    unsigned first_poll = ACCEPT + f.ui + 1;
    unsigned low = f.after + 1;
    if (low < first_poll) low = first_poll;
    if (f.fault == GPIO_ERR || f.fault >= HIDDEN_DIR) ++low;
    bool visible = low <= f.after + f.width;
    assert(visible == f.visible);
    bool alarm = f.fault == POL_BAD || f.fault == HIDDEN_POL ||
                 (variant != BASE && f.fault != GOOD && f.fault != SILENT_HIGH);
    for (unsigned t = ACCEPT + f.control + 10; t <= END; t += 10) {
        // A 100 ms gap from the last seated sample expires the knob.
        // The first fresh UI poll at 100 ms also observes that gap.
        // The 3-bit fake Hall counter wraps in 8 x 1250 us. After exactly
        // 9 skipped polls, the fresh transaction repeats the previous count.
        if (f.ui == 9 && t - f.before >= first_poll) return t;
        if (f.ui >= 99 && t >= ACCEPT + 100) return t;
        if (variant == AGE && f.ui) return t;
        unsigned through = t - f.before;
        if ((visible && through >= low) || (alarm && through > f.after)) return t;
    }
    return 0;
}

static void update(unsigned t)
{
    assert(bus.tick == t && !critical && !mutex);
    if (t > ACCEPT && t <= ACCEPT + f.control) {
        ++f.blocked;
        return;
    }
    mock_sm_set_time((uint32_t)clock_ms);
    state_machine_update();
    power_service_tick();
    assert_inhibited();
    check_fake_pads();
    assert(state_machine_get_state() == (mock_sm_get_power_level() ? STATE_PAN_DET : STATE_IDLE));
    if (t >= ACCEPT) assert(first == ACCEPT && requested == 1);
}

static bool skip_poll(unsigned t)
{
    if (!f.active || t <= ACCEPT) return false;
    if (f.before && t % 10 == 0) update(t);
    if (t > ACCEPT + f.ui) return false;
    ++f.skips;
    return true;
}

static bool inject_fault(unsigned reg, uint8_t *value)
{
    if (!f.active || !bus.on_tick || bus.tick <= ACCEPT)
        return false;
    enum fault mode = bus.tick == f.after + 1 && !f.faults ? f.fault : GOOD;
    if (reg == MCP23S08_GPIO) {
        // Exactly one primary sample. No post-Hall confirmations once Start has been taken.
        if (bus.tick == f.after + 1) assert(++f.polls == 1);
        assert(((*value & UI_BIT_BTN_STOP) == 0) == (bus.tick > f.after && bus.tick <= f.after + f.width));
        if (mode == HIDDEN_DIR || mode == HIDDEN_POL || mode == SILENT_HIGH) {
            *value |= UI_BIT_BTN_STOP;
            ++f.masks;
        }
    }
    if ((reg == MCP23S08_GPIO && mode == GPIO_ERR) ||
        (reg == MCP23S08_IODIR && mode == DIR_ERR) ||
        (reg == MCP23S08_IPOL && mode == POL_ERR)) {
        ++f.faults;
        return true;
    }
    if ((reg == MCP23S08_IODIR && (mode == DIR_BAD || mode == HIDDEN_DIR)) ||
        (reg == MCP23S08_IPOL && (mode == POL_BAD || mode == HIDDEN_POL))) {
        *value ^= UI_BIT_BTN_STOP;
        ++f.faults;
    }
    if (reg == MCP23S08_GPIO && !(*value & UI_BIT_BTN_STOP)) f.visible = true;
    return false;
}

static void scenario_tick(unsigned t)
{
    if (f.ui == 9 && t == ACCEPT + 10) {
        assert(s_tmag.last_err == TMAG5170_ERR_STALE);
        assert(!s_gate.seated && s_gate.stop_pending);
    }
    if (t >= 300 && t % 10 == 0 && (t <= ACCEPT || !f.before)) update(t);
    if (t == 320) bus.buttons = 0xfe;
    // After tick t, the low is present on the following width ticks, even if UI stalls.
    if (t == f.after) bus.buttons &= (uint8_t)~UI_BIT_BTN_STOP;
    if (t == f.after + f.width) bus.buttons |= UI_BIT_BTN_STOP;
}

static unsigned trial(enum fault mode, unsigned offset, unsigned width,
                      unsigned ui, unsigned control, bool before)
{
    memset(&f, 0, sizeof f);
    f.fault = mode;
    f.after = ACCEPT + offset;
    f.width = width;
    f.ui = ui;
    f.control = control;
    f.before = before;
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
    f.active = true;
    run_task(END + 1, scenario_tick);
    f.active = false;
    assert(first == ACCEPT && requested == 1 && f.skips == ui && f.blocked == control / 10);
    assert(f.polls == (unsigned)(offset >= ui));
    assert(f.faults == (unsigned)(mode != GOOD && mode != SILENT_HIGH));
    assert(f.masks == (unsigned)(mode >= HIDDEN_DIR));
    assert(withdrawn == due());
    assert(!withdrawn || (withdrawn > f.after && withdrawn % 10 == 0));
    assert(mock_sm_get_power_level() == (withdrawn ? 0u : 5u));
    return withdrawn ? withdrawn - f.after : 0;
}

static unsigned rows;
static void sweep(enum fault mode, unsigned width, unsigned ui, unsigned control, bool before)
{
    unsigned hits = 0, lo = UINT32_MAX, hi = 0, observed = 0;
    for (unsigned offset = 0; offset < 10; ++offset) {
        unsigned delay = trial(mode, offset, width, ui, control, before);
        if (f.visible) { assert(delay); ++observed; }
        if (!delay) continue;
        ++hits;
        if (delay < lo) lo = delay;
        if (delay > hi) hi = delay;
    }
    assert(hits >= observed);
    if (!hits) lo = 0;
    printf("%s\t%u\t%u\t%u\t%s\t%u\t%u\t%u\t%u\n",
           labels[mode], width, ui, control, before ? "before" : "after", observed, hits, lo, hi);
    ++rows;
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    if (!strcmp(argv[1], "transport")) return transport_tests();
    if (!strcmp(argv[1], "U366")) variant = BASE;
    else if (!strcmp(argv[1], "guard")) variant = GUARD;
    else { assert(!strcmp(argv[1], "age")); variant = AGE; }
    spacing = 10;
    run(POST, 320, 0, 340, 86);
    assert(!requested && attempts == 1);
    run(NO_FAN, 320, 0, 340, 86);
    assert(!requested);
    printf("unbound_POST_and_no_blower\trequests\t0\n");
    puts("fault\twidth_ms\tui_skips\tcontrol_skip_ms\tconsumer\tvisible\twithdrawals\tmin_ms\tmax_ms");
    const unsigned gaps[] = {0,1,2,5,9,10,25,98,99,100,120};
    const unsigned widths[] = {0,1,2,10,150};
    for (unsigned i = 0; i < sizeof gaps / sizeof gaps[0]; ++i)
        for (unsigned j = 0; j < sizeof widths / sizeof widths[0]; ++j)
            sweep(GOOD, widths[j], gaps[i], 0, false);
    for (enum fault fault = GPIO_ERR; fault < COUNT; ++fault) {
        sweep(fault, 0, 0, 0, false);
        sweep(fault, 1, 0, 0, false);
    }
    sweep(GPIO_ERR, 2, 0, 0, false);
    sweep(GPIO_ERR, 1, 0, 120, false);
    for (unsigned pause = 0; pause <= 120; pause += 30) {
        sweep(GOOD, 1, 0, pause, true);
        sweep(GOOD, 1, pause ? 0 : 2, pause, !pause);
        sweep(GOOD, 1, 5, pause, true);
        sweep(GOOD, 10, 5, pause, !pause);
    }
    printf("schedules\t%u\n", 10 * rows);
    return 0;
}
