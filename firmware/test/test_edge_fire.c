/* EDGE-TEST.md step 2 on the real binding: what must be true before a shot, and that everything is off after it, whatever happened. */
#define main binding_tests_main
#include "test_n21_binding.c"
#undef main
#include "edge_play.h"

typedef struct {
    unsigned trials, shots;
    edge_plan_t last;
    play_t play, trial;         /* what the pads do in a shot, in a trial */
    bool dead;                  /* the pulse hardware refuses */
    bool line_low;              /* J4.16 */
    bool latch_trips;           /* the board's latch goes with PERMIT */
    double took_ms;
    uint64_t shot_us;
    double drop_v;              /* the bus after the trial */
    bool mains_after_trial;
    bool fault_in_shot;         /* the measuring task latches meanwhile */
    uint32_t guard_ms;          /* longest asked of the timer that ends everything */
} rig_t;
static rig_t R;
static n21_config_t C;
static n21_hw_ops_t O;

static void bus(double v) { F.vbus_force_mv = (float)((N21_VBUS_BIAS_V + N21_VBUS_V_PER_V * v) * 1e3); }
static bool r_fire(void *c, const edge_plan_t *p, bool live, edge_seen_t *s)
{
    (void)c;
    memset(s, 0, sizeof *s);
    assert(!F.pads_live);                                       /* they are never released in this image */
    assert(live ? F.gate && permit_rb() && F.cutoff : !F.gate); /* the timer that ends everything is running; a trial has the drivers off */
    if (live) assert(F.now - F.gate_rise_us >= 2000 && F.bias_read_since_rise);
    if (R.dead) return false;
    R.last = *p;
    play(p, permit_rb(), live ? &R.play : &R.trial, s);
    if (live) { R.shots++; R.shot_us = F.now; } else R.trials++;
    if (live && R.fault_in_shot) B.fault = N21_FAULT_TANK_PEAK;
    if (live && R.play.permit_falls_ns >= 0 && R.latch_trips) F.permit = false;
    F.now += (uint64_t)(R.took_ms * 1000);
    if (!live && R.drop_v > 0) { bus(R.drop_v); n21_acquire_step(&B); }
    if (!live && R.mains_after_trial) { F.line_present = true; for (int k = 0; k < 40; k++) { F.now += 625; n21_acquire_step(&B); } }
    return true;
}
static bool r_guard(void *c, uint32_t ms) { if (ms > R.guard_ms) R.guard_ms = ms; return f_guard(c, ms); }
static bool r_dark(void *c) { (void)c; return !R.line_low; }
static bool r_outputs(void *c, bool live) { assert(!live); return f_outputs(c, live); }
static void rest_ms(unsigned ms) { for (unsigned k = 0; k < ms * 1000 / 625; k++) { F.now += 625; n21_acquire_step(&B); } }

/* A bench with the laboratory supply at v, on for longer than the wait. */
static void bench(double v)
{
    fake_reset(true);
    R = (rig_t){.play = PLAY_WELL, .trial = PLAY_WELL};
    F.line_present = false;
    F.film = false;
    bus(v);
    C = commissioned_cfg();
    C.mode = N21_MODE_BENCH;
    O = ops();
    O.edge_fire = r_fire;
    O.line_dark = r_dark;
    O.pwm_outputs = r_outputs;
    O.bench_guard = r_guard;
    assert(n21_binding_init(&B, &C, &O, NULL) == N21_INIT_BENCH);
    rest_ms(10100);
}
static const edge_order_t LOW = {EDGE_HA, 0, 0};
static bool all_off(void) { return !F.gate && !F.pads_live && !B.gate_on && !B.pads_live && !B.bench_active && !F.cutoff; }
static edge_result_t ask(edge_order_t o)
{
    uint32_t cut;
    const unsigned was = R.shots;
    const edge_result_t r = n21_edge_fire(&B, &o, true, &cut);
    assert(all_off());
    assert(R.shots == was + (r == EDGE_FIRED || r >= EDGE_FIRED_UNSEEN)); /* one at most, and it says so */
    return r;
}
static edge_order_t at(unsigned q, unsigned v, unsigned a) { return (edge_order_t){(uint8_t)q, (uint8_t)v, (uint8_t)a}; }

