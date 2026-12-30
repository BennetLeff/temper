/* EDGE-TEST.md step 2, the pure part: which transistor is on when, how long at most, the typed line, the ladder, the read-back. */
#include "edge_play.h"
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

enum { ALL = PLAY_ALL };
#define nth play_nth
static const int PARTNER[4] = {EDGE_LA, EDGE_HA, EDGE_LB, EDGE_HB}; /* the other one of the same leg */

/* The bridge with ideal switches and diodes: pads on, the coil's current from node A to node B; gives the coil's voltage and who conducts. A leg whose
 * two transistors are off holds its node by the diode the current asks for. */
static double bridge(unsigned on, double i, double bus, unsigned *diodes)
{
    double node[2];
    *diodes = 0;
    for (int leg = 0; leg < 2; leg++) {
        const bool h = on >> (2 * leg) & 1u, l = on >> (2 * leg + 1) & 1u;
        assert(!(h && l)); /* shorted */
        const double out = leg ? -i : i; /* current that leaves the node through the coil */
        if (h) node[leg] = bus;
        else if (l) node[leg] = 0;
        else if (out > 1e-9) { node[leg] = 0; *diodes |= 2u << (2 * leg); }   /* the low one's diode feeds it */
        else if (out < -1e-9) { node[leg] = bus; *diodes |= 1u << (2 * leg); } /* the high one's takes it */
        else node[leg] = NAN;
    }
    return isnan(node[0]) || isnan(node[1]) ? 0 : node[0] - node[1];
}

static void test_who_is_on(void)
{
    for (int k = 0; k < ALL; k++) {
        const edge_order_t o = nth(k);
        edge_plan_t p;
        assert(edge_plan(&o, &p) && edge_plan_ok(&p));
        uint32_t w[4][EDGE_WORDS_MAX];
        size_t n[4];
        for (uint8_t q = 0; q < 4; q++) n[q] = edge_words(&p, q, w[q]);
        const int partner = PARTNER[p.pad];
        assert(p.on != partner && p.on != p.pad && PARTNER[p.on] != p.pad);
        assert(!n[partner] && !n[PARTNER[p.on]] && n[p.pad] && n[p.on]);        /* those two have no words at all */
        double i = 0, i_pause = 0, first = 0, second = 0, stays = 0, peak = 0;
        bool hard = false, was = false;
        const double V = EDGE_VOLT[o.volt], L = 20e-6, dt = 12.5e-9;
        for (double ns = 0; ns < 80000; ns += 12.5) {
            unsigned on = 0, d;
            for (int q = 0; q < 4; q++) on |= (unsigned)play_level(w[q], n[q], ns + 1) << q;
            assert(!(on >> partner & 1u) && !(on >> PARTNER[p.on] & 1u));        /* never */
            assert(!(on >> p.pad & 1u) || (on >> p.on & 1u));                    /* never alone */
            const bool dut = on >> p.pad & 1u;
            if (dut && !was) (void)bridge(on & ~(1u << p.pad), i, V, &d), hard = fabs(i) > 1 && d == 1u << partner; /* what it switches on into */
            if (dut && !was && fabs(i) > 1) assert(hard);
            const double v = bridge(on, i, V, &d), next = i + v / L * dt;
            if ((on >> p.on & 1u) && !dut && fabs(i) > 1) {                      /* the pause */
                assert(d == 1u << partner && fabs(v) < 1e-9);                    /* all of it through the partner's diode, and it neither grows nor falls */
                i_pause = fabs(i);
            }
            if (!on && fabs(i) > 1e-9) assert(d == (1u << partner | 1u << PARTNER[p.on])); /* at the end: into the bus, by the two that were never on */
            i = !on && next * i < 0 ? 0 : next;
            if (fabs(i) > peak) peak = fabs(i);
            if (dut) { if (!was) second = 0; second += 12.5; }
            if (dut && !was && first == 0) first = 1;
            stays += (on >> p.on & 1u) * 12.5;
            was = dut;
        }
        assert(fabs(i) < 1e-6);
        if (EDGE_AMP[o.amp]) assert(hard && i_pause >= EDGE_AMP[o.amp] && i_pause < EDGE_AMP[o.amp] + 0.55 * V / 20); /* 0.5 us of gate delay on top */
        else assert(!hard && i_pause == 0);
        assert(second <= EDGE_SECOND_MAX_NS && stays <= EDGE_ON_MAX_NS && peak < 30);
    }
}

