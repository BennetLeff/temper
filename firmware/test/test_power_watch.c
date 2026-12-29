/* The words for a stop whose cause is the 24 V (main/platform/power_watch.h), on the real binding and test_board_r2.c's power board: a
 * thermostat that opens at full heat, F4, an over-current's latch, the mains gone. No stop changes: each case also proves that heat ends at
 * once and that only a restart leads out. */
#define NO_MAIN
#include "test_board_r2.c"
#include <string.h>
#include "../main/platform/power_watch.h"

typedef struct { double stop_s, word_s; const char *fault, *word, *cause; } seen_t;

/* What state_machine.c shows for the stop, asked in its order (check_bias_good, power_stage_tripped, check_safety). */
static platform_permit_t P; static platform_bias_run_t R;
static const char *stop_name(void)
{
    n21_telemetry_t t = tele();
    bool permit = permit_rb(), bias = false;
    (void)f_bias(NULL, &bias);
    uint64_t held = platform_permit_step(&P, permit, F.now, t.gate_edge_us);
    if (platform_bias_lost_step(&R, bias ? PLATFORM_BIAS_HIGH : PLATFORM_BIAS_LOW, permit, held, 2000, (uint32_t)(F.now / 1000), 20)) return "BIAS GOOD LOST";
    if (power_watch_bus_tripped(&t, F.bus_fault, permit)) return "IGBT SHORT";
    if (power_service_tripped()) return platform_power_tank_trip(true, (int)t.fault) ? "OVER CURRENT" : "POWER STAGE";
    return NULL;
}
static seen_t watch(void (*event)(int ms))
{
    seen_t r = {-1, -1, NULL, NULL, NULL};
    power_watch_24v_t w = {0};
    memset(&P, 0, sizeof P); memset(&R, 0, sizeof R);
    uint64_t from = F.now;
    for (int ms = 0; ms < 6000; ms += 10) {
        event(ms);
        go(10);
        if (r.stop_s < 0 && !F.gate) r.stop_s = secs(from);
        if (!r.fault && (r.fault = stop_name()) != NULL) {
            platform_fault_seen_t s = {.trips_known = true, .hs_read = true, .coil_read = true, .left_fan = true, .right_fan = true};
            n21_telemetry_t t = tele();
            power_watch_seen(&s, &t, F.bus_fault);
            r.cause = platform_fault_word(!strcmp(r.fault, "IGBT SHORT") ? PLATFORM_FAULT_BUS : PLATFORM_FAULT_STAGE, &s);
        }
        n21_telemetry_t t = tele();
        const char *q = power_watch_24v_step(&w, &t, F.bus_fault, (uint32_t)(F.now / 1000));
        if (q && !r.word) { r.word = q; r.word_s = secs(from); }
        assert(!q || q == r.word || !strcmp(r.word, POWER_WATCH_24V_LOST));
    }
    assert(r.stop_s >= 0 && !F.gate && power_service_tripped());
    (void)n21_request_interlock_reset(&B, true);                     /* whatever is pressed */
    power_set_level(100);
    for (int k = 0; k < 300; k++) { go(10); assert(!F.gate); }
    assert(power_service_tripped());
    return r;
}
static void say(const char *what, const seen_t *r)
{
    printf("%-34s heat off %.2f s, fault \"%s\", cause %s, words %s after %.1f s\n", what, r->stop_s, r->fault, r->cause ? r->cause : "-", r->word ? r->word : "-", r->word_s);
}
static void feed_cut(int ms) { if (!ms) K.dead = true; }                                    /* a thermostat, F4, the supply itself */
static void feed_back(int ms) { K.dead = ms < 3000; }                                         /* it cools down and closes again */
static void over_current(int ms) { K.other_fault = ms < 10; }                                 /* the comparator, while the current lasts */
static void over_current_stays(int ms) { (void)ms; K.other_fault = true; }
static void mains_gone(int ms) { if (!ms) F.line_present = false; }
static void burnt_driver(int ms) 
{   /* an over-current that also shorts the board's supplies. BUS_FAULT takes PERMIT away in hardware, so nothing runs through the open K1 */
    K.other_fault = true;
    if (!ms) { K.v = 5; K.dead = K.k1_dead = true; }
}

