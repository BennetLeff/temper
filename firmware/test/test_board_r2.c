/* K2 (relay24.h) and K1 (n21_binding.h "Relay K1"), on the real binding. The model below stands for the power board: K2's contact,
 * the 24 V supply (1.5 s to come up, 0.1 to 4.5 s to fall), relay K1 on that 24 V, BUS_FAULT, which is up while the 24 V is under
 * 5.2 V, and the bus reading, which goes with it. The high sides' gate supplies U41 and U42 go long before: they stop when the 24 V falls
 * under 17 to 19 V and start again at 19 to 21 V (RECOM R24C2T25/R data sheet, under voltage lockout), and BIAS_GOOD goes with them.
 * Its times are data sheet figures and sums, nothing measured. */
#define main binding_tests_main
#include "test_n21_binding.c"
#undef main
#undef n21_binding_init /* here K2 is proven the real way */

static struct {
    bool masked, reported;               /* BUS_FAULT stood while K2 was open; while it was proven closed */
    bool left_high, blind;               /* EN_24V still high when the software starts; no bus reading although the 24 V is there */
    bool pin, bridged, dead, dc, pin_stuck;  /* contact shorted; supply that never comes; EN_24V that does not follow */
    bool other_fault;                    /* a BUS_FAULT source of its own */
    double surge_s;                      /* the bus over its range, and BUS_FAULT with it, for this long after K2 closed */
    double rise_s, fall_s, least_v;      /* the supply runs from least_v on, V rms */
    bool f3_blows;                       /* K1 opens with the 24 V: the failed stage then burns F3 and stops drawing */
    uint32_t word; bool readable, no_write;
    unsigned writes, makes;
    double on_s, off_s, up_s; bool v24;
    /* K1. It pulls in at 20.4 V at worst and lets go anywhere from 10.6 V (half its 12 V, behind R152) down to 2.1 V (the sheet's least).
     * close_s: 15 ms by the sheet at rated voltage; twice that here. ramp_s: the supply's rise time at full load. */
    double v, ramp_s, hold_s, drop_v, close_s, pulled_s, gates_v; bool k1, was_fed, gates;
    unsigned k1_open_heat, opened;
    bool k1_dead;                        /* K1 never closes: coil, contact, R152 */
    double wire_ohm, soft_ohm;           /* the house's wiring; R147 and F3, which K1 bridges. 0 and 0: the ideal line */
    uint64_t opened_us;
} K;
static bool k_pin(void *c, bool on)
{
    (void)c;
    if (!on && K.pin) assert(!F.gate && !F.pads_live);              /* never under a running bridge */
    if (K.pin_stuck) return !on;
    if (on && !K.pin) K.makes++;
    if (!on && K.pin) { K.opened_us = F.now; K.opened++; }
    K.pin = on;
    return true;
}
static bool k_read(void *c, uint32_t *w) { (void)c; *w = K.word; return K.readable; }
static bool k_write(void *c, uint32_t w)
{
    (void)c;
    K.writes++;
    if (K.no_write) return false;
    K.word = w; K.readable = true;
    return true;
}
static void board_step(void)
{
    bool fed = (K.dc || (F.line_present && F.vbus_peak / sqrt(2) >= K.least_v)) && (K.pin || K.bridged) && !K.dead;
    K.on_s = fed ? K.on_s + 125e-6 : 0;
    K.off_s = fed ? 0 : K.off_s + 125e-6;
    /* The supply rides through hold_s; after that it starts from the beginning, however high its output still is. */
    if (K.off_s >= K.hold_s) K.was_fed = false;
    if (K.on_s >= K.rise_s) K.was_fed = true;
    if (K.was_fed) K.v = fmin(24, K.v + 24 * 125e-6 / K.ramp_s);
    else K.v *= exp(-125e-6 * log(24 / 5.2) / K.fall_s);
    K.v24 = K.v > 5.2;
    K.pulled_s = K.v >= 20.4 ? K.pulled_s + 125e-6 : 0;
    if (K.v < K.drop_v) K.k1 = false;
    if (K.pulled_s >= K.close_s) K.k1 = true;
    if (K.k1_dead) K.k1 = false;
    F.series_ohm = K.wire_ohm + (K.k1 ? 0 : K.soft_ohm);
    if (F.gate && !K.k1 && F.line_present) K.k1_open_heat++;                           /* the load runs through R147 and F3 */
    K.up_s = K.v24 ? K.up_s + 125e-6 : 0;
    bool surge = K.v24 && K.up_s < K.surge_s;
    F.bus_fault = !K.v24 || K.other_fault || surge;
    F.vbus_force_mv = !K.v24 || K.blind ? 5 : surge ? 1500 : 0;
    K.gates = K.v >= (K.gates ? K.gates_v : K.gates_v + 2);
    F.bias_ok = K.gates; F.no_drive = !K.gates;
    if (!K.v24 && K.f3_blows) F.stuck_w = 0;
    hw_latch();
}
static void go(unsigned ms)
{
    for (unsigned k = 0; k < ms * 8; k++) {
        F.now += 125;
        board_step();
        wall_sample();
        if (F.now % 100000 == 0) (void)n21_set_aux_allowance(&B, G_aux);
        if (F.now % 625 == 0) n21_acquire_step(&B);
        if (F.now % 10000 == 0) {
            power_service_tick();
            n21_relay_tick(&B);
            /* Rules without an exception. */
            assert(!(K.pin && B.tm.still_on));
            assert(!F.gate || B.k2.state == RELAY24_ON);             /* never a drive before the proof */
            assert(K.k1_open_heat == 0 || K.k1_dead);                             /* nor one through the soft start's fuse */
            K.masked |= F.bus_fault && !relay24_bus_fault_counts(tele().k2);
            K.reported |= F.bus_fault && relay24_bus_fault_counts(tele().k2);
            assert(!K.pin || K.word == N21_STAGE_SOUND || B.k2.state == RELAY24_JUDGE);
        }
    }
}
/* The controller starts, or starts again: EN_24V low by its pull-down, the latch tripped, the board as it was. */
static void restart(void)
{
    if (K.pin) K.opened_us = F.now;
    K.pin = false;
    F.pads_live = F.gate = F.permit = false;
    power_service_bootstrap();
    n21_hw_ops_t o = ops();
    o.relay_24v = k_pin; o.stage_record_read = k_read; o.stage_record_write = k_write;
    n21_config_t c = s59_cfg();
    power_binding_t pb;
    K.pin = K.left_high;                                             /* a restart that did not take the pin low */
    assert(n21_binding_init(&B, &c, &o, &pb) == N21_INIT_BIND && power_service_bind(&pb));
    assert(!K.pin);
}
static void board(void)
{
    memset(&K, 0, sizeof K);
    K.word = N21_STAGE_SOUND; K.readable = true;
    K.rise_s = 1.5; K.fall_s = 0.4; K.least_v = 80;
    K.ramp_s = 0.03; K.hold_s = 0.01; K.drop_v = 10.6; K.close_s = 0.03; K.gates_v = 18;
    fake_power_up();
    s59_pan(3.6);
    F.stuck_hard = true;
}
static bool until(bool (*f)(void), int most_ms) { for (int k = 0; k < most_ms; k += 10) { if (f()) return true; go(10); } return f(); }
static bool is_on(void) { return tele().k2 == RELAY24_ON; }
static bool is_closed(void) { return K.pin; }
static bool is_open(void) { return !K.pin; }
static bool has_fault(void) { return tele().fault != N21_FAULT_NONE; }
static bool is_heating(void) { return F.gate; }
static bool is_armed(void) { return n21_arm_state(&B) == N21_ARM_ARMED; }
static double secs(uint64_t from) { return (double)(F.now - from) * 1e-6; }
static void press_start(void) { assert(n21_request_interlock_reset(&B, true)); assert(until(is_armed, 2000)); }
static void ready(void) { board(); restart(); assert(until(is_on, 10000)); press_start(); }
static void cook(void) { power_set_level(100); go(2000); assert(F.gate); }