static void test_limits(void)
{
    const edge_order_t o = {EDGE_HA, 0, 2};
    edge_plan_t good, p;
    assert(edge_plan(&o, &good));
    uint32_t w[EDGE_WORDS_MAX];
#define BAD(field, v) do { p = good; p.field = v; assert(!edge_plan_ok(&p)); assert(!edge_words(&p, p.pad, w) && !w[0]); } while (0)
    BAD(first_ns, EDGE_FIRST_MAX_NS + 1); BAD(first_ns, EDGE_FIRST_MIN_NS - 1); BAD(first_ns, 1); BAD(second_ns, EDGE_SECOND_MAX_NS + 1); BAD(second_ns, 0);
    BAD(pause_ns, EDGE_PAUSE_MIN_NS - 1); BAD(pause_ns, 0); BAD(pause_ns, 12000); BAD(lead_ns, EDGE_LEAD_MIN_NS - 1); BAD(lead_ns, 20000);
    BAD(lead_ns, UINT32_MAX); BAD(pause_ns, UINT32_MAX); BAD(idle_ns, 0); BAD(idle_ns, 60000);
    BAD(on, EDGE_LA); BAD(on, EDGE_HB); BAD(on, EDGE_HA); BAD(on, 4); BAD(pad, 4); BAD(pad, EDGE_LA);
    static const edge_order_t OUT[] = {{4, 0, 0}, {0, 3, 0}, {0, 0, 3}, {255, 255, 255}, {0, 1, 1}, {0, 1, 2}, {3, 1, 1}, {0, 2, 0}, {0, 2, 1}, {0, 2, 2}};
    for (size_t k = 0; k < sizeof OUT / sizeof OUT[0]; k++) { assert(!edge_offered(&OUT[k]) && !edge_plan(&OUT[k], &p) && !p.second_ns && !edge_words(&p, 0, w)); }
    assert(edge_words(&good, 9, w) == 0);
    /* the longest numbers there are */
    uint32_t most = 0;
    for (int k = 0; k < ALL; k++) { const edge_order_t q = nth(k); assert(edge_plan(&q, &p)); if (edge_on_ns(&p) > most) most = edge_on_ns(&p); }
    assert(most == 23000 && EDGE_ON_MAX_NS == 24000 && EDGE_FIRST_MAX_NS == 9000 && EDGE_SECOND_MAX_NS == 1500 && EDGE_WAIT_US == 10000000 && EDGE_SEEN_TOL_NS == 300);
}

