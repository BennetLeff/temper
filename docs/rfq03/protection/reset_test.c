/* Compile against both copies of the same R8 binding. No hardware access. */
#define main r8_binding_suite
#include "test_n21_binding.c"
#undef main

bool trial_wait(n21_binding_t *b, uint64_t start, uint32_t us);

enum scenario {
    OK, SHORT, STALL, BACK, BUS, RAIL, SUPERVISOR, READ_FAIL, BIAS, PROOF, GRANTED,
    PERMIT_HIGH, ADC_BAD, ADC_STALE, FAULT, GATE, PADS, SESSION, CONCEALED
};
static enum scenario scenario;

static void observe(void *ctx, uint32_t us)
{
    (void)ctx;
    assert(us == 1000);
    F.delays++;
    if (scenario == BACK) { F.now--; return; }
    if (scenario == STALL) return;
    if (scenario == SHORT) { F.now += 999; return; }
    if (scenario == CONCEALED) {
        /* Neither endpoint sees this interval. Deliberate failing coverage control. */
        F.now += 400;
        F.bus_fault = true;
        F.now += 200;
        F.bus_fault = false;
        F.now += 400;
        return;
    }
    F.now += us;
    switch (scenario) {
    case BUS: F.bus_fault = true; break;
    case RAIL: F.rail_ok = false; break;
    case SUPERVISOR: F.sup_run_ok = false; break;
    case READ_FAIL: F.status_fail = true; break;
    case BIAS: F.bias_stuck_high = true; break;
    case PROOF: proof_refused = true; break;
    case GRANTED: F.permit = true; break;
    case PERMIT_HIGH: F.permit_stuck_high = true; break;
    case ADC_BAD: B.invalid_pending = true; break;
    case ADC_STALE: F.now += B.cfg.sample_max_age_us; break;
    case FAULT: B.fault = N21_FAULT_HW; break;
    case GATE: B.gate_on = true; break;
    case PADS: B.pads_live = true; break;
    case SESSION: B.bench_active = true; break;
    default: break;
    }
}

static void prepare(enum scenario s)
{
    fake_reset(true);
    scenario = s;
    F.permit = false;
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    n21_hw_ops_t o = ops();
    o.delay_us = observe;
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    F.now += 625;
    n21_acquire_step(&B);
}

int main(void)
{
    prepare(OK);
    F.bus_fault = true;
    assert(!n21_request_interlock_reset(&B, true) && !F.resets && !F.delays);
    F.bus_fault = false;
    uint64_t start = F.now;
    assert(!n21_request_interlock_reset(&B, false) && !F.resets && !F.delays);
    assert(n21_request_interlock_reset(&B, true) && F.resets == 1);
    assert(B.last_reset_us == F.now && !F.gate && !F.pads_live);
    uint64_t elapsed = F.now - start;
    unsigned accepted = 0;
    for (int i = SHORT; i < CONCEALED; i++) {
        prepare((enum scenario)i);
        bool issued = n21_request_interlock_reset(&B, true);
        accepted += issued;
        assert(F.resets == (unsigned)issued && B.have_reset == issued);
    }
    prepare(OK);
    B.have_reset = true;
    B.last_reset_us = F.now + 1;
    bool rollback = n21_request_interlock_reset(&B, true);
    assert(F.resets == (unsigned)rollback);
    prepare(OK);
    bool early = trial_wait(&B, F.now + 1, 2000);
    printf("First request delay %llu us. Adverse schedules accepted %u/%u. Backward clock accepted at reset %u, wait %u.\n",
           (unsigned long long)elapsed, accepted, (unsigned)CONCEALED - 1, (unsigned)rollback, (unsigned)early);
    for (unsigned delta = 999999; delta <= 1000000; delta++) {
        prepare(OK);
        B.have_reset = true;
        B.last_reset_us = F.now - delta;
        bool issued = n21_request_interlock_reset(&B, true);
        assert(issued == (delta == 1000000) && F.resets == (unsigned)issued);
    }
    prepare(CONCEALED);
    assert(n21_request_interlock_reset(&B, true));
    if (F.delays) puts("Residual: 200 us fault entirely between observations was invisible.");
    return 0;
}
