#if !defined(HOST_BUILD) || defined(ESP_PLATFORM) || !defined(TRIAL) || defined(NDEBUG)
#error "Requires host assertions and explicit trial mode"
#endif
#define main owner_tests_main
#include "test_n21_binding.c"
#undef main

enum scenario {
    HEALTHY, ABSENT, LOW, READ_FAIL, STUCK, PERMIT_HIGH, PERMIT_LOW,
    LATE_STUCK, RISE_FAIL, FALSE_ON_RISE, LOST_AFTER_READ, DROP_WRITE, TOO_LATE
};
static const char *const labels[] = {
    "healthy", "missing callback", "return low", "unreadable", "stuck high",
    "local permit high", "local permit low", "high after idle", "failed rise read",
    "false high on rise", "lost after read", "PWM-off write lost", "rise at 2001 us"
};
static enum scenario mode;
static bool readback(void *ctx, bool *high)
{
    bool ok = f_bias(ctx, high);
    if (F.gate) {
        if (mode == RISE_FAIL) return false;
        if (mode == FALSE_ON_RISE) *high = true;
        if (mode == LOST_AFTER_READ) F.bias_ok = false;
    }
    return ok;
}
static bool failed_off(void *ctx, bool live)
{
    return live && f_outputs(ctx, true);
}
static void show(const char *name)
{
    printf("%-19s %d    %d    %d        %d       %d\n", name,
           F.gate, F.pads_live, B.fault != N21_FAULT_NONE, B.bias_refused, B.gate_rises);
}
static void setup(enum scenario k)
{
    fake_reset(true);
    mode = k;
    if (k == ABSENT) F.bias_fitted = false;
    if (k == LOW || k == FALSE_ON_RISE) F.bias_ok = false;
    if (k == READ_FAIL) F.bias_read_fail = true;
    if (k == STUCK) F.bias_stuck_high = true;
    if (k == PERMIT_HIGH) F.permit_stuck_high = true;
    if (k == PERMIT_LOW) F.permit_stuck_low = true;
    if (k == TOO_LATE) F.bias_rise_us = 2001;
}
static void commissioned(enum scenario k)
{
    setup(k);
    bool bound = bind_commissioned(commissioned_cfg());
    if (k == ABSENT && TRIAL) {
        assert(!bound && !B.initialized && inhibited() && !F.outputs_on && !F.gate_on_calls);
        show(labels[k]);
        return;
    }
    assert(bound);
    if (F.bias_fitted) B.ops.read_bias_good = readback;
    run_ms(100);
    if (k == LATE_STUCK) F.bias_stuck_high = true;
    if (k == DROP_WRITE) B.ops.pwm_outputs = failed_off;
    unsigned releases = F.outputs_on;
    power_set_level(50);
    run_ms(300);
    show(labels[k]);
    if (k == DROP_WRITE) {
        assert(!F.gate && F.pads_live && !B.pads_live && B.fault == N21_FAULT_HW);
        return;
    }
    if (k == PERMIT_HIGH || k == PERMIT_LOW) {
        assert(inhibited() && !test_pwm_generation());
        assert(B.gate_rises == (k == PERMIT_LOW));
        return;
    }
    if (k == HEALTHY || k == FALSE_ON_RISE || k == LOST_AFTER_READ) {
        assert(F.gate && F.pads_live && B.fault == N21_FAULT_NONE && B.gate_rises == 1);
        if (k != HEALTHY) assert(!F.bias_ok);
        return;
    }
    if (TRIAL) {
        bool pre = k == READ_FAIL || k == STUCK;
        assert(B.fault == N21_FAULT_HW && inhibited() && releases == F.outputs_on);
        if (pre) assert(!F.outputs_on);
        assert(B.gate_rises == (unsigned)(!pre && k != LATE_STUCK));
        unsigned rises = B.gate_rises;
        power_set_level(0);
        run_ms(30);
        F.bias_ok = true;
        F.bias_stuck_high = F.bias_read_fail = false;
        B.ops.read_bias_good = f_bias;
        F.bias_rise_us = 530;
        power_set_level(50);
        run_ms(300);
        assert(inhibited() && B.gate_rises == rises && B.fault == N21_FAULT_HW);
        assert(F.outputs_on == releases);
    } else {
        bool refused = k == LOW || k == READ_FAIL || k == RISE_FAIL || k == TOO_LATE;
        assert(F.gate == !refused && F.pads_live && B.bias_refused == refused);
        assert(B.fault == N21_FAULT_NONE && B.gate_rises == 1);
    }
}
static void bench(enum scenario k)
{
    setup(k);
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    n21_hw_ops_t o = ops();
    if (F.bias_fitted) o.read_bias_good = readback;
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    F.now += 625;
    n21_acquire_step(&B);
    bool started = n21_bench_start(&B, 50, true);
    assert(started == (k == HEALTHY || k == FALSE_ON_RISE));
    if (started) {
        assert(F.gate && F.pads_live);
        n21_bench_stop(&B);
    } else if (k == LOST_AFTER_READ) assert(F.outputs_on == 1);
    else assert(!F.outputs_on);
    assert(inhibited());
    printf("%-19s %d       %u\n", labels[k], started, F.outputs_on);
}
int main(void)
{
    setbuf(stdout, NULL);
    puts("Commissioned        gate pads fault    refused attempts");
    for (int k = HEALTHY; k <= TOO_LATE; ++k) commissioned(k);
    puts("Bench               started PWM releases");
    for (int k = HEALTHY; k <= TOO_LATE; ++k) {
        if (k != DROP_WRITE && k != LATE_STUCK) bench(k);
    }
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
    puts("24 scenario expectations matched");
}