static void test_whole_table(void)
{
    bench(50);
    uint64_t last = 0;
    for (int k = 0; k < PLAY_ALL; k++) {
        const edge_order_t o = play_nth(k);
        bus(EDGE_VOLT[o.volt]);
        rest_ms(10000);
        const unsigned rises = F.gate_on_calls;
        assert(ask(o) == EDGE_FIRED && R.last.pad == o.pad && !!R.last.first_ns == !!o.amp && F.gate_on_calls == rises + 1);
        assert(!last || R.shot_us - last >= EDGE_WAIT_US);
        last = R.shot_us;
        /* and nothing more by itself */
        const unsigned shots = R.shots, trials = R.trials;
        rest_ms(300);
        assert(R.shots == shots && R.trials == trials && F.gate_on_calls == rises + 1 && all_off());
    }
    assert(R.shots == 16 && B.fault == N21_FAULT_NONE);
    /* with every step open: 100 V from 10 A on and 170 V are refused, not fired and not tried */
    rest_ms(10100);
    const unsigned trials = R.trials;
    for (unsigned q = 0; q < 4; q++) for (unsigned v = 1; v < 3; v++) for (unsigned a = 0; a < 3; a++) if (v == 2 || a) {
        for (int real = 0; real < 2; real++) { bus(real && v == 2 ? 170 : 100); rest_ms(20); assert(ask(at(q, v, a)) == EDGE_NO_IMAGE_STATE); }
    }
    /* and what is offered, on a bus over 110 V: a supply set wrong, or the mains */
    static const double HIGH[] = {111, 115, 120, 150, 170, 187, 200};
    for (unsigned k = 0; k < sizeof HIGH / sizeof HIGH[0]; k++) for (int c = 0; c < PLAY_CELLS; c++) { bus(HIGH[k]); rest_ms(20); assert(ask(play_nth(c)) == EDGE_NO_HIGH_BUS); }
    assert(R.shots == 16 && R.trials == trials && B.fault == N21_FAULT_NONE);
    bus(109); rest_ms(20); assert(ask(at(0, 1, 0)) == EDGE_FIRED);
    assert(R.guard_ms == 50); /* everything off after that, whatever hangs */
}

static void test_wait(void)
{
    bench(50);
    assert(ask(LOW) == EDGE_FIRED);
    for (unsigned ms = 0; ms < 9950; ms += 199) { assert(ask(LOW) == EDGE_NO_WAIT); rest_ms(199); }
    rest_ms(100);
    assert(ask(LOW) == EDGE_FIRED);
    /* a restart is no way round it */
    assert(n21_binding_init(&B, &C, &O, NULL) == N21_INIT_BENCH);
    rest_ms(9000);
    assert(ask(LOW) == EDGE_NO_WAIT);
    rest_ms(1100);
    assert(ask(LOW) == EDGE_FIRED);
    /* a shot that did not come off counts too */
    bench(50);
    F.guard_fail = true;
    assert(ask(LOW) == EDGE_NO_START && R.shots == 0);
}