static void test_ordinary_start(void)
{
    board();
    uint64_t t = F.now;
    restart();
    assert(until(is_closed, 10000) && !K.v24);
    double shut = secs(t);
    assert(until(is_on, 10000));
    printf("start: K2 closes after %.2f s, proven after %.2f s\n", shut, secs(t));
    assert(shut >= 3.3 && shut < 3.8 && secs(t) < 5.5 && !has_fault() && F.resets == 0);
    press_start();
    for (int n = 0; n < 20; n++) { power_set_level(100); go(700); power_set_level(0); go(300); }   /* ordinary stops do not open it */
    assert(K.masked && !K.reported);                                 /* the open K2 is not reported as a fault */
    assert(F.resets == 1);                                           /* the latch: one reset, after the proof */
    pwm_disable_all(); go(1000);                                                                     /* nor does a fault of another kind */
    assert(K.pin && K.makes == 1 && K.writes == 0 && !has_fault());
    K.other_fault = true; go(20); assert(K.reported);                /* a real one is, with K2 closed */
    tests++;
}
static void test_nothing_closes_before_the_checks(void)
{
    for (int k = 0; k < 4; k++) {
        board();
        if (k == 0) F.rail_ok = false;
        if (k == 1) F.sup_run_ok = false;
        if (k == 2) F.trip_input = true;
        if (k == 3) F.status_fail = true;
        restart();
        go(20000);
        assert(!K.makes && tele().k2 == RELAY24_WAIT);
        F.rail_ok = F.sup_run_ok = true; F.trip_input = F.status_fail = false;
        assert(k == 3 || until(is_on, 10000));                       /* cured: it goes on. An unreadable input latches as before */
    }
    /* The inputs cannot be read while K2 closes: that is no proof. */
    board(); K.dead = true; restart();
    assert(until(is_closed, 10000));
    F.status_fail = true;
    for (int k = 0; k < 500; k++) { go(10); assert(tele().k2 != RELAY24_ON); }
    assert(!K.pin);
    /* Power that comes and goes, never long enough to be called a failed stage: K2 waits for quiet. */
    board(); restart();
    for (int k = 0; k < 400; k++) { F.stuck_w = k & 1 ? 1000 : 0; go(50); assert(!K.makes && !tele().still_on); }
    F.stuck_w = 0;
    assert(until(is_on, 10000));
    board(); K.left_high = true; restart(); K.left_high = false;
    assert(until(is_on, 10000));
    board(); F.wall_none = true; restart(); go(20000);
    assert(!K.makes && tele().fault == N21_FAULT_WALL_SENSOR);
    board(); K.pin_stuck = true; restart();
    assert(until(has_fault, 10000) && tele().fault == N21_FAULT_HW && !K.pin);
    tests++;
}
static void test_bridged_contact(void)
{
    for (int k = 0; k < 4; k++) {
        board();
        K.bridged = true;
        if (k == 3) K.blind = true;                                  /* only BUS_FAULT tells */
        if (k == 1) { K.v = 24; K.was_fed = K.k1 = K.v24 = true; }                                 /* the controller restarts, the 24 V never went */
        if (k == 2) { K.other_fault = true; }                        /* BUS_FAULT is up for a reason of its own: the bus reading tells */
        uint64_t t = F.now;
        restart();
        assert(until(has_fault, 20000));
        printf("K2 bridged, case %d: %s after %.1f s\n", k, n21_fault_name(tele().fault), secs(t));
        assert(n21_fault_is_alarm(tele().fault) && tele().fault == N21_FAULT_K2_WELDED && !K.makes && K.writes == 0);
        go(60000);
        assert(!K.makes);
        /* It lets go: the next restart is a good one. */
        K.bridged = K.other_fault = K.blind = false;
        restart();
        assert(until(is_on, 10000));
    }
    tests++;
}
/* The 24 V is up although K2 is not proven: a bridged contact, or a controller that just restarted. START must wait. */
static void test_start_waits_for_the_proof(void)
{
    for (int k = 0; k < 4; k++) {
        board();
        K.bridged = k < 2; K.v = 24; K.was_fed = K.k1 = K.v24 = true; K.fall_s = 4;
        F.permit = k & 1;                                            /* the latch may still be granted from before the restart */
        F.real_latch = false;
        restart();
        F.permit = k & 1;
        power_set_level(100);
        for (int n = 0; n < 30; n++) {
            go(100);
            assert(tele().k2 != RELAY24_WAIT || (n21_arm_state(&B) != N21_ARM_NEEDS_RESET && !n21_request_interlock_reset(&B, true) && inhibited()));
        }
        go(20000);
        assert(k < 2 ? inhibited() && tele().fault == N21_FAULT_K2_WELDED : tele().k2 == RELAY24_ON);
    }
    tests++;
}
static void test_supply_does_not_come(void)
{
    board();
    K.dead = true;
    restart();
    assert(until(is_closed, 10000));
    uint64_t t = F.now;
    assert(until(is_open, 10000));
    printf("no 24 V: open again after %.1f s\n", secs(t));
    assert(tele().k2_why == RELAY24_NO_24V && !has_fault() && secs(t) < 3.4);
    unsigned at = 0;
    for (int m = 1; m <= 60; m++) { go(60000); if (m == 5) at = K.makes; }
    printf("no 24 V for an hour: K2 closed %u times, %u in the first 5 min\n", K.makes, at);
    assert(K.makes <= 20 && !is_armed() && tele().k2_why == RELAY24_NO_24V);
    K.dead = false;
    assert(until(is_on, 320000) && tele().k2_why == RELAY24_FINE);
    /* The supply is there, BUS_FAULT stands. */
    board(); K.other_fault = true; restart();
    assert(until(is_closed, 10000) && until(is_open, 10000) && tele().k2_why == RELAY24_BOARD);
    /* Not a fault of the board: the plug went in at the crest and the bus bleeds down. */
    board(); K.surge_s = 8; restart();
    assert(until(is_on, 20000) && K.makes == 1 && tele().k2_why == RELAY24_FINE);
    tests++;
}
static void stuck_while_cooking(double w, bool hard, int why)
{
    ready();
    cook();
    F.stuck_w = w; F.stuck_hard = hard; K.f3_blows = true;
    uint64_t t = F.now;
    if (why == 0) power_set_level(0); else pwm_disable_all();
    n21_fault_t f = N21_FAULT_NONE;
    uint64_t low = 0;
    while (K.pin && secs(t) < 5) {
        go(10);
        if (!low && inhibited() && (has_fault() || why)) low = F.now;
        if (f == N21_FAULT_NONE) f = tele().fault;
    }
    printf("stuck at %4.0f W (%s, %s): RUN_EN and PWM low after %.2f s, K2 opens %.2f s later, %s\n", w, hard ? "failed" : "no off",
           why ? "a fault's stop" : "ordinary stop", (double)(low - t) * 1e-6, (double)(K.opened_us - low) * 1e-6,
           tele().still_on ? "UNPLUG" : "it helped");
    assert(!K.pin && low && K.opened_us > low && K.opened_us - low >= 100000 && K.opened_us - low <= 320000 && inhibited());
    assert(tele().still_on == hard && K.writes == 1 && K.word == N21_STAGE_STUCK);
    assert(why || f == N21_FAULT_STUCK_ON);
    assert(K.v24 && !F.bus_fault);                                  /* told before BUS_FAULT rises */
    go(5000);
    assert(F.bus_fault && F.stuck_w == 0 && tele().still_on == hard && tele().fault == (why ? N21_FAULT_NONE : f)); /* and not withdrawn after it */
    go(600000);
    assert(!K.pin && K.makes == 1 && K.writes == 1 && tele().still_on == hard);
    assert(!n21_stage_repaired(&B, false) && !n21_stage_repaired(&B, true) && K.word == N21_STAGE_STUCK); /* never in the session that saw it */
}
static void test_stuck_stage(void)
{
    static const double W[] = {60, 650, 1750};
    for (unsigned k = 0; k < 3; k++) { stuck_while_cooking(W[k], false, 0); stuck_while_cooking(W[k], true, 0); stuck_while_cooking(W[k], true, 1); }
    /* It is remembered through every restart, until somebody says it was repaired, and that counts from the next one. */
    F.stuck_w = 0;
    for (int n = 0; n < 5; n++) { restart(); go(20000); assert(!K.pin && tele().fault == N21_FAULT_STAGE_FAILED && n21_fault_is_alarm(tele().fault)); }
    assert(K.makes == 1 && K.writes == 1);
    assert(!n21_stage_repaired(&B, false) && K.writes == 1 && K.word == N21_STAGE_STUCK); /* the word for a new controller is not enough */
    assert(n21_stage_repaired(&B, true) && K.writes == 2);
    go(60000);
    assert(!K.pin);
    restart();
    assert(until(is_on, 10000) && K.makes == 2);
    /* Said too early: the stage is still failed. It is found before K2 closes, and stored again. */
    F.stuck_w = 650; K.f3_blows = false;
    restart(); go(60000);
    assert(!K.pin && K.makes == 2 && tele().still_on && K.word == N21_STAGE_STUCK);
    /* Power flows and the stored verdict keeps K2 open: UNPLUG is said all the same. */
    restart(); go(10000);
    assert(!K.pin && tele().still_on && tele().fault == N21_FAULT_STAGE_FAILED);
    tests++;
}
static void test_the_record(void)
{
    for (int k = 0; k < 4; k++) {
        board();
        if (k == 0) { K.readable = false; K.word = N21_STAGE_SOUND; } /* new, erased or worn out */
        if (k == 1) K.word = 0;
        if (k == 2) K.word = 0xffffffffu;
        if (k == 3) K.word = N21_STAGE_SOUND ^ 0x100u;
        restart(); go(30000);
        assert(!K.makes && tele().fault == N21_FAULT_STAGE_UNKNOWN);
        assert(n21_stage_repaired(&B, false)); restart();
        assert(until(is_on, 10000) && K.writes == 1);
    }
    /* The store fails when it is needed: K2 opens as always, and after the restart the check before closing is the second net. */
    ready(); cook();
    K.no_write = true; F.stuck_w = 650;
    power_set_level(0); go(60000);
    assert(!K.pin && K.writes == 5 && K.word == N21_STAGE_SOUND);
    restart(); go(60000);
    assert(K.makes == 1 && tele().still_on);
    tests++;
}
static void test_mains_comes_and_goes(void)
{
    /* The controller starts first. */
    board(); F.line_present = false; F.film_v = 0; restart(); go(300000);
    assert(!has_fault() && !K.makes && tele().k2 == RELAY24_WAIT);
    F.line_present = true;
    assert(until(is_on, 10000) && !has_fault());
    /* Off and on again at any moment before START, for 5 ms to 4 s. */
    unsigned most = 0;
    for (int n = 0; n < 300; n++) {
        board(); restart();
        go(dice(6500));
        for (int m = 0; m < 3; m++) { F.line_present = false; go(5 + dice(m == 1 ? 4000 : 400)); F.line_present = true; go(dice(5000)); }
        assert(!has_fault());
        assert(until(is_on, 30000) && !has_fault() && !tele().still_on);
        if (K.makes > most) most = K.makes;
    }
    printf("mains off and on three times during the start, 300 starts: every one ended closed, K2 closed %u times at most\n", most);
    /* While cooking: the bridge trips as it always did. K2 has nothing to add, and the restart is an ordinary one. */
    for (int n = 0; n < 20; n++) {
        ready(); cook();
        F.line_present = false; go(200 + dice(5000)); F.line_present = true; go(5000);
        assert(K.word == N21_STAGE_SOUND && tele().fault != N21_FAULT_K2_WELDED && tele().fault != N21_FAULT_STUCK_ON && !tele().still_on);
        restart();
        assert(until(is_on, 10000));
    }
    /* The controller's own supply goes with mains on, for a moment or for long. */
    for (int n = 0; n < 200; n++) {
        static const double FALL[] = {0.1, 0.7, 4.5};                 /* decay.py: 0.7 at most, 4.3 with K1's coil open circuit */
        board(); K.fall_s = FALL[n % 3]; restart(); assert(until(is_on, 10000)); press_start();
        if (n & 1) cook();
        restart();                                                   /* the 24 V is still up */
        for (int m = 0; m < n % 4; m++) { go(dice(4000)); restart(); }
        assert(until(is_on, 10000) && !has_fault() && K.writes == 0);
    }
    /* A loose plug for a minute, and a variac: the supply needs 80 V, LINE_ZC does not. */
    board(); restart();
    for (int n = 0; n < 300; n++) { F.line_present = false; go(2 + dice(300)); F.line_present = true; go(2 + dice(500)); }
    assert(!has_fault() && until(is_on, 330000));
    for (int s = 5; s <= 120; s *= 2) {
        board(); F.vbus_peak = 1; restart();
        for (int i = 0; i < s * 10; i++) { F.vbus_peak = 1 + 169.0f * (float)i / (float)(s * 10); go(100); }
        assert(!has_fault() && until(is_on, 330000));
        printf("mains turned up over %d s: K2 closed %u times\n", s, K.makes);
    }
    tests++;
}
/* BUS_FAULT low to RUN_EN, ms, START pressed as early as it is taken. The latch is granted and power asked for all the time. */
static double fault_low_to_run_en(void)
{
    uint64_t low = 0;
    for (int k = 0; k < 40000 && !F.gate; k++) {
        go(1);
        if (F.bus_fault) low = 0; else if (!low) low = F.now;
        if (n21_arm_state(&B) == N21_ARM_NEEDS_RESET) (void)n21_request_interlock_reset(&B, true);
        power_set_level(100);
    }
    assert(F.gate && low && K.k1);
    return (double)(F.now - low) * 1e-3;
}
/* K1 has closed before the first power pulse, at every way to a start. go() watches it in every other test as well. */
static void test_k1_is_closed_first(void)
{
    static const double RAMP[] = {0.0005, 0.03, 0.09};
    for (unsigned k = 0; k < 3; k++) {
        board(); K.ramp_s = RAMP[k]; restart();                      /* the plug goes in */
        double a = fault_low_to_run_en();
        restart();                                                   /* the controller alone starts again; the 24 V is still up */
        double b = fault_low_to_run_en();
        K.pin = false; K.v = 9;                                      /* the same with K1 let go and BUS_FAULT still low */
        K.k1 = false; restart();
        double c = fault_low_to_run_en();
        printf("24 V rising in %4.1f ms: BUS_FAULT low to RUN_EN %.0f ms, after a restart %.0f and %.0f ms\n", RAMP[k] * 1e3, a, b, c);
        assert(a >= 200 && b >= 200 && c >= 200);
    }
    tests++;
}
/* K2 is closed, nobody has pressed START, and the mains go for a moment. K1 may have let go with BUS_FAULT low all the time. */
static void test_k1_after_a_gap_before_start(void)
{
    static const double FALL[] = {0.1, 0.4, 0.7, 1.6};
    unsigned let_go = 0, silent = 0;
    for (int n = 0; n < 1200; n++) {
        board(); K.fall_s = FALL[n % 4]; K.rise_s = 0.05 + 0.05 * dice(30); K.drop_v = 2.1 + 0.1 * dice(86); restart();
        if (n % 3) assert(until(is_on, 10000));
        else { assert(until(is_closed, 10000)); go(dice((uint32_t)(K.rise_s * 1000) + 300)); } /* or while the 24 V is coming up */
        F.line_present = false;
        bool fault = false, open = false;
        unsigned gap = 10 + dice(n & 1 ? 900 : 200);
        for (unsigned m = 0; m < gap; m++) { go(1); fault |= F.bus_fault; }
        F.line_present = true;
        for (int m = 0; m < 9000 && !F.gate; m++) {
            go(1);
            fault |= F.bus_fault; open |= !K.k1;
            if (n21_arm_state(&B) == N21_ARM_NEEDS_RESET) (void)n21_request_interlock_reset(&B, true);
            power_set_level(100);
        }
        assert(!F.gate || K.k1);
        assert(F.gate || has_fault() || power_service_tripped() || !F.permit);
        let_go += open; silent += open && !fault;
    }
    printf("mains gap before START, 1200 times: K1 let go %u times, %u of them with BUS_FAULT low throughout\n", let_go, silent);
    assert(let_go > 50 && silent > 10);
    tests++;
}
/* K2 opens for a stage that is stuck, and before the bridge could ever run. For nothing else: not a stop, a lost line, a fault,
 * a lost sensor, a BUS_FAULT. k_pin() asserts at each opening that RUN_EN and the pads were low already. */
