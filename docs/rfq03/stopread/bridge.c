// Replay U404 with the U388 SPI return hook and U381's unbound power service.
#include <stdint.h>
#include <stdbool.h>
static uint64_t *check_entry(uint64_t *stamp);
static bool skip_poll(unsigned tick) { (void)tick; return false; }
static bool inject_fault(unsigned reg, uint8_t *value);
#include "handoff.inc"

static unsigned checked, unlocked;
static uint64_t *check_entry(uint64_t *stamp)
{
    ++checked;
    if (!critical) ++unlocked;
    return stamp;
}

enum { ACCEPT = 340, END = 400 };
enum fault { CLEAN_PIN, HIGH, BAD_READ, LOW };
struct schedule {
    const char *name;
    // Pin low in [onset, onset + width) relative to the target tick.
    unsigned onset, width;
    enum fault fault;
    unsigned mask, span, stall_us;
    // Independent expectations. Zero means no withdrawal. One means first poll.
    unsigned once, twice;
};
static const struct schedule cases[] = {
    {"clean",           0,1000, CLEAN_PIN,0,0,0, 1,1},
    {"first_high",      0,1000, HIGH,1,1,0, 0,1},
    {"second_high",     0,1000, HIGH,2,1,0, 1,1},
    {"both_high",       0,1000, HIGH,3,1,0, 0,0},
    {"first_recovers",  0,2000, HIGH,1,1,0, 2,1},
    {"both_recover",    0,2000, HIGH,3,1,0, 2,2},
    {"sustained_first", 0,20000,HIGH,1,40,0, 0,1},
    {"sustained_both",  0,20000,HIGH,3,40,0, 0,0},
    {"first_error",     0,1000, BAD_READ,1,1,0, 1,1},
    {"second_error",    0,1000, BAD_READ,2,1,0, 1,1},
    {"both_errors",     0,1000, BAD_READ,3,1,0, 1,1},
    {"false_low_first", 0,1000, LOW,1,1,0, 1,1},
    {"false_low_second",0,1000, LOW,2,1,0, 1,1},
    {"early",           0,15,   CLEAN_PIN,0,0,0, 1,1},
    {"late",           20,40,   CLEAN_PIN,0,0,0, 0,1},
    {"between",        12,12,   CLEAN_PIN,0,0,0, 0,0},
    {"delayed_late",   20,40,   CLEAN_PIN,2,1,100, 0,0},
    {"delayed_wide",   20,400,  CLEAN_PIN,2,1,100, 0,1},
    {"delayed_error",  20,40,   BAD_READ,2,1,100, 0,1},
};
static const struct schedule *item;
static unsigned origin, width, read_count, affected, first_low;
static bool dual;

static bool inject_fault(unsigned reg, uint8_t *value)
{
    if (!item || !bus.on_tick || bus.tick <= ACCEPT || reg != MCP23S08_GPIO)
        return false;
    assert(mutex && !critical && bus.reg[1] == 0);
    assert(*value & UI_BIT_BTN_STOP);
    unsigned which = ++read_count;
    assert(which <= (dual ? 2u : 1u));
    assert(micros == (which == 1 ? 7u : 37u));
    if (bus.tick < origin) return false;
    unsigned delta = bus.tick - origin;
    bool fault = delta < item->span && (which & item->mask);
    if (fault) {
        ++affected;
        micros += item->stall_us;
        if (item->fault == BAD_READ) return true;
    }
    unsigned us = delta * 1000u + micros;
    if (us >= item->onset && us < item->onset + width) *value &= (uint8_t)~UI_BIT_BTN_STOP;
    if (fault && item->fault == HIGH) *value |= UI_BIT_BTN_STOP;
    if (fault && item->fault == LOW) *value &= (uint8_t)~UI_BIT_BTN_STOP;
    if (!(*value & UI_BIT_BTN_STOP) && !first_low) first_low = bus.tick;
    return false;
}

static void poll_end(unsigned t)
{
    if (t > ACCEPT) {
        assert(read_count == (dual ? 2u : 1u));
        read_count = 0;
    }
    // A lone second low must survive publication and all 14 short release runs.
    if (dual && width && !strcmp(item->name, "late") && t >= origin && t <= origin + 15)
        assert(!!(s_ui.inputs & UI_BIT_BTN_STOP) == (t == origin + 15));
    if (t >= 300 && t % 10 == 0) {
        mock_sm_set_time((uint32_t)clock_ms);
        state_machine_update();
        power_service_tick();
        assert_inhibited();
        check_fake_pads();
        assert(state_machine_get_state() == (mock_sm_get_power_level() ? STATE_PAN_DET : STATE_IDLE));
    }
    if (t == 320) bus.buttons = 0xfe;
}

static unsigned run_one(unsigned phase, bool press)
{
    origin = ACCEPT + phase + 1;
    width = press ? item->width : 0;
    first_low = affected = read_count = 0;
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
    run_task(END + 1, poll_end);
    assert(first == ACCEPT && requested == 1);
    assert(affected == item->span * ((item->mask & 1u) + (dual && (item->mask & 2u))));
    unsigned expected = dual ? item->twice : item->once;
    if (!press) expected = affected && (item->fault == BAD_READ || item->fault == LOW);
    unsigned due = expected ? ((origin + expected - 1 + 9) / 10 * 10) : 0;
    assert(withdrawn == due);
    assert(mock_sm_get_power_level() == (withdrawn ? 0u : 5u));
    if (first_low) assert(withdrawn && first_low <= withdrawn);
    return withdrawn ? withdrawn - origin + 1 : 0;
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    if (!strcmp(argv[1], "transport")) return transport_tests();
    dual = !strcmp(argv[1], "dual");
    bool base = !strcmp(argv[1], "U404");
    assert(base || dual || !strcmp(argv[1], "locked"));
    spacing = 10;
    run(POST, 320, 0, 340, 86);
    assert(!requested && attempts == 1);
    run(NO_FAN, 320, 0, 340, 86);
    assert(!requested);
    checked = unlocked = 0;
    puts("case\tlow_seen\twithdraw\tmin_ticks\tmax_ticks\tno_press_withdraw");
    for (unsigned i = 0; i < sizeof cases / sizeof cases[0]; ++i) {
        item = &cases[i];
        unsigned hits = 0, low = 0, no_press = 0, lo = UINT32_MAX, hi = 0;
        for (unsigned phase = 0; phase < 10; ++phase) {
            unsigned delay = run_one(phase, true);
            if (first_low) ++low;
            if (delay) {
                ++hits;
                if (delay < lo) lo = delay;
                if (delay > hi) hi = delay;
            }
            if (run_one(phase, false)) ++no_press;
        }
        printf("%s\t%u\t%u\t%u\t%u\t%u\n", item->name, low, hits, hits ? lo : 0, hi, no_press);
    }
    unsigned count = 20 * (sizeof cases / sizeof cases[0]);
    assert(checked > (END + 1) * count);
    assert(unlocked == (base ? (END + 1) * count : 0));
    printf("schedules\t%u\tentry_accesses\t%u\tunlocked\t%u\n", count, checked, unlocked);
    return 0;
}