static void test_ladder_here(void)
{
    bench(100);
    assert(ask(at(0, 1, 0)) == EDGE_NO_LADDER && ask(at(3, 1, 0)) == EDGE_NO_LADDER && !R.shots && !R.trials);
    bench(50);
    assert(ask(at(0, 0, 1)) == EDGE_NO_LADDER);
    assert(ask(LOW) == EDGE_FIRED);
    rest_ms(10100);
    assert(ask(at(0, 0, 2)) == EDGE_NO_LADDER && ask(at(0, 0, 1)) == EDGE_FIRED);
    /* one that was not seen, or was cut, is no step to stand on */
    bench(50);
    R.play.late_ns = 25000;
    assert(ask(LOW) == EDGE_FIRED_UNSEEN && B.fault == N21_FAULT_NONE);
    rest_ms(10100);
    R.play = PLAY_WELL;
    assert(ask(at(0, 0, 1)) == EDGE_NO_LADDER && ask(LOW) == EDGE_FIRED);
    /* the bus was down or not read: another coil may be on, so from the bottom again. A sag to 30 V is no such thing */
    for (int k = 0; k < 4; k++) {
        bench(50);
        for (unsigned a = 0; a < 3; a++) { assert(ask(at(0, 0, a)) == EDGE_FIRED); rest_ms(10100); }
        if (k == 0) bus(24);
        if (k == 1) F.adc_fail = true;
        if (k == 2) F.now += 150000;    /* the measuring task stood still */
        if (k == 3) bus(30);
        rest_ms(5);
        F.adc_fail = false;
        bus(100);
        rest_ms(50);
        assert(ask(at(1, 1, 0)) == (k == 3 ? EDGE_FIRED : EDGE_NO_LADDER));
        if (k == 3) continue;
        assert(!B.edge_ladder.done);
        bus(50);
        rest_ms(50);
        assert(ask(at(1, 0, 1)) == EDGE_NO_LADDER);
        if (k == 1) assert(ask(LOW) == EDGE_NO_BUS); /* the bad reading, said once */
        assert(ask(LOW) == EDGE_FIRED);
        rest_ms(10100);
        assert(ask(at(1, 0, 1)) == EDGE_FIRED); /* and up again */
    }
    /* higher volts only after 20 A at the volts below */
    bench(50);
    assert(ask(LOW) == EDGE_FIRED);
    rest_ms(10100);
    assert(ask(at(0, 0, 1)) == EDGE_FIRED);
    bus(100);
    rest_ms(10100);
    assert(ask(at(0, 1, 0)) == EDGE_NO_LADDER);
    /* and a restart begins at the bottom */
    assert(n21_binding_init(&B, &C, &O, NULL) == N21_INIT_BENCH);
    rest_ms(10100);
    assert(ask(at(0, 0, 1)) == EDGE_NO_LADDER);
}

static void test_mains(void)
{
    /* the zero detector tells, also while the bus has not risen yet */
    bench(50);
    F.line_present = true;
    rest_ms(100);
    assert(ask(LOW) == EDGE_NO_MAINS && !R.trials);
    F.line_present = false;                 /* plug pulled: the bus is still full of it */
    rest_ms(1800);
    assert(ask(LOW) == EDGE_NO_MAINS);
    rest_ms(300);
    assert(ask(LOW) == EDGE_FIRED);
    /* one edge is enough, long before it locks */
    bench(50);
    F.line_present = true;
    F.next_zero = F.now + 1500;
    F.pending = 0;
    rest_ms(2);
    F.line_present = false;
    assert(B.line_edge_us && !B.zc.locked && ask(LOW) == EDGE_NO_MAINS);
    /* comes between the trial and the shot */
    bench(50);
    R.mains_after_trial = true;
    assert(ask(LOW) == EDGE_NO_START && !R.shots);
    /* a detector that does not answer */
    bench(50);
    R.line_low = true;
    assert(ask(LOW) == EDGE_NO_LINE_SENSE && !R.trials);
}

static void test_bus(void)
{
    static const double NO[] = {0, 40, 44.5, 55.5, 60, 100, 109};
    for (unsigned k = 0; k < sizeof NO / sizeof NO[0]; k++) { bench(NO[k]); assert(ask(LOW) == EDGE_NO_BUS && !R.trials); }
    for (int k = 0; k < 2; k++) { bench(k ? 170 : 111); assert(ask(LOW) == EDGE_NO_HIGH_BUS && !R.trials); } /* mains with a zero detector that says nothing */
    bench(50);
    R.drop_v = 170;                         /* the plug goes in between the trial and the shot */
    assert(ask(LOW) == EDGE_NO_START && !R.shots);
    static const double YES[] = {45.5, 50, 54.5};
    for (unsigned k = 0; k < 3; k++) { bench(YES[k]); assert(ask(LOW) == EDGE_FIRED); }
    bench(50);
    F.adc_fail = true;
    rest_ms(5);
    assert(ask(LOW) == EDGE_NO_BUS);
    bench(50);
    F.now += 5000;                          /* the measuring task stands still */
    assert(ask(LOW) == EDGE_NO_BUS);
    bench(50);
    R.drop_v = 30;                          /* between the trial and the shot */
    assert(ask(LOW) == EDGE_NO_START && !R.shots);
}