static void test_what_opens_k2(void)
{
    enum { STOP, GONE, DIP, TRIP, BUS, RAIL, SUP, CT, PWM, WALL, UNREAD, OPEN_N };
    for (int k = 0; k < OPEN_N; k++) {
        ready(); cook();
        unsigned was = K.opened;
        if (k == STOP) power_set_level(0);
        if (k == GONE) F.line_present = false;
        if (k == DIP) F.dip = 0.4;
        if (k == TRIP) F.trip_input = true;
        if (k == BUS) K.other_fault = true;
        if (k == RAIL) F.rail_ok = false;
        if (k == SUP) F.sup_run_ok = false;
        if (k == CT) K.blind = true;                                 /* the bus reading goes */
        if (k == PWM) pwm_disable_all();
        if (k == WALL) F.wall_none = true;
        if (k == UNREAD) F.status_fail = true;
        go(20000);
        F.line_present = true; F.dip = 0;
        go(5000);
        assert(K.pin && K.opened == was && B.k2.state == RELAY24_ON && K.writes == 0 && !tele().still_on);
        if (F.gate || (k != STOP && !inhibited())) printf("case %d still runs\n", k);
        assert(!F.gate && (k == STOP || inhibited()));
    }
    /* The pin itself fails while cooking: the bridge goes down first, then K2 is told to open (k_pin() asserts the order). */
    ready(); cook();
    K.pin_stuck = true;
    go(10);
    assert(inhibited() && tele().fault == N21_FAULT_HW);
    /* And with K2 open the wall sensor is not judged for 20 ms: its cable carries K2's coil current. */
    for (int far = 0; far < 2; far++) {
        board(); restart();
        assert(until(is_closed, 10000));
        go(far ? 60 : 2);
        F.wall_scale = 200; go(15); F.wall_scale = 1;
        go(60);
        assert(tele().k2 != RELAY24_OFF && !has_fault());
    }
    tests++;
}
/* The bench steps: the 24 V supply is fed from a DC source, no mains, no line pulses. These two images can never bind the adapter. */
static void test_images_that_cannot_heat(void)
{
    for (int mode = 0; mode < 2; mode++) for (int feed = 0; feed < 3; feed++) {
        board();
        F.line_present = feed == 0; F.film = feed == 0; F.vbus_peak = feed == 0 ? F.vbus_peak : 0;
        restart();
        n21_hw_ops_t o = ops();
        o.relay_24v = k_pin; o.stage_record_read = k_read; o.stage_record_write = k_write;
        n21_config_t c = s59_cfg();
        c.mode = mode ? N21_MODE_BENCH : N21_MODE_INHIBITED;
        power_service_bootstrap();
        assert(n21_binding_init(&B, &c, &o, NULL) == (mode ? N21_INIT_BENCH : N21_INIT_INHIBITED));
        K.dc = feed == 1; K.dead = feed == 2;                        /* 0: mains; 1: a DC source; 2: nothing is fed yet */
        if (feed < 2) {
            assert(until(is_on, 6000) && K.v24 && K.makes == 1);     /* the 24 V is there to be measured */
            assert(!F.gate && !F.pads_live && F.resets == 0);
            go(60000);
            assert(K.pin && !has_fault() && !F.gate && !F.pads_live);
        } else {
            go(25000);                                               /* K2 waits 30 s for the 24 V */
            assert(K.pin && K.makes == 1);
            go(195000);                                              /* and tries again every 10 s, so the source may come later */
            assert(!has_fault() && K.makes >= 5 && tele().k2_why == RELAY24_NO_24V);
            K.dead = false; K.dc = true;
            assert(until(is_on, 18000));
        }
        K.word = 0; K.readable = false;                              /* a new controller: not before the typed step */
        restart(); power_service_bootstrap();
        assert(n21_binding_init(&B, &c, &o, NULL) != N21_INIT_ERROR);
        unsigned makes = K.makes;
        go(20000);
        assert(K.makes == makes && tele().fault == N21_FAULT_STAGE_UNKNOWN && !n21_fault_is_alarm(tele().fault) && !strcmp(n21_fault_name(tele().fault), "STAGE NOT RELEASED"));
    }
    tests++;
}
/* The waits for K1 one by one, each where nothing else would hold the start back. */
static void bench_start_wait(bool unreadable)
{
    board();
    restart();
    n21_hw_ops_t o = ops();
    o.relay_24v = k_pin; o.stage_record_read = k_read; o.stage_record_write = k_write;
    n21_config_t c = s59_cfg();
    c.mode = N21_MODE_BENCH;
    power_service_bootstrap();
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    assert(until(is_on, 10000));
    go(1000);
    if (unreadable) F.status_fail = true; else K.other_fault = true;
    go(11);
    uint64_t low = F.now;
    F.status_fail = K.other_fault = false;
    F.now += 125; board_step(); n21_acquire_step(&B); /* BUS_FAULT is low again; the next control tick is up to 10 ms away */
    F.permit = true;                                  /* granted at once */
    bool ran = false;
    for (int k = 0; k < 300 && !ran; k++) { ran = n21_bench_start(&B, 50, true); assert(!has_fault()); if (!ran) go(1); }
    assert(ran && F.now - low >= 190000);             /* from the last control tick that saw it */
    n21_bench_stop(&B);
}
static void test_k1_waits(void)
{
    bench_start_wait(false);
    bench_start_wait(true);
    /* The 24 V's feed opens before START and closes again. On a board whose 24 V is slow to rise K1 closes last. */
    for (int n = 0; n < 12; n++) {
        board(); K.ramp_s = 0.09; restart();
        assert(until(is_on, 10000)); go(3000);
        K.dead = true; go(1000); assert(F.bus_fault);
        K.dead = false; K.rise_s = 0.3 + 0.001 * n; go(1);
        assert(fault_low_to_run_en() >= 200);
    }
    /* One bad half cycle: a gap that short can be all that is seen of the mains being away. At every phase of the control tick. */
    for (int n = 0; n < 40; n++) {
        board(); restart();
        assert(until(is_on, 10000)); go(3000 + n);
        uint32_t bad = tele().halves_bad;
        F.adc_fail = true; F.now += 125; board_step(); wall_sample();
        while (F.now % 625) F.now += 125;
        n21_acquire_step(&B); F.adc_fail = false;
        while (tele().halves_bad == bad) go(1);
        uint64_t from = F.now;
        (void)fault_low_to_run_en();
        assert(F.now - from >= 1780000);
    }
    /* The supply starts at 80 V; under 85 K1 counts as open. No half closes under 100 V today, so this asks the rule itself. */
    board(); restart(); assert(until(is_on, 10000)); go(3000);
    assert(B.k1_line_us < F.now);
    B.tm.last_half.line_rms_v = 85.1f; power_service_tick(); assert(B.k1_line_us < F.now);
    B.tm.last_half.line_rms_v = 84.9f; power_service_tick(); assert(B.k1_line_us == F.now + K1_AFTER_LINE_US);
    tests++;
}
/* The net under K2: whatever makes relay24.c ask for the pin with the bridge running, RUN_EN and the pads are low first. */
static void test_k2_net(void)
{
    ready(); cook();
    B.k2.state = RELAY24_OFF;
    n21_relay_tick(&B);                                              /* before the adapter's own tick would stop it; k_pin() asserts the order */
    assert(!K.pin && !F.gate && !F.pads_live && tele().fault == N21_FAULT_HW);
    tests++;
}
#if CONFIG_TEMPER_LINE_PAUSE
/* The pause and the relays: K2 stays closed through every one, a gap that empties the 24 V ends in the lock and is not called a
 * welded or a dead K2, and K1 has closed before the bridge runs again. */
