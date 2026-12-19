#if !defined(HOST_BUILD) || defined(ESP_PLATFORM) || defined(NDEBUG)
#error "Observation study is host-only"
#endif
#define main owner_tests_main
#include "test_n21_binding.c"
#undef main

enum condition { CLEAN, ARM_FAIL, NO_SNAPSHOT, STALE, OVERFLOWED, MISSED, REPLAY,
                 GLITCH, REEDGE, NO_LOW, EARLY, FUTURE, WRONG_FINAL, CANCEL,
                 FAIL_FINAL, LOST_HIGH, FROZEN, WRITE_DELAY, ARM_SLOW, READ_SLOW };
static struct {
    enum condition fault;
    uint64_t token;
    unsigned reads, oversleep;
    bool pressed;
} t;

static bool arm(void *ctx, uint64_t token)
{
    (void)ctx;
    assert(inhibited() && token && token > t.token);
    t.token = token;
    t.reads = 0;
    if (t.fault == ARM_SLOW) F.observed_until = token + 2001;
    return t.fault != ARM_FAIL;
}
static bool snapshot(void *ctx, n21_j11_observation_t *e)
{
    assert(F.gate && !F.pads_live && t.token);
    t.reads++;
    *e = (n21_j11_observation_t){.valid=true, .attempt_us=t.token, .rises=1,
                                 .high_us=F.gate_rise_us + F.bias_rise_us};
    switch (t.fault) {
        case NO_SNAPSHOT: return false;
        case STALE: e->attempt_us--; break;
        case OVERFLOWED: e->valid=false; break;
        case MISSED: e->rises=0; break;
        case REPLAY: e->rises=2; break;
        case GLITCH: e->falls=1; break;
        case EARLY: e->high_us=F.gate_rise_us; break;
        case FUTURE: e->high_us=f_now(ctx)+1; break;
        case LOST_HIGH: F.bias_ok=false; break;
        case FROZEN: e->high_us=1; break;
        default: break;
    }
    if (t.reads==2) {
        switch (t.fault) {
            case WRONG_FINAL: e->high_us++; break;
            case FAIL_FINAL: return false;
            case REEDGE: e->falls++; e->rises++; break;
            case CANCEL: power_set_level(0); power_set_level(50); break;
            case READ_SLOW: F.observed_until=F.gate_rise_us+4001; break;
            default: break;
        }
    }
    return true;
}
static bool observe(void *ctx, bool *high, uint64_t *us)
{
    *us=f_now(ctx);
    *high=t.pressed;
    return true;
}
static bool write_gate(void *ctx, bool on)
{
    bool rising = on && !F.gate;
    if (!f_gate(ctx,on)) return false;
    if (rising && t.fault==WRITE_DELAY) F.now+=125;
    return true;
}
static void delay(void *ctx, uint32_t us)
{
    f_delay(ctx,us+t.oversleep);
}
static n21_hw_ops_t fixture(void)
{
    n21_hw_ops_t o=ops();
    o.read_j11_armed=observe;
    o.run_gate=write_gate;
    o.delay_us=delay;
    o.arm_j11_observation=arm;
    o.read_j11_observation=snapshot;
    return o;
}
static void init_checks(void)
{
    fake_reset(true);
    n21_config_t c=commissioned_cfg();
    assert(!c.require_j11_observation);
    c.require_j11_observation=true;
    power_binding_t pb;
    n21_hw_ops_t o=fixture();
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    c.require_j11=true;
    o.arm_j11_observation=NULL;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    o=fixture();
    o.read_j11_observation=NULL;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    puts("Timestamped mode default off. Three invalid observer configurations refused.");
}
static void start(enum condition fault,unsigned rise,unsigned late,bool accept)
{
    power_service_bootstrap();
    fake_reset(true);
    memset(&t,0,sizeof t);
    t.fault=fault;
    t.oversleep=late;
    F.bias_rise_us=rise;
    n21_config_t c=commissioned_cfg();
    c.require_j11=c.require_j11_observation=true;
    n21_hw_ops_t o=fixture();
    power_binding_t pb;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_BIND);
    assert(n21_set_aux_allowance(&B,G_aux) && power_service_bind(&pb));
    run_ms(100);
    assert(F.pads_live && !F.gate);
    power_set_level(50);
    for (unsigned i=0;i<50 && !(B.j11_pending && B.j11_seen_low);i++) run_ms(1);
    assert(B.j11_pending && B.j11_seen_low && inhibited());
    unsigned outputs=F.outputs_on;
    t.pressed=true;
    run_ms(10);
    assert(!B.j11_pending && t.token);
    assert(F.gate_on_calls==(unsigned)(fault!=ARM_FAIL && fault!=ARM_SLOW));
    if (accept) {
        assert(running() && t.reads==2 && B.gate_rises==1 && F.outputs_on==outputs+1);
        assert(F.now - F.gate_rise_us >= 2000);
    } else {
        assert(inhibited() && B.fault==N21_FAULT_HW && F.outputs_on==outputs);
        power_set_level(0);
        run_ms(20);
        power_set_level(50);
        run_ms(20);
        assert(inhibited() && F.outputs_on==outputs);
    }
}
int main(void)
{
    setbuf(stdout,NULL);
    init_checks();
    unsigned good=0,bad=0;
    for (unsigned rise=1998;rise<=2002;rise++) {
        for (unsigned late=0;late<=2125;late+=125) {
            bool ok=rise<=2000 && late<=2000;
            start(CLEAN,rise,late,ok);
            if (ok) good++; else bad++;
        }
    }
    assert(good==51 && bad==39);
    puts("90 arrival and wake combinations. 51 timely with bounded wake, 39 late observation or wake refusals.");
    for (enum condition f=ARM_FAIL;f<=READ_SLOW;f++) {
        start(f,f==NO_LOW?0:f==WRITE_DELAY?2001:530,125,false);
    }
    printf("%d additional malformed, stale, withdrawal and timing cases blocked before pad release.\n",READ_SLOW);
    start(CLEAN,530,1000,true);
    uint64_t first=t.token;
    power_set_level(0);
    t.pressed=false;
    run_ms(50);
    assert(!F.gate);
    power_set_level(50);
    for (unsigned i=0;i<50 && !(B.j11_pending && B.j11_seen_low);i++) run_ms(1);
    assert(B.j11_pending && B.j11_seen_low && inhibited());
    t.pressed=true;
    run_ms(10);
    assert(running() && B.gate_rises==2 && t.token>first && t.reads==2);
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
    puts("Two starts with distinct attempts and 1 ms late wakes. No early PWM release.");
}
