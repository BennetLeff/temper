#if !defined(HOST_BUILD) || defined(ESP_PLATFORM) || defined(NDEBUG)
#error "Commissioned binding host fixture only"
#endif
#define main owner_tests_main
#include "test_n21_binding.c"
#undef main

static bool armed, unreadable, cached, future, retract_on_gate, cancel_on_read;
static unsigned polls, count;
static bool ready(void *ctx, bool *high, uint64_t *stamp)
{
    polls++;
    *high = armed && !(F.gate && retract_on_gate);
    *stamp = cached ? B.j11_polled_us : f_now(ctx) + future;
    if (cancel_on_read) {
        cancel_on_read = false;
        power_set_level(0);
        power_set_level(50);
    }
    return !unreadable;
}
static void wake_one_us_late(void *ctx, uint32_t us)
{
    f_delay(ctx, us);
    /* Advance the observation clock, preserving the fake scheduler grid. */
    F.observed_until = F.now + 1;
}
static void wake_125_us_late(void *ctx, uint32_t us)
{
    f_delay(ctx, us + 125);
}
static bool slow_gpio(void *ctx, bool *high)
{
    bool ok = f_bias(ctx, high);
    if (F.gate) F.observed_until = F.now + 1;
    return ok;
}
static void setup(void)
{
    power_service_bootstrap();
    fake_reset(true);
    armed = unreadable = cached = future = retract_on_gate = cancel_on_read = false;
    polls = 0;
    n21_config_t c = commissioned_cfg();
    c.require_j11 = true;
    n21_hw_ops_t o = ops();
    o.read_j11_armed = ready;
    power_binding_t pb;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_BIND);
    assert(n21_set_aux_allowance(&B, G_aux));
    assert(pb.poll_quiet_start && power_service_bind(&pb));
}
static void init_checks(void)
{
    fake_reset(true);
    n21_config_t c = commissioned_cfg();
    n21_hw_ops_t o = ops();
    power_binding_t pb;
    c.require_j11 = true;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    o.read_j11_armed = ready;
    o.read_bias_good = NULL;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    o.read_bias_good = f_bias;
    c.start_check_us = 1999;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    c.start_check_us = 2000;
    c.mode = N21_MODE_BENCH;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_ERROR && inhibited());
    c.mode = N21_MODE_INHIBITED;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_INHIBITED && inhibited());
    puts("5 initialization checks passed");
}
static void begin(void)
{
    power_set_level(50);
    for (unsigned i=0; i<50 && !B.j11_pending; i++) run_ms(1);
    assert(B.j11_pending && !B.j11_seen_low && inhibited() && !test_pwm_generation());
}
static void request(void)
{
    setup();
    run_ms(100);
    assert(F.pads_live && !F.gate && test_pwm_generation());
    begin();
}
static void wait_low(void)
{
    unsigned p = polls;
    run_ms(10);
    assert(polls == p+1 && B.j11_seen_low && B.j11_pending && inhibited());
    assert(!test_pwm_generation() && !F.delays);
}
static void refused(const char *name, unsigned rises)
{
    assert(inhibited() && !B.j11_pending && !test_pwm_generation());
    assert(F.gate_on_calls == rises);
    unsigned outputs = F.outputs_on;
    power_set_level(0);
    armed = false;
    run_ms(30);
    power_set_level(50);
    run_ms(70);
    armed = true;
    run_ms(30);
    assert(inhibited() && F.gate_on_calls == rises && outputs == F.outputs_on);
    printf("Refused %s, %u gate-on calls\n",name,rises);
    count++;
}
static void success(void)
{
    request(); wait_low();
    unsigned samples = B.samples;
    run_ms(1800);
    assert(!F.delays && B.j11_pending && inhibited() && B.samples > samples);
    armed = true;
    run_ms(10);
    assert(running() && F.gate_on_calls == 1 && F.delays == 1);
    assert(F.now - F.gate_rise_us >= 2000 && !test_pwm_generation());
    run_ms(20);
    assert(test_pwm_generation() && B.gate_rises == 1);
    for (unsigned i=0; i<20; i++) {power_set_level(50);run_ms(10);}
    assert(running() && B.gate_rises == 1);
    power_set_level(0);
    assert(!F.gate);
    armed = false;
    run_ms(50);
    begin();
    run_ms(20);
    assert(B.j11_seen_low && !F.gate);
    armed = true;
    run_ms(10);
    assert(B.gate_rises == 2 && running());
    puts("Two starts, twenty repeated demands, 1800 ms quiet wait and fresh capture passed");
}
int main(void)
{
    setbuf(stdout,NULL);
    init_checks();
    success();
    setup(); armed=true; run_ms(100); refused("stale at prearm",0);
    request(); armed=true; run_ms(10); refused("high before quiet low",0);
    request(); cached=true; run_ms(10); refused("stale low",0);
    request(); wait_low(); cached=true; armed=true; run_ms(10); refused("stale high",0);
    request(); wait_low(); future=true; armed=true; run_ms(10); refused("future timestamp",0);
    request(); wait_low(); unreadable=true; run_ms(10); refused("unreadable poll",0);
    request(); wait_low(); F.permit=false;
    assert(!n21_request_interlock_reset(&B,true) && !F.resets);
    run_ms(10); refused("reset during wait",0);
    request(); wait_low(); power_set_level(0); armed=true; run_ms(10); refused("cancel during wait",0);
    request(); wait_low(); armed=true; cancel_on_read=true; run_ms(10); refused("withdraw/reassert during poll",0);
    request(); wait_low(); F.line_present=false; run_ms(70); refused("line loss pending",0);
    request(); wait_low(); F.rail_ok=false; armed=true; run_ms(10); refused("interlock lost",0);
    request(); wait_low(); F.acquiring=false; armed=true; run_ms(10); refused("ADC stops",0);
    request(); wait_low(); F.bias_stuck_high=true; run_ms(10); refused("J4.1 high before gate",0);
    request(); wait_low(); F.bias_rise_us=2001; armed=true; run_ms(10); refused("J4.1 late",1);
    request(); wait_low(); B.ops.delay_us=wake_one_us_late; armed=true;
    run_ms(10); refused("wake at +2001 us despite valid high",1);
    request(); wait_low(); B.ops.delay_us=wake_125_us_late; F.bias_rise_us=2001; armed=true;
    run_ms(10); refused("late rise hidden by 125 us oversleep",1);
    request(); wait_low(); B.ops.read_bias_good=slow_gpio; armed=true;
    run_ms(10); refused("J4.1 read completes at +2001 us",1);
    request(); wait_low(); F.bias_rise_us=2000; armed=true; run_ms(10);
    assert(running() && B.gate_rises==1);
    puts("J4.1 high and observation exactly at +2000 us accepted.");
    request(); wait_low(); retract_on_gate=true; armed=true; run_ms(10); refused("ready lost during rise",1);
    request(); wait_low(); armed=true; run_ms(10); F.bias_ok=false; run_ms(10); refused("J4.1 lost running",1);
    request(); wait_low(); armed=true; run_ms(10); armed=false; run_ms(10); refused("ready lost running",1);
    request(); wait_low(); armed=true; run_ms(10); power_set_level(0); run_ms(50);
    begin(); run_ms(10); refused("high held across normal withdrawal",1);
    request(); run_ms(4990); assert(B.j11_pending && !F.delays); armed=true;
    run_ms(10); refused("at 5 s expiry",0);
    request(); run_ms(4980); armed=true; run_ms(10); assert(running() && B.gate_rises == 1);
    puts("Last tick before 5 s accepted. Delayed high within window is indistinguishable.");
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
    printf("%u refusals verified, no C39 startup order breaches\n", count);
}
