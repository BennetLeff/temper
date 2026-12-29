/* Relay K1 that never closes, on the real binding (n21_binding.h "Relay K1"). The heating current then runs through R147, 33 ohm, and
 * F3, 250 mA, which is soldered in. The check compares the line's reading under a small load with its reading just before.
 *
 *     test_k1_open          the rows below, asserted
 *     test_k1_open wide     every start, for the figures in the commit and in REPORT.md
 *
 * F3: Schurter UMT 250, 3403.0160.11, time-current curve of the sheet, typical, read off the 250 mA line (its table says 0.2 A2s at 10 x,
 * which the curve's end gives as well). `share` is the largest part of the melting current squared, over any stretch of time from 1 ms
 * to 10 s, that a start has used. The curve is typical, so half of it is taken as the least a fuse may stand: share must stay
 * under 0.5. All calculated: no fuse was tried. */
#define NO_MAIN
#include <stdlib.h>
#include "test_board_r2.c"
#ifndef CONFIG_TEMPER_LINE_PAUSE
#define CONFIG_TEMPER_LINE_PAUSE 0
#endif

static double melt_a(double s)
{
    static const double T[] = {0.045, 0.1, 0.3, 1, 3, 10}, A[] = {2.06, 1.57, 1.12, 0.80, 0.62, 0.53};
    if (s <= T[0]) return sqrt(0.19 / s); /* no time for heat to leave */
    for (int k = 1; k < 6; k++) if (s <= T[k]) return A[k - 1] * pow(A[k] / A[k - 1], log(s / T[k - 1]) / log(T[k] / T[k - 1]));
    return A[5];
}
typedef struct { double share, i2t, ms, lowest, proof_ms; bool ran, on, k1; n21_fault_t fault; n21_line_loss_t loss; bool no_pan, tripped; } run_t;
typedef struct { double line, l, r, wire, soft; bool dead; unsigned phase, level; double sag, sag_ms, sag_for; } start_t;
static double f3_share(void)
{
    double most = 0;
    for (unsigned w = 1; w <= F.i2_n; w = w < 20 ? w + 1 : w * 5 / 4) {
        double sum = 0, a = melt_a(w * 1e-3), top = 0;
        for (unsigned k = 0; k < F.i2_n; k++) {
            sum += F.i2[k] - (k >= w ? F.i2[k - w] : 0);
            if (k + 1 >= w && sum > top) top = sum;
        }
        most = fmax(most, top / w / (a * a));
    }
    return most;
}
static run_t start(start_t s, unsigned most_ms)
{
    run_t o = {.lowest = 1};
    board();
    K.k1_dead = s.dead; K.wire_ohm = s.wire; K.soft_ohm = s.soft;
    F.vbus_peak = (float)(s.line * 1.41421356);
    s59_pan(s.r); F.model_L = s.l;
    restart();
    assert(until(is_on, 10000));
    press_start(); go(100 + s.phase);
    double idle = tele().last_half.line_rms_v;
    F.record = true;
    power_set_level(s.level ? s.level : 100);
    uint64_t from = 0, last = 0;
    for (unsigned m = 0; m < most_ms; m++) {
        go(1);
        if (F.gate && !from) from = F.now;
        F.dip = from && F.now >= from + s.sag_ms * 1000 && F.now < from + (s.sag_ms + s.sag_for) * 1000 ? s.sag : 0;
        n21_half_result_t h = tele().last_half;
        if (from && B.half_live && h.end_us != last) { last = h.end_us; o.lowest = fmin(o.lowest, h.line_rms_v / idle); }
        if (from && B.k1_proven && !(o.proof_ms > 0)) o.proof_ms = (double)(F.now - from) * 1e-3;
        if (from && !F.gate) { o.ms = (double)(F.now - from) * 1e-3; break; }
    }
    n21_telemetry_t t = tele();
    o.ran = from != 0; o.on = F.gate; o.fault = t.fault; o.loss = t.line_loss; o.no_pan = t.pan_refusal == N21_PAN_NO_PAN_STOP; o.k1 = t.pan_refusal == N21_PAN_K1_OPEN || t.fault == N21_FAULT_K1_OPEN; o.tripped = power_service_tripped();
    for (unsigned k = 0; k < F.i2_n; k++) o.i2t += F.i2[k] * 1e-3;
    o.share = f3_share();
    return o;
}
static const double LINE[] = {102, 108, 120, 132}, L[] = {55e-6, 60e-6, 66e-6, 75e-6, 85e-6}, R[] = {0.15, 0.5, 1, 2, 3.6, 5, 7};
static double worst;
static start_t worst_s;
static run_t worst_o;
static void open_grid(double soft, unsigned phases, unsigned level, bool print)
{
    unsigned n = 0, k1 = 0, low = 0, pan = 0, other = 0, runs = 0;
    worst = 0;
    double longest = 0;
    for (unsigned a = 1; a < 4; a++) for (unsigned l = 0; l < 5; l++) for (unsigned r = 0; r < 7; r++) for (unsigned p = 0; p < phases; p++) {
        start_t s = {.line = LINE[a], .l = L[l], .r = R[r], .soft = soft, .dead = true, .phase = 7 * p, .level = level};
        run_t o = start(s, 6000);
        assert(o.ran && !(o.proof_ms > 0)); /* never taken for closed */
        n++;
        if (o.on) runs++;
        else if (o.k1) k1++;
        else if (o.loss == N21_LINE_LOW) low++;
        else if (o.no_pan) pan++;
        else { other++; if (print) printf("  other: %s\n", n21_fault_name(o.fault)); }
        longest = fmax(longest, o.ms);
        assert(!o.on && (o.k1 || s.line == 108)); /* on a low line the 100 V floor may come first, and says so */
        if (o.share > worst) { worst = o.share; worst_s = s; worst_o = o; }
    }
    printf("K1 open, %.1f ohm, level %u: %u starts: %u RELAY K1, %u under 100 V, %u no pan, %u other, %u run on. Longest %.0f ms. F3 worst %.2f of its curve "
           "(%.3f A2s in %.0f ms; %.0f V, %.0f uH, %.2f ohm)\n", soft, level ? level : 100, n, k1, low, pan, other, runs, longest, worst, worst_o.i2t, worst_o.ms,
           worst_s.line, worst_s.l * 1e6, worst_s.r);
}
static int by_size(const void *a, const void *b) { double x = *(const double *)a, y = *(const double *)b; return (x > y) - (x < y); }
/* K1 closed: how often the check stops a sound cooker. */
static unsigned closed_grid(double wire, double sag, double sag_ms, double sag_for, unsigned level, unsigned *starts)
{
    unsigned wrong = 0, pans = 0, stopped = 0, n = 0;
    double least = 1, proof[84];
    unsigned proofs = 0;
    for (unsigned a = 0; a < 4; a++) for (unsigned l = 0; l < 5; l += 2) for (unsigned r = 0; r < 7; r++) {
        start_t s = {.line = LINE[a], .l = L[l], .r = R[r], .wire = wire, .soft = 36.2, .phase = 3 * r, .level = level, .sag = sag, .sag_ms = sag_ms, .sag_for = sag_for};
        run_t o = start(s, 2500);
        assert(K.writes == 0 && K.pin);
        n++;
        wrong += o.k1;
        pans += o.k1 && s.r >= 2; /* 0.15 is an empty coil, 0.5 and 1 heat hardly at all */
        stopped += o.tripped && !o.k1;
        least = fmin(least, o.lowest);
        if (o.proof_ms > 0) proof[proofs++] = o.proof_ms;
    }
    qsort(proof, proofs, sizeof *proof, by_size);
    printf("K1 closed, wiring %.1f ohm, sag %2.0f %% from %3.0f ms after RUN_EN for %4.0f ms, level %3u: %u starts, %u stopped as RELAY K1 (%u of the 48 with 2 ohm or more), %u stopped otherwise, line/idle at least %.3f; %u proven, half of them within %.0f ms, the slowest %.0f\n",
           wire, sag * 100, sag_ms, sag_for, level ? level : 100, n, wrong, pans, stopped, least, proofs, proofs ? proof[proofs / 2] : 0, proofs ? proof[proofs - 1] : 0);
    *starts += n;
    assert(pans <= (sag < 0.12 ? 12 : 28)); /* only with a sag, and at 12 of 48 the check still tells most pans from R147 */
    return wrong;
}
/* Seen closed, K1 is not asked again however often the heat goes off and on; only when the stage has been taken down. */
static bool k1_named(void) { return tele().pan_refusal == N21_PAN_K1_OPEN || tele().fault == N21_FAULT_K1_OPEN; }
static void armed_board(double wire, double r, double l)
{
    board();
    K.wire_ohm = wire; K.soft_ohm = 36.2;
    s59_pan(r); F.model_L = l;
    restart();
    assert(until(is_on, 10000));
    press_start(); go(100);
}
static void test_second_cook(void)
{
    armed_board(0.3, 3.6, 66e-6);
    for (int cook = 0; cook < 3; cook++) {
        power_set_level(100); go(1500);
        assert(F.gate && B.k1_proven);
        power_set_level(0); go(200);
        assert(!F.gate && B.k1_proven && !has_fault());
    }
    F.line_present = false; go(400); /* the mains goes: the stage locks, its pads go low, and what was known of K1 with them */
    assert(!F.gate && !F.pads_live && !B.k1_proven);
    tests++;
}
/* K1 open: a new START is enough after the first two stops, not by itself, and the third locks until a restart. F3 stands all three. */
static void test_three_stops_lock(bool wide)
{
    double most = 0;
    unsigned n = 0, third = 0, second = 0, low = 0, empty = 0;
    for (unsigned a = CONFIG_TEMPER_LINE_PAUSE ? 2 : 1; a < 4; a++) for (unsigned l = 0; l < 5; l += wide ? 1 : 2) for (unsigned r = 0; r < 7; r += wide ? 1 : 3) {
        board();
        K.k1_dead = true; K.soft_ohm = 33;
        F.vbus_peak = (float)(LINE[a] * 1.41421356);
        s59_pan(R[r]); F.model_L = L[l];
        restart();
        assert(until(is_on, 10000));
        press_start(); go(100);
        F.record = true;
        unsigned t = 0;
        n++;
        while (t < 5 && !power_service_tripped()) {
            t++;
            unsigned rises = tele().gate_rises;
            power_set_level(100); go(2200);
            /* An all but empty coil (0.5 ohm or less) hardly loads the bus: the missing pan may be seen first, and up to 0.3 s later.
             * That time is for the missing pan alone: a stop for K1 must have come within the 2.2 s. */
            bool late = F.gate;
            for (int m = 0; F.gate && R[r] <= 0.5 && m < 300; m++) go(1);
            assert(!F.gate && tele().gate_rises == rises + 1); /* no second try before the request was withdrawn */
            assert(!late || tele().pan_refusal == N21_PAN_NO_PAN_STOP);
            if (R[r] <= 0.5 && tele().pan_refusal == N21_PAN_NO_PAN_STOP) { empty++; break; }
            assert(k1_named() || (LINE[a] == 108 && tele().line_loss == N21_LINE_LOW && power_service_tripped())); /* the 100 V floor was sooner */
            assert(power_service_tripped() || F.pads_live);
            power_set_level(0); go(300);
        }
        assert(t <= 3 && !tele().still_on);
        if (tele().pan_refusal == N21_PAN_NO_PAN_STOP) { assert(f3_share() < 0.5); continue; }
        if (!k1_named()) { low++; continue; }
        assert(tele().fault == N21_FAULT_K1_OPEN);
        assert(t == 3 || tele().line_loss == N21_LINE_LOW); /* the 100 V floor locks it sooner, and the part is named all the same */
        third += t == 3; second += t < 3;
        unsigned rises = tele().gate_rises;
        for (int k = 0; k < 6; k++) { power_set_level(k & 1 ? 100 : 0); assert(!n21_request_interlock_reset(&B, true)); go(200); }
        assert(tele().gate_rises == rises && K.writes == 0 && !strcmp(n21_fault_name(tele().fault), "RELAY K1 NOT CLOSED"));
        most = fmax(most, f3_share());
    }
    K.k1_dead = false; K.k1_open_heat = 0; restart();
    assert(until(is_on, 10000));
    press_start(); go(100); power_set_level(100); go(1500);
    assert(F.gate && B.k1_proven && !has_fault());
    printf("K1 open, START every 2.5 s: %u pans, locked by the third stop %u, sooner %u, by the 100 V floor alone %u, held for want of a pan %u; F3 worst %.2f of its curve over all of them\n", n, third, second, low, empty, most);
    assert(most < 0.5);
    tests++;
}
#if !CONFIG_TEMPER_LINE_PAUSE
/* K1 closed, and another appliance pulls the line down 10 % for 0.4 s. */
static void test_sag_costs_a_start_at_most(bool wide)
{
    unsigned n = 0, stops = 0, again = 0, locked = 0;
    for (unsigned l = 0; l < 5; l += wide ? 1 : 2) for (unsigned r = 1; r < 7; r += wide ? 1 : 2) for (int at = -200; at <= 200; at += wide ? 50 : 100) {
        armed_board(1, R[r], L[l]);
        go(300);
        for (int m = 0; m < 1500; m++) {
            if (m == 300) power_set_level(100);
            F.dip = m >= 300 + at && m < 700 + at ? 0.1 : 0;
            go(1);
        }
        n++;
        if (F.gate) continue;
        stops++;
        locked += power_service_tripped();
        power_set_level(0); go(500); power_set_level(100); go(1500);
        again += F.gate;
        assert(!B.k1_proven || B.k1_stops == 0); /* a proof wipes the count: false stops a month apart do not add up */
    }
    printf("K1 closed, 10 %% sag round START: %u starts, %u stopped, %u of them heat at the next START, %u locked\n", n, stops, again, locked);
    assert(stops > 0 && again == stops && locked == 0);
    /* and in a hold that goes off and on */
    unsigned runs = 0, on = 0;
    for (unsigned l = 0; l < 5; l += wide ? 1 : 2) for (unsigned r = 1; r < 7; r += wide ? 1 : 2) for (int at = 0; at < 12; at += wide ? 1 : 4) {
        armed_board(1, R[r], L[l]);
        power_set_level(100); go(2500);
        if (!B.k1_proven) continue;
        for (int m = 0; m < 1600; m++) {
            if (m % 40 == 0) power_set_level((m / 40) & 1 ? 10 : 0);
            F.dip = m >= 600 + 7 * at && m < 1000 + 7 * at ? 0.1 : 0;
            go(1);
        }
        F.dip = 0;
        power_set_level(0); go(50); power_set_level(100); go(300);
        runs++;
        on += F.gate;
    }
    printf("K1 closed, a warm hold off and on every 40 ms, 10 %% sag: %u runs, %u still heat\n", runs, on);
    assert(runs > 0 && on == runs);
    tests++;
}
#endif
int main(int argc, char **argv)
{
    bool wide = argc > 1 && !strcmp(argv[1], "wide");
    unsigned n = 0;
    open_grid(36.2, wide ? 4 : 1, 100, true);
    assert(worst < 0.5);
    open_grid(33.0, wide ? 4 : 1, 5, true);
    assert(worst < 0.5);
    if (wide) { open_grid(33.0, 4, 100, true); open_grid(36.2, 2, 20, true); assert(worst < 0.5); }
#if !CONFIG_TEMPER_LINE_PAUSE
    static const double W[] = {0.3, 1, 2};
    for (unsigned w = 0; w < 3; w++) {
        assert(closed_grid(W[w], 0, 0, 0, 100, &n) == 0);
        assert(closed_grid(W[w], 0, 0, 0, 10, &n) == 0);
        if (wide) for (unsigned k = 0; k < 4; k++) assert(closed_grid(W[w], 0, 0, 0, (unsigned[]){1, 5, 20, 40}[k], &n) == 0);
        assert(closed_grid(W[w], 0.05, 10, 300, 100, &n) == 0 || w == 2);
    }
    /* What it gets wrong: an appliance that starts at that moment. A stop, and never on a pan once K1 is known to be closed. */
    for (unsigned g = 0; g < 2; g++) for (unsigned d = 0; d < (wide ? 7 : 2); d++)
        (void)closed_grid(1, (double[]){0.10, 0.15}[g], (double[]){10, 200, -100, 0, 30, 60, 1000}[d], 300, 100, &n);
#endif
    /* Far from the pans the coil is made for: under 2 A the lag is not measured and the power is reckoned with cos = 1, far too high: that must not count as proof. */
    for (int k = 0; k < 12; k++) {
        run_t o = start((start_t){.line = 120, .l = 130e-6 + 20e-6 * (k / 3), .r = 2 + 2 * (k % 3), .soft = 36.2, .dead = true}, 3000);
        assert(o.ran && !(o.proof_ms > 0) && o.share < 0.5);
    }
    test_second_cook();
    test_three_stops_lock(wide);
#if !CONFIG_TEMPER_LINE_PAUSE
    test_sag_costs_a_start_at_most(wide);
#endif
    assert(c39_gate_rise_with_pads_live == 0 && c39_pads_released_early == 0 && pads_low_under_gate == 0);
    printf("K1 open: passed, %u starts with K1 closed\n", n);
    return 0;
}