static void test_typed(void)
{
    static const char *const Q[] = {"q2", "q3", "q5", "q6"};
    edge_order_t o;
    char line[64];
    for (int k = 0; k < ALL; k++) {
        const edge_order_t want = nth(k);
        snprintf(line, sizeof line, "edge %s %u %u CONFIRM", Q[want.pad], EDGE_VOLT[want.volt], EDGE_AMP[want.amp]);
        assert(edge_parse(line, false, &o) && !memcmp(&o, &want, sizeof o));
        assert(!edge_parse(line, true, &o));
        strcat(line, " ");
        assert(!edge_parse(line, false, &o));
        line[strlen(line) - 2] = 0;
        assert(!edge_parse(line, false, &o));
    }
    /* every line the first version took: 16 of the 36 are left, and the others are no order at all */
    int taken = 0;
    static const unsigned V[] = {50, 100, 170}, A[] = {0, 10, 20};
    for (int k = 0; k < 36; k++) {
        const unsigned v = V[k / 3 % 3], a = A[k % 3];
        snprintf(line, sizeof line, "edge %s %u %u CONFIRM", Q[k / 9], v, a);
        const bool ok = edge_parse(line, false, &o);
        assert(ok == (v == 50 || (v == 100 && !a)));
        taken += ok;
    }
    assert(taken == ALL && EDGE_VOLT[EDGE_VOLTS - 1] == 100 && EDGE_BUS_MAX_V == 110);
    static const char *const NO[] = {"", "edge", "edge q2 50 10", "edge q2 50 10 confirm", "edge q4 50 10 CONFIRM", "edge q2 60 10 CONFIRM", "edge q2 50 15 CONFIRM",
        "edge q2 170 200 CONFIRM", "edge q2 1700 20 CONFIRM", "edge q2 50 010 CONFIRM", " edge q2 50 10 CONFIRM", "edge  q2 50 10 CONFIRM", "edge q2 50 10 CONFIRM CONFIRM",
        "bench start 200 CONFIRM", "edge q2 10 50 CONFIRM", "EDGE q2 50 10 CONFIRM"};
    for (size_t k = 0; k < sizeof NO / sizeof NO[0]; k++) assert(!edge_parse(NO[k], false, &o));
    assert(!edge_parse(NULL, false, &o));
}

static void test_ladder(void)
{
    /* the page's order, and the only one: 50 V at 0, 10, 20 A, then 100 V at 0 A */
    edge_ladder_t way = {0};
    for (int k = 0; k < PLAY_CELLS; k++) {
        for (int m = 0; m < 9; m++) assert(edge_ladder_allows(&way, &(edge_order_t){0, (uint8_t)(m / 3), (uint8_t)(m % 3)}) == (m <= k)); /* 100 V 10 A and up: never */
        const edge_order_t o = nth(k);
        edge_ladder_done(&way, &o);
    }
    for (int m = 0; m < 9; m++) assert(edge_ladder_allows(&way, &(edge_order_t){0, (uint8_t)(m / 3), (uint8_t)(m % 3)}) == (m < PLAY_CELLS));
    /* every order of asking: nothing is ever allowed whose lower neighbours were not done */
    srand(1);
    for (int round = 0; round < 200; round++) {
        edge_ladder_t l = {0};
        bool done[3][3] = {{0}};
        for (int k = 0; k < 60; k++) {
            const edge_order_t o = {(uint8_t)(rand() % 4), (uint8_t)(rand() % 3), (uint8_t)(rand() % 3)};
            const bool may = o.volt < 2 && (!o.volt || !o.amp) && (!o.amp || done[o.volt][o.amp - 1]) && (!o.volt || done[o.volt - 1][EDGE_AMPS - 1]);
            assert(edge_ladder_allows(&l, &o) == may);
            edge_ladder_done(&l, &o);
            if (may) done[o.volt][o.amp] = true;
        }
    }
    edge_ladder_t l = {0};
    const edge_order_t lowest = {0, 0, 0}, out = {0, 3, 0}, out2 = {0, 0, 3};
    assert(edge_ladder_allows(&l, &lowest) && !edge_ladder_allows(&l, &out) && !edge_ladder_allows(&l, &out2));
}

