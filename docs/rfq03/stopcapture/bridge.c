// U410's bus return hook. A model of GP1 interrupt-on-mismatch, not an ISR.
#include <stdint.h>
#include <stdbool.h>
static bool skip_poll(unsigned tick) { (void)tick; return false; }
static bool inject_fault(unsigned reg, uint8_t *value);
#include "handoff.inc"

enum { ACCEPT = 340, END = 380, STOP = 2 };
enum fault { NORMAL, GPIO_HIGH, ALL_HIGH, STUCK_PIN, FLAG_ERROR, FLAG_FALSE,
             OTHER_BIT, CONFIG_OFF, STALE };
static bool capture, active, pending, occurred;
static unsigned delay_check, delay_time, poll_reads, hall, published;
static unsigned origin, offset, width, nflag, ngpio, observed, flag_seen, clears, last_reg;
static enum fault fault;

static bool inject_fault(unsigned reg, uint8_t *v)
{
    if (!active || !bus.on_tick) return false;
    if (reg == 9) {
        assert(mutex && !critical && bus.reg[1] == 0 && (*v & STOP));
        if (capture) assert(last_reg == 7);
        if (bus.tick > ACCEPT && fault == NORMAL)
            assert(micros == (capture ? (ngpio ? 87u : 47u) : (ngpio ? 37u : 7u)));
        if (delay_check && bus.tick == ACCEPT && bus.sensor_tick && poll_reads == 3)
            micros += delay_time;
        ++poll_reads; ++ngpio;
    }
    last_reg = reg;
    if (reg == 7) {
        if (bus.tick > ACCEPT && fault == NORMAL)
            assert(micros == (nflag ? 77u : 37u));
        ++nflag;
    }
    if (bus.tick < origin || (reg != 7 && reg != 9)) return false;
    unsigned t = (bus.tick - origin) * 1000 + micros;
    bool armed = (bus.reg[0] & bus.reg[2] & bus.reg[3] & bus.reg[4] & STOP) != 0;
    bool pin = fault != STUCK_PIN && width && t >= offset;
    bool low = pin && t < offset + width;
    // A first falling edge can occur between two SPI transactions. Record
    // the first captured level even when it has risen before this read.
    if (pin && !occurred) {
        occurred = true;
        if (armed) {
            pending = true;
            bus.reg[8] = bus.buttons & (uint8_t)~STOP;
        }
    }
    if (reg == 7) {
        assert(capture);
        if (fault == FLAG_ERROR && bus.tick == origin) return true;
        *v = fault == FLAG_FALSE ? STOP : fault == ALL_HIGH ? 0 : pending ? STOP : 0;
        if (*v & STOP) {
            if (fault != FLAG_FALSE) assert(!(bus.reg[8] & STOP));
            ++flag_seen;
        }
    } else {
        if (low && fault != GPIO_HIGH && fault != ALL_HIGH) *v &= (uint8_t)~STOP;
        if (fault == OTHER_BIT) *v &= (uint8_t)~0x10;
        if (!(*v & STOP)) ++observed;
        if (pending && !low) {
            ++clears;
            pending = false; // GPIO acknowledges the event even on a released pin.
        }
    }
    return false;
}

static void poll_end(unsigned t)
{
    if (t == 320) bus.buttons = 0xfe;
    if (t == ACCEPT) {
        assert(nflag == (capture ? ngpio : 0));
        assert(s_ui.start_sub_us == (capture ? 538u : 488u));
        assert(micros == (capture ? 598u : 528u) + delay_time);
        if (delay_check && !delay_time) {
            hall = s_ui.start_sub_us;
            published = micros;
        }
        assert(ngpio > 2 * (t + 1)); // Includes post-Hall confirmation.
        assert((bus.reg[2] == STOP) == capture);
        if (capture) assert(bus.reg[3] == STOP && bus.reg[4] == STOP);
    }
    if (t > ACCEPT && fault == NORMAL) {
        assert(ngpio == 2 && nflag == (capture ? 2u : 0u));
        assert(micros >= (capture ? 90u : 40u));
    }
    poll_reads = 0;
    if (t >= ACCEPT) nflag = ngpio = 0;
    if (t + 1 == origin) {
        if (fault == CONFIG_OFF) bus.reg[2] = 0;
        if (fault == STALE) bus.reg[8] = 0;
    }
    if (t >= 300 && t % 10 == 0) {
        mock_sm_set_time((uint32_t)clock_ms);
        state_machine_update();
        power_service_tick();
        assert_inhibited();
        check_fake_pads();
        assert(state_machine_get_state() == (mock_sm_get_power_level() ? STATE_PAN_DET : STATE_IDLE));
    }
}

