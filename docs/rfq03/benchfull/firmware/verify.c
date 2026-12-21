#include "handoff.h"
#define main original_suite
#include "test_n21_binding.c"
#undef main

static void reset_edges(void)
{
    trial_t t = {0};
    fake_reset(true);
    F.permit = false;
    assert(bind_commissioned(commissioned_cfg()));
    power_set_level(40); // pre-existing request, as in test_pre_arm_and_permit
    run_ms(300);
    assert(inhibited());
    assert(!trial_reset(&t, &B, true, true)); // boot held
    assert(!trial_reset(&t, &B, false, true));
    assert(!trial_reset(&t, &B, true, false)); // start held
    assert(!trial_reset(&t, &B, false, true));
    F.bus_fault = true;
    assert(!trial_reset(&t, &B, true, true));
    F.bus_fault = false;
    assert(!trial_reset(&t, &B, true, true)); // no retry on clear
    assert(F.resets == 0);
    assert(!trial_reset(&t, &B, false, true));
    assert(trial_reset(&t, &B, true, true));
    run_ms(300);
    assert(F.permit && F.resets == 1 && !F.gate && F.gate_on_calls == 0);
    assert(!trial_reset(&t, &B, true, true));
    power_set_level(40); // distinct new demand
    run_ms(300);
    assert(F.gate && F.pads_live);
    assert(!trial_reset(&t, &B, false, true));
    assert(!trial_reset(&t, &B, true, true) && F.resets == 1);
    pwm_disable_all();
    puts("reset: held, coincident demand and fault refused, no automatic reheat");
}

static void simulate(void (*model)(void), unsigned percent)
{
    fake_reset(true);
    model();
    assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
    run_ms(100);
    power_set_level(percent);
    run_ms(2500);
}

// Synthetic positive control only. No change to the 5% application request.
static void positive_control(void) { simulate(model_pan,25); }

static void detect_at_application_request(void)
{
    void (*model[])(void) = {model_pan, model_cast_iron, model_no_pan};
    const char *name[] = {"loaded","cast iron","no pan"};
    for (unsigned i=0; i<3; ++i) {
        trial_t t={0};
        fake_reset(true);
        model[i]();
        assert(bind_commissioned(loop_cfg(TANK_CEILING_DEFAULT_A)));
        run_ms(100);
        power_set_level(5);
        unsigned positives=0;
        for (unsigned n=0;n<250;++n) {
            run_ms(10);
            if (trial_pan(&t,&B)) positives++;
        }
        float lag=B.tm.last_half.phi_mean_rad*57.29578f;
        printf("5%% %s: %u positives in 250 polls, gate %d, fit %d, lag %.2f, rms %.2f A\n",
               name[i], positives, F.gate, B.tf.have_fit, lag, B.tm.last_half.est.tank_rms_a);
        assert(!positives && !B.tf.pan_present && !B.tf.have_fit);
        if (!i) assert(lag>B.cfg.freq.fit_lag_max_deg);
        if (i==1) assert(B.cycle_hz==60000 && F.gate);
        if (i==2) assert(!F.gate && B.pan_refusal==N21_PAN_NO_PAN_STOP);
        pwm_disable_all();
    }
}

static void evidence(void)
{
    trial_t t = {0};
    positive_control();
    assert(trial_pan(&t,&B));
    assert(!trial_pan(&t,&B)); // cannot count it twice
    run_ms(10);
    assert(trial_pan(&t,&B));
    run_ms(10);
    B.invalid_pending = true;
    assert(!trial_pan(&t,&B) && B.invalid_pending);
    B.invalid_pending = false;
    assert(!trial_pan(&t,&B));
    run_ms(10);
    B.last_sample_us = F.now - B.cfg.sample_max_age_us - 1;
    assert(!trial_pan(&t,&B));
    run_ms(10);
    B.tf.q = NAN;
    assert(!trial_pan(&t,&B));
    positive_control();
    t = (trial_t){0};
    F.now += 12001;
    B.last_sample_us = F.now;
    assert(!trial_pan(&t,&B));
    positive_control();
    t = (trial_t){0};
    B.pan_refusal = N21_PAN_NO_PAN_STOP;
    assert(!trial_pan(&t,&B));
    positive_control();
    t = (trial_t){0};
    B.tf.pan_present = false;
    assert(!trial_pan(&t,&B));
    pwm_disable_all();
    puts("pan: distinct estimator evidence only, invalid and stale inputs refused");
}

static char trace[32];
static unsigned at;
static bool outputs_trace(void *ctx, bool live)
{
    assert(!live && at + 1 < sizeof trace);
    trace[at++] = 'P';
    return f_outputs(ctx,live);
}
static bool gate_trace(void *ctx, bool on)
{
    assert(!on && at + 1 < sizeof trace);
    trace[at++] = 'G';
    return f_gate(ctx,on);
}
static void stopping(void)
{
    // Reproduce the two native-21 calls at state_cooldown_entry(), before the fan command.
    simulate(model_pan,5);
    assert(F.gate && F.pads_live);
    B.ops.run_gate = gate_trace;
    B.ops.pwm_outputs = outputs_trace;
    power_set_level(0);
    pwm_set_duty_cycle(0);
    assert(!strcmp(trace, "GG") && !F.gate && F.pads_live);
    puts("cooldown: RUN_EN falls, PWM pads remain live in the fake");
    B.ops.run_gate = f_gate;
    B.ops.pwm_outputs = f_outputs;
    pwm_disable_all();
    for (int trial = 0; trial < 4; ++trial) {
        simulate(model_pan,5);
        assert(F.gate && F.pads_live && B.fault == N21_FAULT_NONE);
        at = 0;
        memset(trace,0,sizeof trace);
        B.ops.run_gate = gate_trace;
        B.ops.pwm_outputs = outputs_trace;
        F.outputs_fail = trial == 2;
        if (trial == 3) B.fault = N21_FAULT_HW;
        if (trial == 0) pwm_disable_all();
        else trial_stop(&B);
        printf("stop %d, P=pad inhibit G=request low: %s\n",trial,trace);
        assert(!strcmp(trace, trial == 0 || trial == 3 ? "GP" : "PGP"));
        assert(inhibited());
        if (trial >= 2) assert(B.fault == N21_FAULT_HW);
        B.ops.run_gate = f_gate;
        B.ops.pwm_outputs = f_outputs;
        unsigned starts = F.gate_on_calls;
        run_ms(300);
        assert(inhibited() && F.gate_on_calls == starts);
        printf("  after 300 ms: RUN_EN %d, pads live %d\n",F.gate,F.pads_live);
    }
}
int main(void)
{
    setbuf(stdout,NULL);
    assert(!power_service_pan_pulse(20));
    reset_edges();
    detect_at_application_request();
    evidence();
    stopping();
    puts("Host experiments passed. No ring-down, target or hardware claim.");
    return 0;
}