static const double FALL[] = {0.03, 0.1, 0.4, 1, 4.5}, GATES[] = {17, 18, 19};
static void test_thermostat_or_f4(void)
{
    unsigned names[3] = {0};
    for (int k = 0; k < 15; k++) {
        ready(); K.fall_s = FALL[k % 5]; K.gates_v = GATES[k / 5];
        cook();
        seen_t r = watch(k & 1 ? feed_back : feed_cut);
        if (k / 5 == 1) say(k & 1 ? "thermostat, closed again at 3 s" : "thermostat or F4 opens", &r);
        /* A slow fall ends after the thermostat closed again: then the 24 V is back and the words are not said. */
        if ((k & 1) && FALL[k % 5] > 2.5) assert(!r.word);
        else assert(r.word && !strcmp(r.word, POWER_WATCH_24V_LOST) && r.word_s < 5.0);
        assert(r.stop_s < 1.1 && !r.cause && strcmp(r.fault, "OVER CURRENT"));
        names[!strcmp(r.fault, "IGBT SHORT") ? 0 : !strcmp(r.fault, "POWER STAGE") ? 1 : 2]++;
    }
    printf("the fault itself, 15 times: IGBT SHORT %u, POWER STAGE %u, BIAS GOOD LOST %u\n", names[0], names[1], names[2]);
    tests++;
}
static void test_over_current_is_not_called_24v(void)
{
    for (int k = 0; k < 2; k++) {
        ready(); cook();
        seen_t r = watch(k ? over_current_stays : over_current);
        say(k ? "over-current, BUS_FAULT stays" : "over-current, BUS_FAULT 10 ms", &r);
        assert(!r.word && !strcmp(r.fault, "IGBT SHORT") && !r.cause && r.stop_s < 0.02);
    }
    tests++;
}
static void test_mains_gone(void)
{
    for (int k = 0; k < 5; k++) {
        ready(); K.fall_s = FALL[k];
        cook();
        seen_t r = watch(mains_gone);
        if (k < 3) say("mains gone", &r);
        assert(!r.word || !strcmp(r.word, POWER_WATCH_NO_MAINS));
        assert(r.stop_s < 0.05);
    }
    tests++;
}
static void test_a_burnt_driver_looks_the_same(void)
{   /* why the words name the stage as well */
    ready(); K.fall_s = 0.03; cook();
    seen_t r = watch(burnt_driver);
    say("burnt driver, supplies shorted", &r);
    assert(r.word && !strcmp(r.word, POWER_WATCH_24V_LOST) && !strcmp(r.fault, "IGBT SHORT"));
    tests++;
}
static void test_words_need_every_sign(void)
{
    n21_telemetry_t t = {.k2 = RELAY24_ON, .zc_locked = true, .vbus_mv = 5};
    for (int k = 0; k < 6; k++) {
        power_watch_24v_t w = {0};
        n21_telemetry_t u = t;
        bool pin = true;
        if (k == 1) u.k2 = RELAY24_OFF;
        if (k == 2) u.vbus_mv = NAN;
        if (k == 3) u.vbus_mv = N21_VBUS_INVALID_MV;
        if (k == 4) pin = false;
        const char *q = NULL;
        for (uint32_t ms = 0xFFFFFF00u, n = 0; n < 60; n++, ms += 10) {
            if (k == 5 && n % 15 == 14) pin = !pin;       /* never 200 ms on end */
            q = power_watch_24v_step(&w, &u, pin, ms);
            assert(k == 0 ? (q != NULL) == (n >= 20) : !q);
            if (k == 5) pin = true;
        }
    }
    /* While K2 is open BUS_FAULT is up and is no trip; closed and proven it is one. No telemetry: tripped. */
    n21_telemetry_t v = {.k2 = RELAY24_WAIT};
    assert(!power_watch_bus_tripped(&v, true, false));
    v.k2 = RELAY24_RISE; assert(!power_watch_bus_tripped(&v, true, false));
    v.k2 = RELAY24_JUDGE; assert(power_watch_bus_tripped(&v, true, false));
    v.k2 = RELAY24_ON; assert(power_watch_bus_tripped(&v, true, false) && !power_watch_bus_tripped(&v, false, false));
    v.pads_live = v.gate_on = true; assert(power_watch_bus_tripped(&v, false, false) && !power_watch_bus_tripped(&v, false, true));
    assert(power_watch_bus_tripped(NULL, false, true));
    platform_fault_seen_t s = {0};
    power_watch_seen(&s, NULL, false); assert(s.bus_fault);
    v = (n21_telemetry_t){.k2 = RELAY24_WAIT, .fault = N21_FAULT_K1_OPEN, .line_loss = N21_LINE_LOST};
    power_watch_seen(&s, &v, true); assert(!s.bus_fault && s.binding_fault && s.k1_open && s.line == PLATFORM_LINE_LOST);
    v = (n21_telemetry_t){.k2 = RELAY24_ON, .line_loss = N21_LINE_LOW};
    power_watch_seen(&s, &v, true); assert(s.bus_fault && !s.binding_fault && !s.k1_open && s.line == PLATFORM_LINE_LOW);
    tests++;
}
static void test_words_before_k2(void)
{
    const n21_status_rb_t good = {.rail_ok = true, .sup_run_ok = true};
    n21_telemetry_t t = {.zc_locked = true};
    n21_status_rb_t s = good;
#define WORD(w) assert(!strcmp(power_watch_k2_word(&t, &s, true, "TRIP"), w))
    WORD("SELF TEST"); assert(!strcmp(power_watch_k2_word(&t, &s, false, NULL), "WAITING: WALL SENSOR"));
    t.k2_why = RELAY24_BOARD; WORD("POWER BOARD FAULT");
    t.k2_why = RELAY24_NO_24V; WORD("NO 24 V: J3 14 18 19");
    t.zc_locked = false; WORD(POWER_WATCH_NO_MAINS);
    s.sup_run_ok = false; WORD("NO PAN SENSOR READING");
    s.trip_input = true; WORD("TRIP");
    s.rail_ok = false; WORD("3.3 V OUT OF RANGE");
    assert(strlen(POWER_WATCH_24V_LOST) <= 21 && strlen(POWER_WATCH_NO_MAINS) <= 21);
    tests++;
}
int main(void)
{
    tests = 0;
    test_thermostat_or_f4();
    test_over_current_is_not_called_24v();
    test_mains_gone();
    test_a_burnt_driver_looks_the_same();
    test_words_need_every_sign();
    test_words_before_k2();
    printf("power watch: %u tests passed\n", tests);
    return 0;
}