static bool one(unsigned phase, unsigned onset, unsigned span, enum fault mode)
{
    origin = ACCEPT + 1 + phase;
    offset = onset;
    width = span;
    fault = mode;
    pending = occurred = false;
    observed = flag_seen = clears = poll_reads = nflag = ngpio = last_reg = 0;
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
    run_task((delay_check ? ACCEPT : END) + 1, poll_end);
    if (delay_check) {
        assert(requested == (delay_time + (capture ? 60u : 40u) < 100u));
        return requested == 1;
    }
    assert(first == ACCEPT && requested == 1);
    assert(mock_sm_get_power_level() == (withdrawn ? 0u : 5u));
    if (withdrawn) assert(withdrawn >= origin && withdrawn <= origin + 10);
    return withdrawn != 0;
}

static void sweep(unsigned span)
{
    unsigned hits = 0, gpio = 0, flag_only = 0, lost = 0;
    for (unsigned i = 0; i < 1000; ++i) {
        bool hit = one(i % 10, i, span, NORMAL);
        // Independent interval oracle. The first GPIO at/after the edge
        // acknowledges it. Either its flag sample or the low must be visible.
        unsigned a = capture ? 47 : 7, b = capture ? 87 : 37;
        unsigned next = i <= a ? a : i <= b ? b : 1000 + a;
        bool expected = next < i + span || (capture && i <= next - 10);
        assert(hit == expected);
        if (hit) ++hits;
        if (observed) ++gpio;
        else if (flag_seen) ++flag_only;
        else if (clears) ++lost;
    }
    assert(hits == gpio + flag_only);
    if (capture) assert(hits + lost == 1000);
    printf("sweep\t%u\t%u\t%u\t%u\t%u\n", span, gpio, flag_only, hits, lost);
}

int main(int argc, char **argv)
{
    assert(argc == 2 && UI_BIT_BTN_STOP == STOP);
    if (!strcmp(argv[1], "transport")) return transport_tests();
    capture = !strcmp(argv[1], "capture");
    assert(capture || !strcmp(argv[1], "dual"));
    spacing = 10;
    run(POST, 320, 0, 340, 86);
    assert(!requested && attempts == 1);
    run(NO_FAN, 320, 0, 340, 86);
    assert(!requested);
    active = true;
    delay_check = true;
    unsigned first_rejected = UINT32_MAX;
    for (delay_time = 0; delay_time <= 60; ++delay_time) {
        if (!one(0, 0, 0, NORMAL) && first_rejected == UINT32_MAX) first_rejected = delay_time;
    }
    printf("handoff\thall_us\t%u\tpublication_us\t%u\tfirst_rejected_extra_us\t%u\n",
           hall, published, first_rejected);
    delay_check = false;
    delay_time = 0;
    puts("study\twidth_us\tlow\tflag_only\twithdraw\tcleared_unseen");
    sweep(4);
    sweep(12);
    sweep(1000);
    const char *labels[] = {"normal","gpio_high","flag_and_gpio_wrong","pin_stuck",
        "flag_error","false_flag","gp4_low","disabled","stale_capture"};
    puts("fault\twithdraw\tno_press_withdraw");
    for (unsigned m = NORMAL; m <= STALE; ++m) {
        unsigned hits = 0, false_hits = 0;
        for (unsigned i = 0; i < 10; ++i) {
            if (one(i, 0, 1000, m)) ++hits;
            if (one(i, 0, 0, m)) ++false_hits;
        }
        unsigned blind = m == ALL_HIGH || m == STUCK_PIN || (!capture && m == GPIO_HIGH);
        unsigned false_stop = capture && (m == FLAG_ERROR || m == FLAG_FALSE || m == CONFIG_OFF);
        assert(hits == (blind ? 0 : 10));
        assert(false_hits == (false_stop ? 10 : 0));
        printf("%s\t%u\t%u\n", labels[m], hits, false_hits);
    }
    return 0;
}