static void test_read_back(void)
{
    edge_seen_t s;
    uint32_t cut;
    for (int k = 0; k < ALL; k++) {
        const edge_order_t o = nth(k);
        edge_plan_t p;
        assert(edge_plan(&o, &p));
        for (int live = 0; live < 2; live++) {
            for (double step = 20; step <= EDGE_LOOK_MAX_NS; step += 45) {
                play_t f = PLAY_WELL;
                f.step_ns = step;
                play(&p, live, &f, &s);
                assert(edge_judge(&p, live, &s, &cut) == EDGE_AS_ORDERED && !cut);
            }
            for (int q = 0; q < 4; q++) {
                play_t f = PLAY_WELL;
                f.stuck_high = q;
                play(&p, live, &f, &s);
                assert(edge_judge(&p, live, &s, &cut) == (q == p.pad || q == p.on ? EDGE_NOT_SEEN : EDGE_WRONG)); /* one of the two up from the start looks like a late look */
                f = PLAY_WELL;
                f.dead = q;
                play(&p, live, &f, &s);
                assert(edge_judge(&p, live, &s, &cut) == (q == p.pad || q == p.on ? EDGE_WRONG : EDGE_AS_ORDERED));
            }
            play_t f = PLAY_WELL;
            f.stretch_ns = 600;
            play(&p, live, &f, &s);
            assert(edge_judge(&p, live, &s, &cut) == EDGE_WRONG);
            f = PLAY_WELL; /* one look too slow: nothing is said, however right the rest is; and never "as ordered" for one of the two that must stay off */
            f.slowest_ns = EDGE_LOOK_MAX_NS + 1.0;
            play(&p, live, &f, &s);
            assert(edge_judge(&p, live, &s, &cut) == EDGE_NOT_SEEN);
            f.stuck_high = p.pad ^ 1;
            play(&p, live, &f, &s);
            assert(edge_judge(&p, live, &s, &cut) == EDGE_WRONG);
            f = PLAY_WELL;
            f.late_ns = p.idle_ns + 500;
            play(&p, live, &f, &s);
            assert(edge_judge(&p, live, &s, &cut) == EDGE_NOT_SEEN);
        }
        for (unsigned less = 1; less < 4; less++) { /* the record ends before the pads are low again */
            play(&p, true, &PLAY_WELL, &s);
            s.n -= (uint16_t)less;
            assert(edge_judge(&p, true, &s, &cut) != EDGE_AS_ORDERED);
        }
        /* another plan's pulses, or another transistor's */
        for (int m = 0; m < ALL; m++) {
            const edge_order_t q = nth(m);
            edge_plan_t p2;
            assert(edge_plan(&q, &p2));
            play(&p2, true, &PLAY_WELL, &s);
            if (memcmp(&p, &p2, sizeof p)) assert(edge_judge(&p, true, &s, &cut) == EDGE_WRONG);
        }
        /* PERMIT: up in a trial is wrong; falling in a shot is reported with its time; not up at all is a cut from the start */
        play(&p, true, &PLAY_WELL, &s);
        assert(edge_judge(&p, false, &s, &cut) == EDGE_WRONG);
        play(&p, false, &PLAY_WELL, &s);
        assert(edge_judge(&p, true, &s, &cut) == EDGE_CUT && !cut);
        for (double t = 1000; t < edge_on_ns(&p) + 4000.0; t += 700) {
            play_t f = PLAY_WELL;
            f.permit_falls_ns = p.idle_ns + t;
            play(&p, true, &f, &s);
            assert(edge_judge(&p, true, &s, &cut) == EDGE_CUT && fabs(cut - t) <= 200);
        }
        s.n = 0;
        assert(edge_judge(&p, true, &s, &cut) == EDGE_NOT_SEEN);
        s.n = EDGE_SEEN_MAX + 1;
        assert(edge_judge(&p, true, &s, &cut) == EDGE_NOT_SEEN);
        play(&p, true, &PLAY_WELL, &s);
        s.full = true;
        assert(edge_judge(&p, true, &s, &cut) == EDGE_NOT_SEEN);
    }
}

int main(void)
{
    test_who_is_on(); test_limits(); test_typed(); test_ladder(); test_read_back();
    for (int r = EDGE_FIRED; r <= EDGE_FIRED_WRONG; r++) assert(strlen(edge_result_name((edge_result_t)r)) > 5);
    assert(!strcmp(edge_result_name((edge_result_t)99), "?"));
    puts("edge shot: all passed");
    return 0;
}
