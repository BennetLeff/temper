#if !defined(HOST_BUILD) || defined(ESP_PLATFORM) || defined(NDEBUG)
#error "Host-only supervisor interface fixture"
#endif
#define main owner_tests_main
#include "test_n21_binding.c"
#undef main

/* No pin assignment. These integers stand in for a hypothetical sideband. */
enum { LIMIT_US = 500 }; /* synthetic deadline, not a hardware specification */
enum mode {
    NORMAL, HELD_ACK, WITHDRAW_PENDING, WITHDRAW_AND_REASSERT, WRONG_ID,
    MISSING, DELAYED, STALE_SECOND, LOST_AFTER_RISE, INTERLOCK_LOST, ACK_STUCK,
    LOST_DURING_RUN, BAD_RETURN, COUNTER_END, HELD_REQUEST, JUST_IN_TIME
};
static struct {
    uint64_t serial, pending, active, ack;
    unsigned attempts, starts;
    enum mode mode;
} a;

static bool valid(void)
{
    return a.active && a.ack == a.active;
}

/* A blocking fixture that injects an acknowledgment or withdrawal while the
 * pads are forced low. No concurrent task or target timing is simulated. */
static bool begin(void)
{
    assert(!F.gate && !F.pads_live);
    if (a.ack || a.pending || a.active || a.serial == UINT64_MAX) return false;
    uint64_t id = ++a.serial;
    a.pending = id;
    a.attempts++;
    uint64_t issued = f_now(NULL);
    f_delay(NULL, a.mode == JUST_IN_TIME || a.mode == DELAYED ? LIMIT_US : 125);
    if (a.mode == DELAYED) F.observed_until = F.now + 1;
    if (a.mode == WITHDRAW_PENDING || a.mode == WITHDRAW_AND_REASSERT) {
        power_set_level(0); /* owner backend calls supervised_gate(false) synchronously */
        assert(!a.pending);
        if (a.mode == WITHDRAW_AND_REASSERT) power_set_level(50);
    }
    if (a.mode == INTERLOCK_LOST) F.rail_ok = false;
    if (a.mode != MISSING) a.ack = a.mode == WRONG_ID ? id + 1 :
        a.mode == STALE_SECOND && id == 2 ? id - 1 : id;
    n21_status_rb_t s;
    bool high = true;
    uint64_t now = f_now(NULL);
    if (a.pending != id || a.ack != id || now <= issued || now-issued > LIMIT_US ||
        F.gate || F.pads_live || B.fault != N21_FAULT_NONE ||
        !f_status(NULL, &s) || !s.latch_ok || s.bus_fault || !s.rail_ok ||
        !s.sup_run_ok || s.permit_rb || !f_bias(NULL, &high) || high) return false;
    a.pending = 0;
    a.active = id;
    return true;
}
static bool supervised_gate(void *ctx, bool on)
{
    if (!on) {
        a.pending = a.active = 0;
        if (a.mode != ACK_STUCK && a.mode != HELD_ACK) a.ack = 0;
        return f_gate(ctx, false);
    }
    if (F.gate) return valid() && f_gate(ctx, true);
    if (!begin()) return false;
    a.starts++;
    return f_gate(ctx, true);
}
static bool checked_return(void *ctx, bool *high)
{
    if (F.gate && a.mode == LOST_AFTER_RISE) a.ack = 0;
    return (!F.gate || valid()) && f_bias(ctx, high);
}
static void run(enum mode mode, const char *label)
{
    memset(&a, 0, sizeof a);
    a.mode = mode;
    if (mode == COUNTER_END) a.serial = UINT64_MAX;
    if (mode == HELD_ACK) a.ack = 1;
    fake_reset(true);
    assert(bind_commissioned(commissioned_cfg()));
    B.ops.run_gate = supervised_gate;
    B.ops.read_bias_good = checked_return;
    run_ms(100);
    if (mode == BAD_RETURN) F.bias_ok = false;
    unsigned releases = F.outputs_on;
    power_set_level(50);
    run_ms(150);
    bool first = mode == NORMAL || mode == STALE_SECOND || mode == ACK_STUCK ||
        mode == LOST_DURING_RUN || mode == HELD_REQUEST || mode == JUST_IN_TIME;
    if (first) {
        assert(running() && valid() && a.attempts == 1 && a.starts == 1);
        if (mode == HELD_REQUEST) {
            for (int i=0; i<20; i++) { power_set_level(50); run_ms(10); }
            assert(a.attempts == 1 && a.starts == 1 && valid() && running());
        } else if (mode == LOST_DURING_RUN) {
            a.ack = 0;
            assert(running()); /* loss is invisible until a subsequent control tick */
            run_ms(20);
            assert(inhibited() && !a.active && !test_pwm_generation());
        } else {
            power_set_level(0);
            assert(!a.active && !a.pending && !F.gate);
            run_ms(50);
            releases = F.outputs_on;
            power_set_level(50);
            run_ms(150);
            if (mode == ACK_STUCK || mode == STALE_SECOND) {
                assert(inhibited() && a.starts == 1 && !a.active && releases == F.outputs_on);
                assert(a.attempts == (mode == ACK_STUCK ? 1u : 2u));
            } else assert(running() && valid() && a.starts == 2 && a.active == 2);
        }
    } else {
        assert(inhibited() && B.fault == N21_FAULT_HW && releases == F.outputs_on);
        assert(!a.active && !a.pending);
        assert(a.starts == (mode == BAD_RETURN || mode == LOST_AFTER_RISE));
        unsigned attempts = a.attempts;
        power_set_level(0);
        a.mode = NORMAL;
        F.bias_ok = true;
        run_ms(50);
        power_set_level(50);
        run_ms(150);
        assert(inhibited() && a.attempts == attempts && releases == F.outputs_on);
    }
    printf("%-28s %u     %u     %d    %d\n", label,a.attempts,a.starts,F.gate,F.pads_live);
}
int main(void)
{
    setbuf(stdout, NULL);
    puts("Commissioned host only       asks  rises gate pads");
    run(NORMAL,"two fresh starts");
    run(HELD_REQUEST,"20 repeated live demands");
    run(HELD_ACK,"high before first request");
    run(ACK_STUCK,"high across withdrawal");
    run(STALE_SECOND,"first ID on second start");
    run(WITHDRAW_PENDING,"cancel before matching ack");
    run(WITHDRAW_AND_REASSERT,"cancel/reassert before ack");
    run(WRONG_ID,"wrong ID");
    run(MISSING,"absent ack");
    run(JUST_IN_TIME,"ack at synthetic 500 us");
    run(DELAYED,"ack at synthetic 501 us");
    run(INTERLOCK_LOST,"rail lost during handshake");
    run(LOST_AFTER_RISE,"ack lost before PWM");
    run(BAD_RETURN,"J4.1 low despite ack");
    run(LOST_DURING_RUN,"ack lost during run");
    run(COUNTER_END,"exhausted sequence");
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
    puts("16 scenarios matched. Software polling leaves a loss window.");
}