static void test_interlock(void)
{
    for (int k = 0; k < 11; k++) {
        bench(50);
        edge_result_t want = EDGE_NO_INTERLOCK;
        if (k == 0) F.permit = false;       /* the latch stands tripped: `bench reset CONFIRM` first */
        if (k == 1) F.bus_fault = true;
        if (k == 2) F.rail_ok = false;
        if (k == 3) F.sup_run_ok = false;
        if (k == 4) F.status_fail = true;
        if (k == 5) F.permit_stuck_high = true;
        if (k == 6) F.bias_stuck_high = true;
        if (k == 7) B.k2.state = RELAY24_WAIT;
        if (k == 8) proof_refused = true;   /* the application: fans, sensors, state, `bench stop` */
        if (k == 9) { F.bias_ok = false; want = EDGE_NO_START; } /* no gate supply: seen only once PERMIT is up */
        if (k == 10) { expire_after_rise = true; want = EDGE_NO_START; }
        assert(ask(LOW) == want && !R.shots);
        assert(k == 5 || k == 9 || k == 10 ? B.fault == N21_FAULT_HW : B.fault == N21_FAULT_NONE);
        if (B.fault) { rest_ms(10100); assert(ask(LOW) == EDGE_NO_FAULT); }
    }
    bench(50);
    F.permit_stuck_low = true;
    assert(ask(LOW) == EDGE_NO_START && B.fault == N21_FAULT_HW);
}

static void test_words_first(void)
{
    uint32_t cut;
    bench(50);
    assert(n21_edge_fire(&B, &LOW, false, &cut) == EDGE_NO_IMAGE_STATE && !R.trials);
    const edge_order_t out = {4, 0, 0}, out2 = {0, 7, 0};
    assert(ask(out) == EDGE_NO_IMAGE_STATE && ask(out2) == EDGE_NO_IMAGE_STATE);
    /* the bridge itself cannot run in this image */
    assert(!n21_bench_start(&B, 200, true) && !F.gate_on_calls && !F.outputs_on);
    B.cfg.vbus_trips_verified = false;
    assert(ask(LOW) == EDGE_NO_IMAGE_STATE);
    static const n21_mode_t OTHER[] = {N21_MODE_INHIBITED, N21_MODE_COMMISSIONED};
    for (int k = 0; k < 2; k++) {
        bench(50);
        B.mode = OTHER[k];
        edge_result_t why;
        assert(ask(LOW) == EDGE_NO_IMAGE_STATE && !n21_edge_qualify(&B, true, &why) && !R.trials);
    }
}

