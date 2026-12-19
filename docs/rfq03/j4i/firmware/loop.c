// Host only. Exercise the same binding and U8 register mock, with both
// feedback inputs actually returned by the exported supervisor simulation.
#include <stdlib.h>
#define J4I_LINK
#include "test_p03.c"

static unsigned status;
#ifdef J4J
static bool downstream, last_loss, timed;
static n21_j11_observation_t obs;
static bool wired_status(void *ctx, n21_status_rb_t *s)
{
    if (!f_status(ctx,s)) return false;
    s->permit_rb=downstream;
    return true;
}
#endif
enum { ARMED = 1, REPORTED = 2, ADMITTED = 4 };
static void board(char event)
{
    printf("%c %u %u\n", event, (unsigned)permit_rb(), (unsigned)F.pads_live);
    assert(fflush(stdout)==0);
#ifdef J4J
    unsigned old=status;
    assert(scanf("%u", &status)==1 && status<16);
    downstream=!!(status & 8);
    status &= 7;
    if (obs.valid && ((old ^ status) & REPORTED)) {
        if (status & REPORTED) {
            if (!obs.rises++) obs.high_us=F.now;
        } else obs.falls++;
    }
#else
    assert(scanf("%u", &status)==1 && status<8);
#endif
    bus.reg[0] = (bus.reg[0] & ~8u) | ((status & ARMED) ? 8u : 0u);
}
#ifdef J4J
static bool observe_start(void *ctx, uint64_t attempt)
{
    (void)ctx;
    obs=(n21_j11_observation_t){.attempt_us=attempt, .valid=!(status & REPORTED)};
    return obs.valid;
}
static bool observe_read(void *ctx, n21_j11_observation_t *e)
{
    (void)ctx;
    *e=obs;
    return true;
}
static void late_wake(void *ctx, uint32_t us)
{
    if (F.gate && !F.pads_live && obs.valid && !obs.rises && us>=625) {
        // Inject supply grant while the task sleeps. Record only the
        // simulated guard output. No timestamp comes from the stimulus.
        f_delay(ctx,625);
        board('G');
        assert(obs.rises==1 && obs.high_us==F.gate_rise_us+625);
        us+=1000-625;
    }
    f_delay(ctx,us);
}
#endif
// Drop J11 after U8 returned INPUT0, before the post-read checks.
static bool fault_on_return, lost_contact;
static size_t release_on_fourth(void *ctx, uint8_t addr, uint8_t reg, uint8_t rx[2], uint32_t left)
{
    size_t got = transfer(ctx,addr,reg,rx,left);
    if (F.gate && bus.step==4 && !lost_contact) {
        assert(status==(ARMED|REPORTED) && !F.pads_live);
        board('L');
        assert(!status);
        lost_contact=true;
    }
    return got;
}
static bool gate(void *ctx, bool on)
{
    if (!f_gate(ctx,on)) return false;
    board('S');
    return true;
}
static bool pads(void *ctx, bool on)
{
#ifdef J4J
    if (on && F.gate && last_loss) {
        last_loss=false;
        board('L');
        assert(!downstream && !status);
    }
#endif
    if (!f_outputs(ctx,on)) return false;
    board('S');
    return true;
}
static bool feedback(void *ctx, bool *high)
{
    bool raw_grant = false;
    if (!f_bias(ctx,&raw_grant)) return false;
    // The fake supply grant is a stimulus. Only the guard can return J4.1.
    board(raw_grant ? 'G' : 'S');
    *high = !!(status & REPORTED) || (fault_on_return && lost_contact);
    return true;
}
static void start_request(void)
{
    fault_on_return=lost_contact=false;
    reset_bus();
    board('R');
    bus.realtime=true;
    n21_config_t c=commissioned_cfg();
    c.require_j11=true;
    n21_hw_ops_t o=ops();
#ifdef J4J
    o.read_status=wired_status;
    if (timed) {
        c.require_j11_observation=true;
        o.arm_j11_observation=observe_start;
        o.read_j11_observation=observe_read;
        o.delay_us=late_wake;
    }
#endif
    o.ctx=&adapter;
    o.read_j11_armed=j11_p03_read;
    o.read_bias_good=feedback;
    o.run_gate=gate;
    o.pwm_outputs=pads;
    power_binding_t pb;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_BIND);
    assert(n21_set_aux_allowance(&B,G_aux) && power_service_bind(&pb));
    run_ms(100);
    assert(F.pads_live && !F.gate && !status);
    power_set_level(50);
    for (unsigned i=0; i<50 && !B.j11_seen_low; i++) run_ms(1);
    assert(B.j11_pending && B.j11_seen_low && inhibited() && !status);
}
static void press(void)
{
    board('P');
    for (int i=0;i<4;i++) {
        assert(!status);
        board('T');
    }
    assert(status==ARMED && !F.gate_on_calls);
}
static void drive(void)
{
    press();
    run_ms(30);
    assert(running() && B.gate_rises==1 && status==(ARMED|REPORTED|ADMITTED));
}
int main(void)
{
#ifdef J4J
    timed=strcmp(getenv("J4J_MODE"),"timed")==0;
#endif
    // The Rust parent supplies the supervisor, including contact edges,
    // asynchronous trips, capture of grant, and both feedback wires.
    for (const char *e="LWabcdefABCDEF"; *e; ++e) {
        start_request();
        drive();
        board(*e);
        // A real trip in the model removes local permission independently
        // of the C task, which has not yet run another control tick.
        assert(!status && running());
        run_ms(20);
        assert(inhibited() && B.fault==N21_FAULT_HW && !status);
        power_set_level(0);
        run_ms(30);
        power_set_level(50);
        run_ms(30);
        assert(inhibited() && B.gate_rises==1);
    }
    for (int stuck=0; stuck<2; stuck++) {
        start_request();
        press();
        adapter.read_pair=release_on_fourth;
        fault_on_return=stuck;
#ifdef J4J
        unsigned before=F.outputs_on;
#endif
        run_ms(10);
#ifdef J4J
        assert(lost_contact && !running() && !downstream && !status && F.outputs_on==before);
#else
        // A false J4.1 can fool the host for one tick. The separate local
        // veto must remain active even with both requested PWM inputs high.
        assert(lost_contact && running()==stuck && !status);
#endif
        run_ms(10);
        assert(inhibited() && B.fault==N21_FAULT_HW && !status);
    }
    start_request();
    press();
#ifdef J4J
    // Loss after the final software observation can still release pads.
    unsigned issued=F.outputs_on;
    last_loss=true;
    run_ms(10);
    assert(!last_loss && F.outputs_on==issued+1 && inhibited() && !downstream && !status);
    assert(B.fault==N21_FAULT_HW);
    run_ms(10);
    assert(inhibited() && B.fault==N21_FAULT_HW && !status);
    start_request();
    drive();
    board('Z');
    board('L');
    assert(running() && !status && downstream);
    run_ms(20);
    assert(inhibited() && !status && downstream);
    start_request();
    press();
#endif
    board('X');
    assert(!status);
    run_ms(20);
    assert(!F.gate_on_calls && inhibited() && B.j11_pending);
    power_set_level(0);
    run_ms(20);
    assert(inhibited() && !B.j11_pending);
    start_request();
    drive();
    power_set_level(0);
    run_ms(40);
    assert(!F.gate && !status && B.gate_rises==1);
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
    return 0;
}