static void test_pause_and_the_relays(void)
{
    static const double FALL[] = {0.1, 0.4, 0.7, 1.6, 3.0};
    unsigned back = 0, locked = 0, let_go = 0;
    for (int n = 0; n < 600; n++) {
        ready();
        K.fall_s = FALL[n % 5]; K.rise_s = 0.05 + 0.05 * dice(30); K.drop_v = 2.1 + 0.1 * dice(86);
        cook();
        unsigned opened = K.opened, makes = K.makes;
        F.line_present = false; go(9 + dice(n & 1 ? 1100 : 300)); F.line_present = true;
        bool open = false;
        for (int m = 0; m < 5000; m++) { go(1); open |= !K.k1; if (F.gate) break; }
        assert(K.pin && K.opened == opened && K.makes == makes && B.k2.state == RELAY24_ON && B.k2.why == RELAY24_FINE);
        assert(tele().fault == N21_FAULT_NONE && !tele().still_on && K.writes == 0);
        assert(F.gate != power_service_tripped() && (!F.gate || K.k1));
        back += F.gate; locked += !F.gate; let_go += F.gate && open;
    }
    printf("pause: 600 gaps, back %u, locked %u; K1 had let go and closed again before %u of the restarts\n", back, locked, let_go);
    assert(back > 100 && locked > 50 && let_go > 10);
    tests++;
}
#endif
#ifndef NO_MAIN
/* A flash erase stops both cores: nothing of the firmware runs, the board goes on. */
static void stall(double ms) { for (unsigned k = 0; k < ms * 8; k++) { F.now += 125; board_step(); wall_sample(); } }
static void test_a_write_to_flash_with_the_stage_at_rest(void)
{
    const double T[] = {1, 6, 20, 45, 100, 400};
    unsigned locked = 0, n = 0;
    double slowest = 0;
    for (int how = 0; how < 3; how++) for (unsigned i = 0; i < sizeof T / sizeof T[0]; i++) for (int ph = 0; ph < 9; ph += 2) {
        ready();
        if (how) { cook(); power_set_level(0); go(300); }            /* after a cook as well */
        go(ph);
        if (how == 2) { assert(is_armed()); stall(T[i]); go(500); locked += power_service_tripped(); n++; continue; } /* as it was */
        assert(power_service_rest(true) && !is_armed() && !F.pads_live && !F.gate);
        stall(T[i]);
        assert(power_service_rest(false));
        go(5);                                                       /* START comes at once */
        power_set_level(100);
        uint64_t from = F.now;
        assert(until(is_heating, 2000));                             /* a hole in the line readings counts as a gap in the mains for K1 */
        slowest = fmax(slowest, secs(from));
        go(1000);
        assert(F.gate && !power_service_tripped() && !has_fault() && F.resets == 1);
        assert(!power_service_rest(true) && F.gate);                 /* never under power */
        power_set_level(0); go(300);
        assert(power_service_rest(true));
        go(3000);
        assert(!is_armed() && !F.pads_live);                         /* it stays down until it is let go */
        power_set_level(100); go(1000);
        assert(!F.gate && !power_service_tripped());
        power_set_level(0); go(100);
    }
    printf("a write of 1 to 400 ms with the stage armed: %u of %u lock it; at rest none, and heat starts %.2f s after START at the latest\n", locked, n, slowest);
    assert(locked > n / 2 && slowest < 2.1);
    /* power that flows all the same is still found while it rests */
    ready(); cook(); power_set_level(0); go(300);
    assert(power_service_rest(true));
    F.stuck_w = 650; go(1000);
    assert(tele().still_on);
    tests++;
}

int main(void)
{
    tests = 0;
#if CONFIG_TEMPER_LINE_PAUSE
    test_pause_and_the_relays();
    printf("board R2 with the line pause: %u tests passed\n", tests);
    return 0;
#endif
    test_k1_is_closed_first();
    test_k1_after_a_gap_before_start();
    test_k1_waits();
    test_k2_net();
    test_what_opens_k2();
    test_a_write_to_flash_with_the_stage_at_rest();
    test_images_that_cannot_heat();
    test_ordinary_start();
    test_nothing_closes_before_the_checks();
    test_bridged_contact();
    test_start_waits_for_the_proof();
    test_supply_does_not_come();
    test_stuck_stage();
    test_the_record();
    test_mains_comes_and_goes();
    assert(c39_gate_rise_with_pads_live == 0 && c39_pads_released_early == 0 && pads_low_under_gate == 0);
    printf("board R2: %u tests passed\n", tests);
    return 0;
}
#endif