static void test_trial(void)
{
    edge_result_t why;
    /* only on a dead bus with K1 shut: so the mains are off, whatever their zero detector says */
    for (int k = 0; k < 8; k++) {
        bench(k == 0 ? 170 : k == 1 ? 26 : k == 2 ? 50 : 0);
        if (k == 3) B.k2.state = RELAY24_WAIT;
        if (k == 4) B.k1_from_us = F.now;
        if (k == 5) { F.adc_fail = true; rest_ms(5); }
        if (k == 6) F.now += 50000;     /* an old reading */
        if (k == 7) B.cfg.vbus_trips_verified = false; /* a reading nobody has proven */
        assert(!n21_edge_qualify(&B, true, &why) && why == EDGE_NO_DEAD_BUS && !R.trials);
    }
    bench(0);
    assert(n21_edge_qualify(&B, true, &why) && R.trials == 4 && !R.shots && !F.gate_on_calls && all_off() && B.edge_look_ns == 100);
    assert(!n21_edge_qualify(&B, false, &why) && why == EDGE_NO_IMAGE_STATE);
    /* the trial itself asks PERMIT, apart from the pads' own look */
    bench(0);
    F.permit_stuck_high = true;
    assert(!n21_edge_qualify(&B, true, &why) && !R.trials);
    /* a pad that is not free, or does not follow, before a transistor could hear it */
    for (int q = 0; q < 4; q++) for (int kind = 0; kind < 2; kind++) {
        if (kind == 1 && q != EDGE_HA && q != EDGE_LB) continue; /* dead: only those Q2's shot uses */
        if (kind == 0 && (q == EDGE_HA || q == EDGE_LB)) continue;
        bench(50);
        *(kind ? &R.trial.dead : &R.trial.stuck_high) = q;
        assert(ask(LOW) == EDGE_NO_TRIAL && !R.shots && !F.gate_on_calls && B.fault == N21_FAULT_PWM);
        bench(0);
        *(kind ? &R.trial.dead : &R.trial.stuck_high) = q;
        assert(!n21_edge_qualify(&B, true, &why) && why == EDGE_NO_TRIAL && R.trials);
    }
    bench(50);
    R.trial.stretch_ns = 600;
    assert(ask(LOW) == EDGE_NO_TRIAL && B.fault == N21_FAULT_PWM && !R.shots);
    bench(50);
    R.trial.slowest_ns = 201;               /* a look too slow for the tolerance: no shot, no fault */
    assert(ask(LOW) == EDGE_NO_TRIAL && R.trials == 3 && !R.shots && B.fault == N21_FAULT_NONE && B.edge_look_ns == 201);
    bench(50);
    R.trial.late_ns = 25000;                /* never seen in time: three tries, no shot, no fault */
    assert(ask(LOW) == EDGE_NO_TRIAL && R.trials == 3 && !R.shots && B.fault == N21_FAULT_NONE);
    bench(50);
    R.dead = true;
    assert(ask(LOW) == EDGE_NO_TRIAL && !R.shots);
}

static void test_cut(void)
{
    uint32_t cut;
    for (int trips = 0; trips < 2; trips++) {
        bench(50);
        R.play.permit_falls_ns = 20000 + 10600;
        R.latch_trips = trips;
        assert(n21_edge_fire(&B, &LOW, true, &cut) == EDGE_FIRED_CUT && cut >= 10500 && cut <= 10700 && all_off());
        assert(B.fault == N21_FAULT_HW && !B.edge_ladder.done);
        rest_ms(10100);
        assert(ask(LOW) == EDGE_NO_FAULT);
    }
    bench(50);
    R.play.stretch_ns = 700;
    assert(ask(LOW) == EDGE_FIRED_WRONG && B.fault == N21_FAULT_PWM && !B.edge_ladder.done);
    bench(50);
    R.play.stuck_high = EDGE_LA;
    assert(ask(LOW) == EDGE_FIRED_WRONG && B.fault == N21_FAULT_PWM);
    /* a fault of the measuring task during the shot, also when the pads were not seen: no step to stand on */
    for (int k = 0; k < 2; k++) {
        bench(50);
        R.fault_in_shot = true;
        if (k) R.play.late_ns = 25000;
        assert(ask(LOW) == EDGE_FIRED_CUT && !B.edge_ladder.done);
        rest_ms(10100);
        assert(ask(LOW) == EDGE_NO_FAULT);
    }
    /* the start takes too long for the 50 ms: no shot */
    bench(50);
    F.expire_on_guard = true;
    assert(ask(LOW) == EDGE_NO_START && !R.shots);
}

int main(void)
{
    test_whole_table(); test_wait(); test_ladder_here(); test_mains(); test_bus(); test_interlock(); test_words_first(); test_trial(); test_cut();
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early && !pads_low_under_gate && !F.outputs_on);
    puts("edge fire: all passed");
    return 0;
}
