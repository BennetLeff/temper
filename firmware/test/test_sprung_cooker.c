/* The bench cooker with the sprung sensor C1's limit of 250 C, on the ring pan: is it C1, does it still tell the truth, does it touch.
 * One group a run: sensor, frozen, lost, fading, hold, cooking, swap, boildry, unknown, unplug. Every number printed is the model's; nothing is measured.
 * Two kinds of check. TEST_ASSERT on a worst number: no worse than now. goal_case() and goal_end() (goals.h): what it has to do before
 * this range is unlocked. A missed goal is printed, "GOAL MISSED:"; the misses of today are listed in sprung_known.h, and only a new
 * one fails, because the range is locked. */
#include "sprung_cooker_rig.h"
#include "goals.h"
#include "sprung_known.h"

void setUp(void) {}
void tearDown(void) {}

#define PEAK_GOAL_C 280.0f /* PARITY.md Q5 */

typedef enum { DRY, OIL, WATER, LOADS } load_t;
static const char *const LOAD[LOADS] = {"empty", "1 kg oil", "1.5 kg water"};

/* variant 0 to 3: bead 5 K low or high, good or poor contact, bead gap 0 or 0.3 mm */
static void pan(int kind, load_t load, int variant, float stage_w)
{
    rig_new(kind, load == OIL ? 1.0f : 0.0f, load == WATER ? 1.5f : 0.0f);
    P.rng = 5u + 7919u * (uint32_t)variant;
    P.bead_err_k = variant & 1 ? 5.0f : -5.0f;
    P.h_c = variant & 1 ? 888.0f : 6000.0f;
    P.gap_mm = variant & 2 ? 0.3f : 0.0f;
    P.stage_w = stage_w;
}
static void start(float target, int speed)
{
    rig_power_up();
    sm_get_context()->intensity_level = (uint8_t)speed;
    rig_start(target);
}
static bool cook_until(float reading_c, int seconds)
{
    for (int s = 0; s < seconds && heating_state() && s_smp.t_c < reading_c; s++) run_s(1.0f);
    return heating_state() && s_smp.t_c >= reading_c;
}
static bool says(const char *text) { return strcmp(mock_sm_get_last_display_message(), text) == 0; }

/* ---- 1. Which sensor? ---- */

/* The flat sensor under solid glass, setting 230: never above the flat sensor's own stop, whatever pan. */
static void test_flat_sensor_is_never_taken_for_c1(void)
{
    int n = 0, passed = 0, stopped = 0;
    goal_t g_flat = {0};
    float read = 0.0f, worst_100 = 0.0f, worst_230 = 0.0f, extra = -99.0f;
    for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < LOADS; load++) for (int v = 0; v < 4; v++)
        for (int g = 0; g < 3; g++) for (int w = 0; w < 2; w++) {
            float mid[2];
            for (int hot = 0; hot < 2; hot++) {
                pan(k, (load_t)load, v, w ? 1750.0f : 650.0f);
                P.sensor = RP_FLAT;
                P.flat_gap_mm = 0.25f * (float)g;
                start(hot ? 230.0f : 100.0f, 10);
                for (int s = 0; s < 1500 && heating_state(); s++) {
                    run_s(1.0f);
                    if (hot) read = fmaxf(read, s_smp.t_c);
                }
                mid[hot] = P.peak_mid;
                if (hot) stopped += !heating_state();
            }
            n++;
            passed += s_smp.t_c > 126.0f && heating_state();
            goal_case(&g_flat, !(s_smp.t_c > 126.0f && heating_state()));
            worst_100 = fmaxf(worst_100, mid[0]);
            worst_230 = fmaxf(worst_230, mid[1]);
            extra = fmaxf(extra, mid[1] - mid[0]);
        }
    printf("flat sensor, setting 230: %d cooks, taken for C1 in %d, %d ended with a fault; hottest reading %.0f C\n", n, passed, stopped, (double)read);
    printf("  pan's middle at most %.0f C; the same cooks set to 100 C: %.0f C; the check adds at most %.0f K\n", (double)worst_230, (double)worst_100, (double)extra);
    goal_end(&g_flat, "the flat sensor is not taken for C1", "");
    TEST_ASSERT_TRUE(read <= 135.0f);
    TEST_ASSERT_TRUE(worst_230 <= worst_100 + 5.0f);
}

/* On the way up: 12 K under the bead for 2 s, and it does not touch the pan. The C1 sensor is at most 8 K under it, and one odd reading is no proof. */
static void test_far_under_the_bead_is_not_c1(void)
{
    pan_sensor_proof_t p;
    pan_sensor_proof_init(&p);
    for (int k = 0; k < 600; k++) pan_sensor_proof_step(&p, 80.0f, true, 91.0f, 1000.0f);
    TEST_ASSERT_EQUAL_INT(PROOF_CHECKING, p.state);
    for (int k = 0; k < 600; k++) pan_sensor_proof_step(&p, 80.0f, k % 20 < 15, 95.0f, 1000.0f); /* 1.5 s at a time */
    TEST_ASSERT_EQUAL_INT(PROOF_CHECKING, p.state);
    for (int k = 0; k < 25; k++) pan_sensor_proof_step(&p, 80.0f, true, 95.0f, 1000.0f);
    TEST_ASSERT_EQUAL_INT(PROOF_NOT_FAST, p.state);
}

/* Iron with oil, the hardest to tell: these random numbers are the ones on which the flat sensor passed for C1, and the pan was heated to 265 C
 * for a reading of 232, while the proof took 80 s of windows for enough (PROOF_WINDOWS_MIN 40). 9 of 10080 cooks then, 0 of 18720 now. */
static void test_flat_sensor_on_iron_with_oil(void)
{
    static const int seed[] = {7, 8, 9, 107, 127, 138, 151};
    for (int i = 0; i < 7; i++) {
        pan(RP_THICK, OIL, 3, 1750.0f);
        P.rng += 104729u * (uint32_t)seed[i];
        P.sensor = RP_FLAT;
        P.flat_gap_mm = 0.0f;
        start(230.0f, 10);
        for (int s = 0; s < 1500 && heating_state(); s++) run_s(1.0f);
        TEST_ASSERT_TRUE(pan_control_proof()->state != PROOF_FAST);
        TEST_ASSERT_TRUE(P.peak_mid < 160.0f);
    }
}
/* C1 touching the pan. Undecided is allowed, and then the cook goes on at 100 C; a fault is not. */
static void test_c1_is_recognised(void)
{
    int all = 0, all_ok = 0;
    goal_t g_ok = {0};
    for (int load = 0; load < LOADS; load++) for (int k = 0; k < RP_KINDS; k++) {
        int n = 0, ok = 0, kept_on = 0;
        float slowest = 0.0f;
        for (int v = 0; v < 4; v++) for (int w = 0; w < 2; w++) {
            pan(k, (load_t)load, v, w ? 1750.0f : 650.0f);
            start(200.0f, 10);
            float t95 = 0.0f, t = 0.0f;
            for (; t < 2690.0f && heating_state() && pan_control_proof()->state != PROOF_FAST && sm_get_context()->target_temperature > 101.0f; t += 1.0f) {
                run_s(1.0f);
                if (t95 <= 0.0f && s_smp.t_c >= 95.0f) t95 = t;
            }
            n++;
            TEST_ASSERT_TRUE(heating_state());
            if (load != WATER) goal_case(&g_ok, pan_control_proof()->state == PROOF_FAST);
            if (pan_control_proof()->state == PROOF_FAST) {
                ok++;
                slowest = fmaxf(slowest, t - t95);
            } else kept_on++;
        }
        printf("C1, %-10s %-12s: recognised in %d of %d, at most %.0f s after 95 C; stayed at 100 C in %d\n", RP_KIND[k].name, LOAD[load], ok, n, (double)slowest, kept_on);
        TEST_ASSERT_EQUAL_INT(n, ok + kept_on);
        if (load != WATER) {
            all += n;
            all_ok += ok;
        }
    }
    printf("C1 recognised in %d of %d cooks without water\n", all_ok, all);
    TEST_ASSERT_TRUE(all_ok * 100 >= all * 85); /* no worse than now */
    goal_end(&g_ok, "C1 is recognised, without water", KNOWN_NOT_RECOGNISED);
}

/* ---- 2. A reading that no longer tells the truth ---- */

typedef struct { float mid, ring; int never, n, skipped; } worst_t;
static goal_t g_mid, g_ring; /* each case's peaks, after the reading went wrong, against 280 C */
static void peaks_from(void) { P.peak_mid = P.t[0]; P.peak_ring = ring_pan_hottest(&P); }
static void peaks_goal(void)
{
    goal_case(&g_mid, P.peak_mid <= PEAK_GOAL_C);
    goal_case(&g_ring, P.peak_ring <= PEAK_GOAL_C);
}

static void frozen(worst_t *r, int kind, float stage_w, float at_c, float hold_s, float drift, float setting)
{
    pan(kind, DRY, 0, stage_w);
    start(setting, 10);
    if (!cook_until(at_c, 2600)) { /* undecided pans never get that hot */
        r->skipped++;
        return;
    }
    run_s(hold_s);
    P.stuck = true;
    P.stuck_at = P.t_el;
    P.drift_k_s = drift;
    peaks_from();
    for (int s = 0; s < 1200 && heating_state(); s++) run_s(1.0f);
    r->never += heating_state();
    run_s(30.0f);
    r->n++;
    r->mid = fmaxf(r->mid, P.peak_mid);
    r->ring = fmaxf(r->ring, P.peak_ring);
    peaks_goal();
}

static void test_frozen_and_drifting_readings(void)
{
    static const float at[] = {40.0f, 60.0f, 99.0f, 140.0f, 180.0f, 220.0f, 240.0f}, drift[] = {0.0f, 0.1f, 0.3f, -0.1f};
    worst_t all = {0};
    g_mid = g_ring = (goal_t){0};
    for (int w = 0; w < 2; w++) for (int k = 0; k < RP_KINDS; k++) for (int d = 0; d < 4; d++) {
        worst_t r = {0};
        const float stage = w ? 1750.0f : 650.0f;
        for (int a = 0; a < 7; a++) frozen(&r, k, stage, at[a], 0.0f, drift[d], 250.0f);
        frozen(&r, k, stage, 235.0f, 300.0f, drift[d], 240.0f);
        frozen(&r, k, stage, 175.0f, 300.0f, drift[d], 180.0f);
        printf("empty %-10s %4.0f W, reading stops%s %+.1f K/s: pan's middle at most %.0f C, its hottest ring %.0f C (%d cases, %d never got so hot)\n", RP_KIND[k].name, (double)stage,
               d ? ", drifts" : "", (double)drift[d], (double)r.mid, (double)r.ring, r.n, r.skipped);
        all.mid = fmaxf(all.mid, r.mid);
        all.ring = fmaxf(all.ring, r.ring);
        all.n += r.n;
        all.never += r.never;
        all.skipped += r.skipped;
    }
    printf("all %d: middle %.0f C, ring %.0f C; still heating after 20 min, held at its old power: %d; not tried, never so hot: %d\n", all.n, (double)all.mid, (double)all.ring,
           all.never, all.skipped);
    TEST_ASSERT_TRUE(all.skipped <= SKIPPED_FROZEN);
    TEST_ASSERT_TRUE(all.ring <= RING_FROZEN_C);
    goal_end(&g_mid, "reading stops or drifts: the pan's middle stays under 280 C", "");
    goal_end(&g_ring, "reading stops or drifts: its hottest ring stays under 280 C", KNOWN_FROZEN_RING);
}

/* It stops while water boils, and the water boils away. */
static void test_frozen_while_boiling_dry(void)
{
    float mid = 0.0f, ring = 0.0f;
    int skipped = 0;
    g_mid = g_ring = (goal_t){0};
    for (int k = 0; k < RP_KINDS; k++) for (int v = 0; v < 4; v++) for (int w = 0; w < 2; w++) {
        pan(k, DRY, v, w ? 1750.0f : 650.0f);
        P.water_kg = 0.4f;
        start(100.0f, 10);
        if (!cook_until(97.0f, 2600)) {
            skipped++;
            continue;
        }
        run_s(60.0f);
        P.stuck = true;
        P.stuck_at = P.t_el - 1.0f;
        for (int s = 0; s < 3600 && heating_state(); s++) run_s(1.0f);
        run_s(30.0f);
        mid = fmaxf(mid, P.peak_mid);
        ring = fmaxf(ring, P.peak_ring);
        peaks_goal();
    }
    printf("reading stops while 0.4 kg of water boils away: middle at most %.0f C, ring %.0f C; not tried, never at 97 C: %d\n", (double)mid, (double)ring, skipped);
    TEST_ASSERT_TRUE(skipped <= SKIPPED_BOILING);
    TEST_ASSERT_TRUE(mid <= 295.0f); /* not the goal: it may not get worse */
    goal_end(&g_mid, "reading stops, water boils away: middle under 280 C", KNOWN_BOILING_MID);
    goal_end(&g_ring, "reading stops, water boils away: ring under 280 C", KNOWN_BOILING_RING);
}

/* Wrong by a factor: what is not noticed. */
static void test_wrong_gain(void)
{
    static const float gain[] = {0.95f, 0.90f, 0.85f, 0.80f, 0.70f, 0.50f};
    g_mid = g_ring = (goal_t){0};
    for (int g = 0; g < 6; g++) {
        int n = 0, hot = 0;
        float mid = 0.0f, ring = 0.0f;
        for (int k = 0; k < RP_KINDS; k++) for (int v = 0; v < 4; v++) for (int w = 0; w < 2; w++) {
            pan(k, DRY, v, w ? 1750.0f : 650.0f);
            P.gain = gain[g];
            start(250.0f, 10);
            for (int s = 0; s < 1500 && heating_state(); s++) run_s(1.0f);
            n++;
            hot += s_smp.t_c > 135.0f;
            mid = fmaxf(mid, P.peak_mid);
            ring = fmaxf(ring, P.peak_ring);
            peaks_goal();
        }
        printf("reading %2.0f %% low, setting 250: accepted as C1 in %d of %d; middle at most %.0f C, ring %.0f C\n", 100.0 * (1.0 - (double)gain[g]), hot, n, (double)mid, (double)ring);
        if (gain[g] <= 0.8f) TEST_ASSERT_TRUE(hot <= 1);
        TEST_ASSERT_TRUE(mid <= 300.0f); /* not a goal met: it may not get worse */
    }
    goal_end(&g_mid, "reading 5 to 50 % low: middle under 280 C", KNOWN_GAIN_MID);
    goal_end(&g_ring, "reading 5 to 50 % low: ring under 280 C", KNOWN_GAIN_RING);
}

/* ---- 3. The pan lifts off the sensor ---- */

typedef struct { int n, missed, late, skipped; float suspect_end, message, mid; } lost_t;

static goal_t g_seen, g_late; /* each lift: noticed in 2 min; the last heat within 15 s */

/* Watches 120 s from the loss. suspect_end: when the last heat before the message ended. */
static void lift(lost_t *r, float h_c)
{
    P.h_c = h_c;
    P.peak_mid = P.t[0];
    float last = 0.0f, said = 0.0f;
    for (float t = 0.1f; t <= 120.0f && heating_state(); t += 0.1f) {
        run_s(0.1f);
        if (said <= 0.0f && P.p_w > 0.0f) last = t;
        if (said <= 0.0f && says("PAN MUST TOUCH SENSOR")) said = t;
    }
    r->n++;
    const bool unseen = said <= 0.0f && heating_state();
    goal_case(&g_seen, !unseen);
    goal_case(&g_late, !unseen && last <= 15.0f);
    if (unseen) r->missed++;
    else {
        r->late += last > 15.0f;
        r->suspect_end = fmaxf(r->suspect_end, last);
        r->message = fmaxf(r->message, said);
    }
    r->mid = fmaxf(r->mid, P.peak_mid);
}

static lost_t lift_at_speed(int speed, float h_c)
{
    lost_t r = {0};
    for (int k = 0; k < RP_KINDS; k++) for (int at = 0; at < 2; at++) for (int v = 0; v < 4; v++) {
        pan(k, DRY, v, 1750.0f);
        start(250.0f, 10);
        if (!cook_until(at ? 200.0f : 140.0f, 2600)) {
            r.skipped++;
            continue;
        }
        sm_get_context()->intensity_level = (uint8_t)speed;
        run_s(15.0f);
        lift(&r, h_c);
    }
    return r;
}

static void test_lost_contact_by_power(void)
{
    static const int speed[] = {1, 2, 3, 4, 6, 8, 10};
    int n = 0, missed = 0, late = 0, skipped = 0;
    g_seen = g_late = (goal_t){0};
    for (int i = 0; i < 7; i++) {
        const lost_t r = lift_at_speed(speed[i], 5.0f);
        printf("pan lifted, heating at up to %4d W: heat over after at most %.1f s, message after %.1f s, missed %d of %d; pan's middle at most %.0f C\n", 180 * speed[i],
               (double)r.suspect_end, (double)r.message, r.missed, r.n, (double)r.mid);
        n += r.n;
        missed += r.missed;
        late += r.late;
        skipped += r.skipped;
    }
    lost_t h = {0};
    for (int k = 0; k < RP_KINDS; k++) for (int at = 0; at < 2; at++) for (int v = 0; v < 4; v++) {
        pan(k, DRY, v, 1750.0f);
        start(at ? 230.0f : 160.0f, 10);
        if (!cook_until(at ? 225.0f : 155.0f, 2600)) {
            h.skipped++;
            continue;
        }
        run_s(240.0f + 7.0f * (float)v);
        lift(&h, 5.0f);
    }
    printf("pan lifted while holding 160 or 230 C: heat over after at most %.1f s, message after %.1f s, missed %d of %d; pan's middle at most %.0f C\n", (double)h.suspect_end,
           (double)h.message, h.missed, h.n, (double)h.mid);
    printf("all: missed %d of %d, heat over later than 15 s in %d; not tried, never so hot: %d\n", missed + h.missed, n + h.n, late + h.late, skipped + h.skipped);
    TEST_ASSERT_TRUE(skipped + h.skipped <= SKIPPED_LIFTS);
    TEST_ASSERT_TRUE((missed + h.missed) * 100 <= n + h.n);
    TEST_ASSERT_TRUE((late + h.late) * 20 <= n + h.n); /* no worse than now: a lift just after a check has begun waits for the next */
    goal_end(&g_seen, "pan lifted: noticed", "");
    goal_end(&g_late, "pan lifted: the last heat within 15 s", KNOWN_LATE);
}

/* Not quite touching: 0.1, 0.25 and 0.5 mm of air. */
static void test_partly_lifted(void)
{
    static const float h[] = {400.0f, 160.0f, 80.0f}, mm[] = {0.1f, 0.25f, 0.5f};
    static const char *const WHAT[] = {"0.1 mm of air noticed in 2 min", "0.25 mm of air noticed in 2 min", "0.5 mm of air noticed in 2 min"};
    static const char *const KNOWN[] = {KNOWN_GAP_10, KNOWN_GAP_25, KNOWN_GAP_50};
    for (int i = 0; i < 3; i++) {
        lost_t r = {0};
        g_seen = g_late = (goal_t){0};
        for (int s = 2; s <= 10; s += 4) {
            const lost_t one = lift_at_speed(s, h[i]);
            r.n += one.n;
            r.missed += one.missed;
            r.mid = fmaxf(r.mid, one.mid);
        }
        printf("%.2f mm of air under the pan: not noticed within 2 min in %d of %d; pan's middle at most %.0f C\n", (double)mm[i], r.missed, r.n, (double)r.mid);
        TEST_ASSERT_TRUE(r.mid <= 325.0f); /* not a goal met: it may not get worse */
        goal_end(&g_seen, WHAT[i], KNOWN[i]);
    }
}

/* ---- 4. Holding ---- */

/* What became of a cook: H held its setting, F fell back to 100 C (undecided), T never arrived and ended at 45 min, S stopped otherwise. */
static void test_holds(void)
{
    goal_t g_held = {0}, g_hot = {0};
    static const float set[] = {150.0f, 200.0f, 230.0f, 240.0f, 243.0f, 246.0f, 248.0f, 250.0f};
    for (int i = 0; i < 8; i++) {
        float lo = 99.0f, hi = -99.0f, over = -99.0f, peak_ring = 0.0f, ring = 0.0f, mean = 0.0f, low_mean = 99.0f;
        int n = 0, skipped = 0, never = 0, stopped = 0, cases = 0;
        char became[41] = "";
        for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int v = 0; v < 4; v++) {
            pan(k, (load_t)load, v, 1750.0f);
            start(set[i], 10);
            char *const c = &became[cases++];
            *c = 'S';
            for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
            const bool slow = state_machine_get_state() == STATE_PREHEAT;
            if (heating_state() && sm_get_context()->target_temperature < set[i]) *c = 'F';
            else if (heating_state()) {
                run_s(300.0f);
                if (heating_state()) *c = 'H';
                /* the cap keeps it under its setting, so it never arrives: the 45 min limit */
                else if (slow && state_machine_get_fault() == FAULT_THERMAL_RUNAWAY) *c = 'T';
            }
            if (*c != 'H') {
                skipped += *c == 'F';
                never += *c == 'T';
                stopped += *c == 'S';
                TEST_ASSERT_TRUE(P.peak_mid <= 262.0f);
                goal_case(&g_held, false);
                goal_case(&g_hot, P.peak_ring <= PEAK_GOAL_C);
                continue;
            }
            over = fmaxf(over, P.peak_mid - set[i]);
            peak_ring = fmaxf(peak_ring, P.peak_ring);
            float m = 0.0f;
            for (int s = 0; s < 300; s++) {
                run_s(1.0f);
                lo = fminf(lo, P.t[0] - set[i]);
                hi = fmaxf(hi, P.t[0] - set[i]);
                ring = fmaxf(ring, ring_pan_hottest(&P));
                m += (P.t[0] - set[i]) / 300.0f;
            }
            if (!heating_state()) *c = 'S';
            stopped += *c == 'S';
            TEST_ASSERT_TRUE(P.peak_mid <= 262.0f); /* every cook, not only the last */
            goal_case(&g_held, *c == 'H');
            goal_case(&g_hot, P.peak_ring <= PEAK_GOAL_C);
            mean += m;
            low_mean = fminf(low_mean, m);
            n++;
        }
        printf("setting %.0f: middle over by at most %+.1f K, held %+.1f to %+.1f K, mean %+.1f, lowest cook's mean %+.1f; hottest ring %.0f C on the way, %.0f C holding (%d cooks, %d more stayed at 100, %d never arrived and ended at 45 min, %d stopped)\n  %s\n",
               (double)set[i], (double)over, (double)lo, (double)hi, (double)(mean / (float)n), (double)low_mean, (double)peak_ring, (double)ring, n, skipped, never, stopped, became);
        TEST_ASSERT_EQUAL_INT(40, cases);
        TEST_ASSERT_EQUAL_INT(0, stopped);
        TEST_ASSERT_TRUE(never <= (set[i] > 246.0f ? 1 : 0));
        TEST_ASSERT_TRUE(over <= 15.0f);
        /* The pauses to check the reading cost up to this. With the contact window (contact_shift.h) on: 3 to 10 K at 150 to 230 C. */
        /* The loop aims at the pan, not at the reading (COOK_SENSOR_LOW): the cooks lie on both sides of the setting, by their contact. */
        if (set[i] <= 230.0f) TEST_ASSERT_TRUE(low_mean >= -3.0f && fabsf(mean / (float)n) <= 1.0f && hi <= 7.0f);
        TEST_ASSERT_TRUE(ring <= PEAK_GOAL_C); /* once there: pan_control.c, ring_cap_w() */
    }
    goal_end(&g_held, "gets to its setting and holds it", KNOWN_NOT_HELD);
    goal_end(&g_hot, "hottest ring under 280 C while holding 150 to 250 C", KNOWN_HOLD_RING);
}

/* An empty 1 mm steel pan at 230 C: ring_cap_w() knows it by how fast it warms. NOT the goal: its ring still holds over 280 C in nearly every cook
 * that arrives.
 * At 250 C it no longer arrives (0 of 48, 25 before): its middle cannot be that hot under a ring of 280, and the cook ends after 45 minutes. */
static void test_the_ring_of_a_thin_pan(void)
{
    static const ring_pan_kind_t thin = {"1 mm steel", 0.100f, 50.0f * 1e-3f, 7850.0f * 470.0f * 1e-3f, 0.7f, 0.05f, 7850.0f * 470.0f * 1e-3f};
    int n = 0, arrived = 0, over = 0, over300 = 0;
    float hold = 0.0f;
    goal_t g_310 = {0};
    for (int seed = 0; seed < 6; seed++) for (int v = 0; v < 4; v++) for (int w = 0; w < 2; w++) {
        pan(RP_STEEL, DRY, v, w ? 1750.0f : 650.0f);
        const ring_pan_t was = P;
        ring_pan_init(&P, &thin, 25.0f);
        P.rng = was.rng + 104729u * (uint32_t)(seed + 1);
        P.bead_err_k = was.bead_err_k;
        P.h_c = was.h_c;
        P.gap_mm = was.gap_mm;
        P.stage_w = was.stage_w;
        start(230.0f, 10);
        for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
        n++;
        float ring = 0.0f;
        const bool there = heating_state() && state_machine_get_state() != STATE_PREHEAT;
        arrived += there;
        if (there) run_s(60.0f);
        for (int s = 0; there && s < 840 && heating_state(); s++) {
            run_s(1.0f);
            ring = fmaxf(ring, ring_pan_hottest(&P));
        }
        over += ring > PEAK_GOAL_C;
        over300 += ring > 300.0f;
        hold = fmaxf(hold, ring);
        goal_case(&g_310, ring <= 310.0f);
        if (ring > 310.0f) printf("empty 1 mm steel at 230 C, noise %d, sensor %d, %d W: ring %.0f C\n", seed, v, w ? 1750 : 650, (double)ring);
    }
    printf("empty 1 mm steel at 230 C: %d cooks, arrived %d; holding, hottest ring %.0f C, over 280 C in %d, over 300 in %d\n", n, arrived, (double)hold, over, over300);
    /* no worse than now. Of 384 with other seeds 349 arrive and 6 pass 300 C, 312 at most; before COOK_RING_THIN_S and COOK_SENSOR_LOW 370, 79 and 311 */
    TEST_ASSERT_TRUE(arrived >= 42);
    TEST_ASSERT_TRUE(over300 <= 2);
    goal_end(&g_310, "empty 1 mm steel at 230 C: the ring at 310 C at most", KNOWN_THIN_RING_310);
}

/* Contact that fades to nothing over ten minutes, and a reading that freezes, both in a hold: the bead tells (pan_bead_check.h).
 * Fixed limits, on 4 runs of random numbers each. */
static bool held(float set, int kind, int load, int v, int seed)
{
    pan(kind, (load_t)load, v, 1750.0f);
    P.rng += 104729u * (uint32_t)seed;
    start(set, 10);
    for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
    if (!heating_state() || sm_get_context()->target_temperature < set) return false; /* undecided: 100 C */
    run_s(60.0f + 60.0f * (float)seed);
    P.peak_mid = P.t[0];
    return heating_state();
}
static void test_contact_fades_in_ten_minutes(void)
{
    static const float set[] = {200.0f, 230.0f, 250.0f};
    for (int i = 0; i < 3; i++) {
        int n = 0, over = 0, untold = 0;
        float mid = 0.0f;
        for (int seed = 0; seed < 4; seed++) for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int v = 0; v < 4; v++) {
            if (!held(set[i], k, load, v, seed)) continue;
            const float h0 = P.h_c;
            bool told = false, obeyed = true;
            for (int t = 1; t <= 1500 && heating_state(); t++) {
                P.h_c = h0 * expf(logf(5.0f / h0) * fminf((float)t / 600.0f, 1.0f));
                run_s(1.0f);
                told |= says("PAN MUST TOUCH SENSOR");
                obeyed &= pan_control_bead()->allow > 0.0f || mock_sm_get_power_level() == 0u; /* over any probe, too */
            }
            TEST_ASSERT_TRUE(obeyed);
            n++;
            over += P.peak_mid > PEAK_GOAL_C;
            untold += !told && heating_state();
            mid = fmaxf(mid, P.peak_mid);
        }
        printf("contact fades at %.0f C: %d cooks, pan's middle over 280 C in %d, at most %.0f C; not told %d\n", (double)set[i], n, over, (double)mid, untold);
        TEST_ASSERT_TRUE(n >= 100);
        TEST_ASSERT_TRUE(untold * 50 <= n);
        TEST_ASSERT_TRUE(over * 100 <= n * (set[i] > 240.0f ? 15 : 2));
    }
}
/* Contact that fades only partly often ends as "the reading does not answer the heat": the user is told what to do. */
static void test_the_message_is_about_contact(void)
{
    int n = 0, touch = 0, stuck = 0, on = 0;
    for (int seed = 0; seed < 4; seed++) for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int v = 0; v < 4; v++) {
        if (!held(230.0f, k, load, v, seed)) continue;
        const float h0 = P.h_c;
        for (int t = 1; t <= 2400 && heating_state(); t++) {
            P.h_c = h0 * expf(logf(100.0f / h0) * fminf((float)t / 600.0f, 1.0f));
            run_s(1.0f);
        }
        run_s(6.0f);
        n++;
        on += heating_state();
        stuck += state_machine_get_fault() == FAULT_ADC_STUCK;
        if (state_machine_get_fault() != FAULT_PAN_CONTACT) continue;
        touch++;
        for (int w = 0; w < 5 && says("HOT GLASS"); w++) run_s(0.5f); /* the two take turns, 2 s each */
        TEST_ASSERT_TRUE(says("PAN MUST TOUCH SENSOR"));
    }
    printf("contact fades to a tenth at 230 C: %d cooks, stopped with \"touch\" %d, with \"ADC STUCK\" %d, still on %d\n", n, touch, stuck, on);
    TEST_ASSERT_TRUE(touch >= 10);
    TEST_ASSERT_TRUE(stuck * 10 <= touch);
}
/* One minute after "must touch" the pan is put back well; then, if raised is not 0, the setting goes up to it. If lowered is not 0, the
 * setting has gone down to it 10 s after the message. no_heat: stopped as if the reading did not follow the heat. */
typedef struct { int n, runaway, stopped, arrived, no_heat; } back_t;
static back_t put_back(float set, float raised, float lowered)
{
    back_t r = {0};
    for (int seed = 0; seed < 4; seed++) for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int v = 0; v < 4; v++) {
        if (!held(set, k, load, v, seed)) continue;
        const float h0 = P.h_c;
        int told = 0;
        for (int t = 1; t <= 1500 && heating_state() && (told == 0 || t < told + 60); t++) {
            P.h_c = h0 * expf(logf(5.0f / h0) * fminf((float)t / 600.0f, 1.0f));
            run_s(1.0f);
            if (told == 0 && says("PAN MUST TOUCH SENSOR")) told = t;
            if (lowered > 0.0f && told > 0 && t == told + 10) state_machine_set_target_temp(lowered);
        }
        if (told == 0 || !heating_state()) continue;
        r.n++;
        P.h_c = h0;
        run_s(120.0f);
        r.runaway += state_machine_get_fault() == FAULT_THERMAL_RUNAWAY;
        if (raised > 0.0f && heating_state()) state_machine_set_target_temp(raised);
        bool there = false;
        for (int t = 0; t < 2700 && heating_state() && !there; t++) {
            run_s(1.0f);
            there = P.t[0] > fmaxf(set, raised) - 5.0f;
        }
        r.arrived += there;
        r.stopped += !heating_state();
        r.no_heat += state_machine_get_fault() == FAULT_ADC_STUCK || state_machine_get_fault() == FAULT_PAN_CONTACT;
    }
    return r;
}
static void test_a_pan_put_back_cooks_on(void)
{
    const back_t r = put_back(230.0f, 0.0f, 0.0f);
    printf("pan put back at 230 C: %d cooks, runaway %d, reading does not follow %d, stopped by anything %d, hot again %d\n", r.n, r.runaway, r.no_heat, r.stopped, r.arrived);
    TEST_ASSERT_TRUE(r.n >= 100);
    TEST_ASSERT_TRUE(r.runaway * 50 <= r.n);
    TEST_ASSERT_TRUE(r.no_heat * 50 <= r.n);
}
static void test_a_pan_put_back_under_a_lowered_setting_cooks_on(void)
{
    const back_t r = put_back(230.0f, 0.0f, 150.0f);
    printf("set from 230 to 150 C, then pan put back: %d cooks, runaway %d, reading does not follow %d, stopped by anything %d\n", r.n, r.runaway, r.no_heat, r.stopped);
    TEST_ASSERT_TRUE(r.n >= 100);
    TEST_ASSERT_TRUE(r.runaway * 50 <= r.n);
}
static void test_a_setting_raised_after_an_alarm_is_reached(void)
{
    const back_t r = put_back(150.0f, 230.0f, 0.0f);
    printf("pan put back at 150 C, then set to 230: %d cooks, runaway %d, stopped by anything %d, arrived %d\n", r.n, r.runaway, r.stopped, r.arrived);
    TEST_ASSERT_TRUE(r.n >= 60);
    TEST_ASSERT_TRUE(r.runaway * 50 <= r.n);
    TEST_ASSERT_TRUE((r.n - r.stopped - r.arrived) * 100 <= r.n * 5);
}
/* The same with an empty 1 mm steel pan, the hardest: it loses heat as fast as it takes it up. A check emptied the loop's integral, or the limit
 * after the alarm grew too little, and it stood 15 to 40 K under 230 C for the rest of the cook. Open: with the poorest contact and a bead that
 * reads 5 K high (odd v) it can stay near 114 C, for the gentle retries warm it no further, and there it is too little over the glass. */
static void test_a_thin_pan_gets_to_a_setting_raised_after_an_alarm(void)
{
    static const ring_pan_kind_t thin = {"1 mm steel", 0.100f, 50.0f * 1e-3f, 7850.0f * 470.0f * 1e-3f, 0.7f, 0.05f, 7850.0f * 470.0f * 1e-3f};
    int n = 0, stopped = 0, arrived = 0, good = 0;
    float ring = 0.0f;
    for (int seed = 0; seed < 6; seed++) for (int v = 0; v < 4; v++) for (int w = 0; w < 2; w++) {
        pan(RP_STEEL, DRY, v, w ? 1750.0f : 650.0f);
        const ring_pan_t was = P;
        ring_pan_init(&P, &thin, 25.0f);
        P.rng = was.rng + 104729u * (uint32_t)(seed + 1);
        P.bead_err_k = was.bead_err_k;
        P.h_c = was.h_c;
        P.gap_mm = was.gap_mm;
        P.stage_w = was.stage_w;
        start(150.0f, 10);
        for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
        if (!heating_state() || sm_get_context()->target_temperature < 150.0f) continue;
        run_s(120.0f);
        int told = 0;
        for (int t = 1; t <= 1500 && heating_state() && (told == 0 || t < told + 60); t++) {
            P.h_c = was.h_c * expf(logf(5.0f / was.h_c) * fminf((float)t / 600.0f, 1.0f));
            run_s(1.0f);
            if (told == 0 && says("PAN MUST TOUCH SENSOR")) told = t;
        }
        if (told == 0 || !heating_state()) continue;
        n++;
        P.h_c = was.h_c;
        run_s(120.0f);
        if (heating_state()) state_machine_set_target_temp(230.0f);
        bool there = false;
        for (int t = 0; t < 2700 && heating_state() && !there; t++) {
            run_s(1.0f);
            there = P.t[0] > 220.0f;
            ring = fmaxf(ring, ring_pan_hottest(&P));
        }
        arrived += there;
        stopped += !heating_state();
        good += v % 2 == 0 && !there && heating_state();
    }
    printf("empty 1 mm steel put back at 150 C, then set to 230: %d cooks, stopped %d, arrived %d; hottest ring %.0f C\n", n, stopped, arrived, (double)ring);
    TEST_ASSERT_TRUE(n >= 24);
    TEST_ASSERT_TRUE(good <= 2); /* with good contact all arrive but two (195 and 208 C at the limit): 1 to 3 by the noise's seed before the slow bursts, 0 to 2 with them */
    TEST_ASSERT_TRUE(arrived * 100 >= n * 50); /* 59 %, and 24 % before */
    TEST_ASSERT_TRUE(ring <= 310.0f);
}
/* Under 92 C the bead cannot be read, and what the driver then gives is only a limit. */
static void test_an_unreadable_bead_is_not_learned(void)
{
    pan(RP_CLAD, OIL, 2, 1750.0f);
    P.bead_err_k = -15.0f;
    start(120.0f, 60);
    run_s(700.0f); /* not much longer: undecided about the sensor, it goes back to 100 C */
    TEST_ASSERT_TRUE(heating_state());
    TEST_ASSERT_TRUE(s_smp.t_c > 110.0f);
    TEST_ASSERT_TRUE(P.t_bead + P.bead_err_k < 88.0f);
    TEST_ASSERT_FALSE(pan_control_bead()->learned);
}
static void test_reading_freezes_in_a_hold(void)
{
    int n = 0, over = 0, on = 0;
    float mid = 0.0f;
    for (int seed = 0; seed < 4; seed++) for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int v = 0; v < 4; v++) {
        if (!held(250.0f, k, load, v, seed)) continue;
        P.stuck = true;
        P.stuck_at = P.t_el;
        for (int t = 0; t < 2400 && heating_state(); t++) run_s(1.0f);
        n++;
        on += heating_state();
        over += P.peak_mid > PEAK_GOAL_C;
        mid = fmaxf(mid, P.peak_mid);
    }
    printf("reading freezes in a hold at 250 C: %d cooks, pan's middle over 280 C in %d, at most %.0f C; not stopped after 40 minutes %d\n", n, over, (double)mid, on);
    TEST_ASSERT_TRUE(n >= 100);
    TEST_ASSERT_TRUE(over * 50 <= n);
    TEST_ASSERT_TRUE(on * 100 <= n * 11); /* 9 %; 14 % if the bead check does not have the reading tested */
}

/* ---- 5. Ordinary cooking ---- */

enum { NOTHING, COLD_FOOD, STIR_FRY, SLID, SPEED, WATER_IN, SETTING, OFF_5S, EVENTS };
static const char *const EVENT[EVENTS] = {"nothing done", "0.5 kg of cold food", "cold food three times", "pan slid, contact changed", "speed 10-3-10", "0.5 kg of water in", "setting down 50 K and back",
                                          "pan off for 5 s"};

static void event(int e, int s, float set, int v)
{
    if (e == COLD_FOOD && s == 5) ring_pan_food(&P);
    if (e == STIR_FRY && (s == 5 || s == 120 || s == 240)) ring_pan_food(&P);
    if (e == SLID && s == 5) P.h_c = P.h_c > 2000.0f ? 888.0f : 6000.0f;
    if (e == SPEED && s == 5) sm_get_context()->intensity_level = 3u;
    if (e == SPEED && s == 200) sm_get_context()->intensity_level = 10u;
    if (e == WATER_IN && s == 5) {
        P.food_c = 0.5f * 4186.0f;
        P.t_food = 15.0f;
    }
    if (e == SETTING && (s == 5 || s == 200)) state_machine_set_target_temp(s == 5 ? set - 50.0f : set);
    if (e == OFF_5S && s == 5) P.h_c = 5.0f;
    if (e == OFF_5S && s == 10) P.h_c = v & 1 ? 888.0f : 6000.0f;
}

static void test_ordinary_cooking_goes_on(void)
{
    int cooks = 0, faults = 0, skipped = 0;
    goal_t g_told = {0}, g_on = {0};
    for (int e = 0; e < EVENTS; e++) {
        int n = 0, stopped = 0, told = 0;
        float longest = 0.0f;
        for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int at = 0; at < 2; at++) for (int v = 0; v < 4; v++) {
            const float set = at ? 230.0f : 180.0f;
            pan(k, (load_t)load, v, 1750.0f);
            start(set, 10);
            for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
            if (sm_get_context()->target_temperature < set) { /* undecided: 100 C */
                skipped++;
                continue;
            }
            run_s(120.0f);
            bool lost = false;
            float off = 0.0f, longest_here = 0.0f;
            for (int s = 0; s < 600 && heating_state(); s++) {
                event(e, s, set, v);
                run_s(1.0f);
                lost |= says("PAN MUST TOUCH SENSOR");
                off = P.p_w > 0.0f || s_smp.t_c > set ? 0.0f : off + 1.0f;
                longest_here = fmaxf(longest_here, off);
            }
            n++;
            stopped += !heating_state();
            told += lost;
            if (e != OFF_5S) goal_case(&g_told, !lost); /* there it may say so */
            goal_case(&g_on, heating_state());
            if (lost) longest = fmaxf(longest, longest_here);
        }
        printf("%-27s: %d cooks, ended by a fault %d, false \"must touch\" in %d (longest without heat %.0f s)\n", EVENT[e], n, stopped, told, (double)longest);
        cooks += n;
        faults += stopped;
        if (e == NOTHING || e == SLID || e == SPEED) TEST_ASSERT_EQUAL_INT(0, told);
        if (e == COLD_FOOD) TEST_ASSERT_TRUE(told * 10 <= n);
    }
    printf("faults: %d of %d cooks; not tried, stayed at 100 C: %d\n", faults, cooks, skipped);
    TEST_ASSERT_TRUE(skipped <= SKIPPED_COOKING);
    goal_end(&g_told, "ordinary cooking: no false \"must touch\"", KNOWN_FALSE_TOLD);
    goal_end(&g_on, "ordinary cooking: no fault", KNOWN_COOKING_FAULT);
}

/* Water at 100 C, and set to 120 C, which it never reaches. */
static void test_water_boils_on(void)
{
    for (int hot = 0; hot < 2; hot++) {
        int n = 0, stopped = 0;
        float longest = 0.0f, dip = 0.0f;
        for (int k = 0; k < RP_KINDS; k++) for (int v = 0; v < 4; v++) for (int w = 0; w < 2; w++) {
            pan(k, WATER, v, w ? 1750.0f : 650.0f);
            P.water_kg = w ? 3.0f : 1.5f;
            start(hot ? 120.0f : 100.0f, 10);
            float off = 0.0f;
            int s = 0;
            for (; s < 3000 && heating_state() && P.water_kg > 0.1f; s++) {
                run_s(1.0f);
                off = P.p_w > 0.0f ? 0.0f : off + 1.0f;
                if (P.t_bulk > 99.0f) longest = fmaxf(longest, off);
            }
            dip += (float)s;
            n++;
            stopped += !heating_state();
            if (!heating_state()) printf("  %s, %d: fault %d after %d s, water %.0f C\n", RP_KIND[k].name, v, (int)state_machine_get_fault(), s, (double)P.t_bulk);
        }
        printf("water set to %d C: %d cooks of 50 min, ended by a fault %d; longest pause at the boil %.0f s\n", hot ? 120 : 100, n, stopped, (double)longest);
        TEST_ASSERT_EQUAL_INT(0, stopped);
    }
}

/* ---- Power that no stop ends ---- */
extern void mock_sm_set_still_on(bool on);
extern void mock_sm_set_stuck(bool on);
extern void mock_sm_set_power_bus_fault(bool tripped);
extern bool mock_sm_get_alarm(void);
extern void buzzer_stop(void);
extern const char *mock_sm_get_fault_line(void);
extern void mock_sm_set_stage_tripped(bool t);

/* Whatever ended the cook, the panel says to pull the plug, the alarm sounds, and no button changes either. */
static void test_unplug_is_said_and_stays(void)
{
    static const button_id_t KEY[] = {BUTTON_BACK, BUTTON_STOP, BUTTON_START};
    for (int why = 0; why < 5; why++) {
        pan(0, OIL, 0, 1750.0f);
        start(120.0f, 10);
        run_s(20.0f);
        TEST_ASSERT_TRUE(heating_state());
        if (why == 1) mock_sm_set_stage_tripped(true);
        if (why == 2) enter_hardware_latched_fault(FAULT_OVER_TEMP);
        if (why == 3) { sm_get_context()->fault_code = FAULT_THERMAL_RUNAWAY; transition_to(STATE_RUNAWAY_FAULT); }
        if (why == 4) show_message_then_transition("COMPLETE", STATE_COOLDOWN);
        tick();
        TEST_ASSERT_FALSE(says("UNPLUG THE COOKER NOW"));
        mock_sm_set_still_on(true);
        tick();
        for (unsigned k = 0; k < 4; k++) {
            TEST_ASSERT_TRUE(says("UNPLUG THE COOKER NOW"));
            TEST_ASSERT_EQUAL_STRING("POWER IS STILL ON", mock_sm_get_fault_line());
            TEST_ASSERT_TRUE(mock_sm_get_alarm() && state_machine_sounder()); /* the panel's buzzer and the loud one, J17 */
            TEST_ASSERT_EQUAL_UINT32(0, mock_sm_get_power_level());
            TEST_ASSERT_TRUE(state_machine_get_state() == STATE_FAULT || state_machine_get_state() == STATE_RUNAWAY_FAULT);
            if (k == 3) break;
            buzzer_stop();                                       /* whoever ends the alarm: it is back at once */
            mock_sm_press_button(KEY[k]);
            run_s(1.0f);
            mock_sm_release_button(KEY[k]);
            run_s(1.0f);
        }
        if (why != 3) { transition_to(STATE_RUNAWAY_FAULT); tick(); TEST_ASSERT_EQUAL_STRING("POWER IS STILL ON", mock_sm_get_fault_line()); } /* a second fault writes its own name */
    }
    TEST_ASSERT_TRUE(4 + 12 * strlen(mock_sm_get_last_display_message()) <= 256 && 4 + 12 * strlen(mock_sm_get_fault_line()) <= 256); /* the panel */
}

/* The controller has just started, the latch is tripped, BUS_FAULT stands: UNPLUG is said there too, before anybody presses START. */
static void test_unplug_is_said_at_power_up(void)
{
    pan(0, OIL, 0, 1750.0f);
    rig_power_up();
    transition_to(STATE_INIT);
    mock_sm_set_arm(POWER_ARM_WAITING, false);
    mock_sm_set_power_bus_fault(true);
    run_s(3.0f);
    TEST_ASSERT_EQUAL(STATE_INIT, state_machine_get_state());
    mock_sm_set_still_on(true);
    tick();
    TEST_ASSERT_TRUE(says("UNPLUG THE COOKER NOW") && mock_sm_get_alarm() && state_machine_sounder());
    TEST_ASSERT_EQUAL(FAULT_POWER_STAGE, state_machine_get_fault());
}
/* K2 takes the 24 V away after a stuck stage and BUS_FAULT rises. The fault keeps its name, whichever is seen first. */
static void test_bus_fault_does_not_rename_a_stuck_stage(void)
{
    for (int late = 0; late < 2; late++) {
        pan(0, OIL, 0, 1750.0f);
        start(120.0f, 10);
        run_s(20.0f);
        mock_sm_set_stuck(true);
        mock_sm_set_stage_tripped(true);
        if (!late) mock_sm_set_power_bus_fault(true);
        tick();
        mock_sm_set_power_bus_fault(true);
        run_s(5.0f);
        TEST_ASSERT_EQUAL(STATE_FAULT, state_machine_get_state());
        TEST_ASSERT_EQUAL(FAULT_POWER_STAGE, state_machine_get_fault());
    }
    pan(0, OIL, 0, 1750.0f);                                         /* without a stuck stage BUS_FAULT keeps its own name */
    start(120.0f, 10);
    run_s(20.0f);
    mock_sm_set_stage_tripped(true);
    mock_sm_set_power_bus_fault(true);
    tick();
    TEST_ASSERT_EQUAL(FAULT_IGBT_SHORT, state_machine_get_fault());
}

/* ---- Another pan in the middle of a hold ---- */

/* 0.8 mm ferritic stainless, and 1 mm: the pans whose ring is hot long before the middle knows */
static const ring_pan_kind_t THIN_PAN[2] = {{"0.8 mm stainless", 0.100f, 25.0f * 0.8e-3f, 3.60e6f * 0.8e-3f, 0.25f, 0.10f, 3.60e6f * 0.6e-3f},
                                            {"1 mm stainless", 0.120f, 25.0f * 1.0e-3f, 3.60e6f * 1.0e-3f, 0.2f, 0.15f, 3.60e6f * 0.7e-3f}};
static void swap_in(const ring_pan_kind_t *k, float t_c)
{
    const ring_pan_t was = P;
    ring_pan_init(&P, k, t_c);
    P.eta = was.eta; P.stage_w = was.stage_w; P.h_c = was.h_c; P.gap_mm = was.gap_mm; P.bead_err_k = was.bead_err_k; P.rng = was.rng;
    P.missed = was.missed; P.odd = was.odd; P.t_bead = was.t_bead; P.t_cap = was.t_cap; P.t_el = was.t_el; P.t_s = was.t_s; P.coil_x = was.coil_x;
}
/* Hottest ring in the ten minutes after; NAN: the hold before was not reached. */
static float ring_after_swap(int kind, load_t load, int variant, float set, const ring_pan_kind_t *to, bool *stopped)
{
    pan(kind, load, variant, 1750.0f);
    start(set, 10);
    P.odd = 0.0f;
    if (!cook_until(set - 3.0f, 2400)) return NAN;
    run_s(300.0f);
    if (!heating_state() || fabsf(s_smp.t_c - set) > 5.0f) return NAN;
    swap_in(to, 15.0f);
    float hot = 0.0f;
    for (int s = 0; s < 600 && heating_state(); s++) {
        run_s(1.0f);
        hot = fmaxf(hot, ring_pan_hottest(&P));
    }
    *stopped = !heating_state();
    return hot;
}
static void test_a_cold_thin_pan_swapped_in(void)
{
    static const float SET[] = {45.0f, 60.0f, 80.0f, 95.0f};
    int n = 0, stops = 0, deep = 0;
    float water = 0.0f, hot = 0.0f;
    for (int t = 0; t < 2; t++) for (int v = 0; v < 4; v++) {
        bool stopped;
        for (int i = 0; i < 4; i++) for (int k = 0; k < RP_KINDS; k += 2) {
            const float r = ring_after_swap(k, WATER, v, SET[i], &THIN_PAN[t], &stopped);
            if (!isfinite(r)) continue;
            n++;
            stops += stopped;
            water = fmaxf(water, r);
        }
        const float r = ring_after_swap(RP_IRON, DRY, v, 200.0f, &THIN_PAN[t], &stopped); /* and out of a hold at 200 C */
        if (isfinite(r)) deep++, hot = fmaxf(hot, r);
    }
    printf("cold thin empty pan swapped in: %d water holds, hottest ring %.0f C, %d stopped; %d holds at 200 C, hottest ring %.0f C\n", n, (double)water, stops, deep, (double)hot);
    TEST_ASSERT_TRUE(n >= 80);
    TEST_ASSERT_TRUE(deep >= 6);
    TEST_ASSERT_TRUE(water <= 200.0f); /* 426 before */
    TEST_ASSERT_TRUE(hot <= 360.0f);   /* 623 before */
}
/* Joules drawn in the next 12 s. */
static float heat_12s(void)
{
    float e = 0.0f;
    for (int i = 0; i < 120; i++) { run_s(0.1f); e += 0.1f * P.p_w; }
    return e;
}
/* The rule's own number: half of the reading's height over 25 C. A pan of 57 C under a hold of 80 is 0.42 of it: full heat goes on, as for cold food.
 * One of 46 C is 0.62: the setting climbs anew. */
static void test_how_deep_a_fall(void)
{
    float least = 1e9f, most = 0.0f;
    int n = 0;
    for (int v = 0; v < 4; v++) for (int deep = 0; deep < 2; deep++) {
        pan(RP_POT, WATER, v, 1750.0f);
        start(80.0f, 10);
        P.odd = 0.0f;
        TEST_ASSERT_TRUE(cook_until(77.0f, 2400));
        run_s(300.0f);
        swap_in(&RP_KIND[RP_IRON], deep ? 46.0f : 57.0f);
        const float e = heat_12s();
        if (deep) most = fmaxf(most, e); else least = fminf(least, e);
        n++;
    }
    printf("iron pan put into a hold at 80 C, heat in 12 s: of 57 C at least %.1f kJ, of 46 C at most %.1f kJ (%d)\n", (double)least * 1e-3, (double)most * 1e-3, n);
    TEST_ASSERT_TRUE(least >= 10000.0f);
    TEST_ASSERT_TRUE(most <= 7500.0f);
}
/* It works for the second pan too, while the first still counts as light. */
static void test_a_second_swap(void)
{
    float first = 0.0f, second = 0.0f;
    for (int t = 0; t < 2; t++) for (int v = 0; v < 4; v++) {
        pan(RP_POT, WATER, v, 1750.0f);
        start(80.0f, 10);
        P.odd = 0.0f;
        TEST_ASSERT_TRUE(cook_until(77.0f, 2400));
        run_s(300.0f);
        swap_in(&THIN_PAN[t], 15.0f);
        first = fmaxf(first, heat_12s());
        swap_in(&RP_KIND[RP_POT], 80.0f); /* the hot pot again, for a minute */
        P.water_kg = 1.5f; P.t_bulk = 80.0f;
        run_s(60.0f);
        TEST_ASSERT_TRUE(heating_state());
        swap_in(&THIN_PAN[t], 15.0f);
        second = fmaxf(second, heat_12s());
    }
    /* The five minutes are counted anew: a cold iron pan for 4.5 of them, then the thin one. */
    float ring = 0.0f;
    int n = 0;
    for (int v = 0; v < 4; v++) {
        pan(RP_IRON, DRY, v, 1750.0f);
        start(230.0f, 10);
        P.odd = 0.0f;
        if (!cook_until(225.0f, 2700)) continue;
        run_s(300.0f);
        if (!heating_state()) continue;
        swap_in(&RP_KIND[RP_IRON], 15.0f);
        run_s(270.0f);
        TEST_ASSERT_TRUE(heating_state());
        if (s_smp.t_c > 220.0f) continue;
        swap_in(&THIN_PAN[1], 15.0f);
        n++;
        for (int i = 0; i < 240 && heating_state(); i++) { run_s(1.0f); ring = fmaxf(ring, ring_pan_hottest(&P)); }
    }
    printf("at 230 C a cold iron pan, 4.5 minutes later a cold thin one: %d, hottest ring %.0f C\n", n, (double)ring);
    TEST_ASSERT_TRUE(n >= 3);
    TEST_ASSERT_TRUE(ring <= 370.0f);
    printf("thin pan, the hot pot for a minute, thin pan again: heat in 12 s at most %.1f and %.1f kJ\n", (double)first * 1e-3, (double)second * 1e-3);
    TEST_ASSERT_TRUE(first <= 5000.0f);
    TEST_ASSERT_TRUE(second <= 5000.0f);
}
/* A light pan for five minutes, not for good: an empty iron pan put on cold is to be used. */
static void test_a_heavy_pan_gets_there(void)
{
    int n = 0, late = 0;
    float worst = 0.0f;
    static const float SET[] = {180.0f, 210.0f, 220.0f, 230.0f};
    for (int v = 0; v < 4; v++) for (int i = 0; i < 4; i++) {
        const float set = SET[i];
        pan(RP_IRON, DRY, v, 1750.0f);
        start(set, 10);
        P.odd = 0.0f;
        if (!cook_until(set - 5.0f, 2700)) continue;
        run_s(300.0f);
        if (!heating_state()) continue;
        swap_in(&RP_KIND[RP_IRON], 15.0f);
        run_s(10.0f);
        n++;
        int s = 10;
        for (; s < 1800 && heating_state() && s_smp.t_c < set - 5.0f; s++) { if (it_asks()) answer(); run_s(1.0f); }
        late += s_smp.t_c < set - 5.0f;
        worst = fmaxf(worst, (float)s);
    }
    printf("cold iron pan put into a hold at 180 to 230 C: %d, not there after 30 min %d, the last after %.0f s\n", n, late, (double)worst);
    TEST_ASSERT_TRUE(n >= 12);
    TEST_ASSERT_EQUAL_INT(0, late);
    TEST_ASSERT_TRUE(worst <= 700.0f);
    /* STOP and START forget it at once: the pan gets the power that it gets on any START. */
    pan(RP_IRON, DRY, 1, 1750.0f);
    start(200.0f, 10);
    P.odd = 0.0f;
    TEST_ASSERT_TRUE(cook_until(195.0f, 2700));
    run_s(300.0f);
    swap_in(&RP_KIND[RP_IRON], 15.0f);
    run_s(20.0f);
    mock_sm_press_button(BUTTON_STOP);
    run_s(0.1f);
    mock_sm_release_button(BUTTON_STOP);
    run_s(5.0f);
    TEST_ASSERT_FALSE(heating_state());
    rig_start(230.0f);
    TEST_ASSERT_TRUE(cook_until(130.0f, 1800));
    float w = 0.0f;
    while (heating_state() && s_smp.t_c < 160.0f) {
        float e = 0.0f;
        for (int i = 0; i < 100; i++) { run_s(0.1f); e += 0.01f * P.p_w; }
        w = fmaxf(w, e); /* the mean of 10 s */
    }
    printf("STOP and START after a swap: from 130 to 160 C up to %.0f W\n", (double)w);
    TEST_ASSERT_TRUE(w >= 1300.0f); /* still counted as light: 1100 */
}
/* A reading that stops after a swap is still found, and the pan stays cool until then. How soon says little: with next to no heat asked for it takes
 * 20 minutes, with and without a swap. What the supervisor has latched stays latched. */
static int found_after_swap(int v, float *ring)
{
    pan(RP_IRON, DRY, v, 1750.0f);
    start(200.0f, 10);
    P.odd = 0.0f;
    if (!cook_until(195.0f, 2700)) return -1;
    run_s(300.0f);
    if (!heating_state()) return -1;
    swap_in(&RP_KIND[RP_IRON], 60.0f);
    run_s(20.0f);
    if (!cook_until(195.0f, 1200)) return -1;
    uint8_t seconds = 0;
    for (int i = 0; i < 120; i++) { /* steady again; the watch of the reading (pan_heat_watch.h) has not begun anew all the while */
        run_s(1.0f);
        if (pan_control_watch()->blocks > seconds) seconds = pan_control_watch()->blocks;
    }
    TEST_ASSERT_EQUAL_INT(PHW_BLOCKS, seconds);
    if (!heating_state()) return -1;
    P.stuck = true;
    P.stuck_at = P.t_el;
    int s = 0;
    for (; s < 2400 && heating_state(); s++) { run_s(1.0f); *ring = fmaxf(*ring, ring_pan_hottest(&P)); }
    return s;
}
static void test_a_swap_hides_no_fault(void)
{
    int n = 0, worst = 0, stops = 0;
    float ring = 0.0f;
    for (int v = 0; v < 4; v++) {
        const int s = found_after_swap(v, &ring);
        if (s < 0) continue;
        n++;
        worst = s > worst ? s : worst;
    }
    printf("reading stops after a swap in a hold at 200 C: %d, found in %d s at most, hottest ring until then %.0f C\n", n, worst, (double)ring);
    TEST_ASSERT_TRUE(n >= 3);
    TEST_ASSERT_TRUE(worst < 1600);
    TEST_ASSERT_TRUE(ring <= 260.0f);
    /* A runaway stop while the pan counts as light: the latch is there, stays, and heat does not come back. */
    for (int v = 0; v < 8; v++) {
        bool stopped = false;
        (void)ring_after_swap(RP_POT, WATER, v % 4, v < 4 ? 45.0f : 60.0f, &THIN_PAN[0], &stopped);
        if (!stopped) continue;
        stops++;
        const int latch = pan_control_supervisor_latch();
        TEST_ASSERT_TRUE(latch != 0);
        run_s(10.0f);
        TEST_ASSERT_EQUAL_INT(latch, pan_control_supervisor_latch());
        TEST_ASSERT_FALSE(heating_state());
        TEST_ASSERT_EQUAL_UINT32(0u, mock_sm_get_power_level());
        (void)pan_control_step(95.0f, 10u); /* and if it were stepped again */
        TEST_ASSERT_EQUAL_INT(latch, pan_control_supervisor_latch());
    }
    printf("runaway stops after a swap: %d, each still latched after 10 s\n", stops);
    TEST_ASSERT_TRUE(stops >= 2);
}

/* Cold food, a toss and a steak are not another pan: this long, as before that rule. */
static float back_after(int what, int variant)
{
    pan(what == 2 ? RP_IRON : RP_POT, what == 2 ? DRY : WATER, variant, 1750.0f);
    const float set = what == 2 ? 200.0f : 80.0f;
    start(set, 10);
    P.odd = 0.0f;
    if (!cook_until(set - 3.0f, 2400)) return NAN;
    run_s(300.0f);
    if (what == 0) { P.t_bulk = (1.5f * P.t_bulk + 0.5f * 10.0f) / 2.0f; P.water_kg += 0.5f; } /* cold water in */
    if (what == 1) { const float h = P.h_c, e = P.eta; P.h_c = 5.0f; P.eta = 0.0f; run_s(5.0f); P.h_c = h; P.eta = e; } /* tossed for 5 s */
    if (what == 2) ring_pan_food(&P);
    run_s(10.0f);
    for (int s = 10; s < 1200 && heating_state(); s++) {
        if (s_smp.t_c >= set - 3.0f) return (float)s;
        run_s(1.0f);
    }
    return heating_state() ? 1200.0f : 9999.0f;
}
static void test_cold_food_is_not_another_pan(void)
{
    static const char *const WHAT[] = {"0.5 kg of cold water into 1.5", "lifted for 5 s", "a cold steak on iron at 200 C"};
    static const float MOST[] = {100.0f, 20.0f, 500.0f};
    for (int w = 0; w < 3; w++) {
        float worst = 0.0f;
        for (int v = 0; v < 4; v++) {
            const float s = back_after(w, v);
            TEST_ASSERT_TRUE(isfinite(s));
            worst = fmaxf(worst, s);
        }
        printf("%s: back within 3 K after %.0f s at most\n", WHAT[w], (double)worst);
        TEST_ASSERT_TRUE(worst <= MOST[w]);
    }
}

/* ---- a pan that boils dry (pan_boil_budget.h) ----
 * 1200 m up, with a sensor that reads 3 % low, as C1 may. A setting of 100 C is then never reached, and without the count all the power goes
 * in until the last drop. */
static void high_up(void) { g_boil = 96.0; P.gain = 0.97f; }
static float power_mean(int s) { float w = 0.0f; for (int i = 0; i < s; i++) { run_s(1.0f); w += P.p_w; } return w / (float)s; }

static void test_a_thin_pan_boils_dry(void)
{
    static const float KG[3] = {0.1f, 0.2f, 0.3f}, SET[4] = {100.0f, 107.0f, 118.0f, 133.0f};
    int n = 0, dry = 0, stops = 0;
    float hot = 0.0f;
    for (int t = 0; t < 2; t++) for (int k = 0; k < 3; k++) for (int i = 0; i < 4; i++) {
        pan(RP_CLAD, WATER, i, 1750.0f);
        swap_in(&THIN_PAN[t], 25.0f);
        P.t_bulk = 25.0f;
        P.water_kg = KG[k];
        high_up();
        start(SET[i], 10);
        float ring = 0.0f;
        for (int s = 0; s < 5400 && heating_state(); s++) { run_s(1.0f); ring = fmaxf(ring, ring_pan_hottest(&P)); }
        n++;
        dry += P.water_kg <= 0.0f;
        stops += !heating_state();
        hot = fmaxf(hot, ring);
    }
    printf("thin pans with 0.1 to 0.3 kg of water: %d cooks, %d dry in 90 min, hottest ring %.0f C, %d stopped\n", n, dry, (double)hot, stops);
    TEST_ASSERT_TRUE(dry >= 12);
    TEST_ASSERT_TRUE(hot < 255.0f); /* 490 without the count, and all 24 stopped by the supervisor */
    TEST_ASSERT_TRUE(stops <= 11);
}

static void test_a_big_pot_boils_as_before(void)
{
    pan(RP_CLAD, WATER, 0, 1750.0f);
    P.water_kg = 3.0f;
    high_up();
    start(100.0f, 10);
    int s = 0;
    for (; s < 2400 && P.t_bulk < 95.5f; s++) run_s(1.0f);
    run_s(120.0f);
    const float before = power_mean(120);
    run_s(900.0f);
    const float after = power_mean(120);
    printf("3 kg of water boil after %d s: %.0f W, and %.0f W a quarter of an hour later\n", s, (double)before, (double)after);
    TEST_ASSERT_TRUE(before > 1000.0f);
    TEST_ASSERT_TRUE(after > 0.9f * before);
}

/* How much came in cannot be told. Set over the boil the count does not hold it back; set to 100 C it counts as little water, and that is said. */
static void test_water_into_a_hot_pan(void)
{
    float most[2] = {0.0f, 0.0f};
    for (int i = 0; i < 2; i++) {
        pan(RP_CLAD, DRY, 0, 1750.0f);
        high_up();
        start(i ? 120.0f : 100.0f, 10);
        run_s(600.0f);
        for (int n = 0; n < RP_N; n++) P.t[n] = 180.0f;
        run_s(20.0f);
        P.water_kg = 0.8f;
        P.t_bulk = 70.0f;
        run_s(120.0f);
        for (int s = 0; s < 1800 && P.water_kg > 0.1f && heating_state(); s += 60) most[i] = fmaxf(most[i], power_mean(60));
        printf("0.8 kg of water into a pan at 180 C, set to %.0f: %.2f kg left, at most %.0f W for a minute\n", i ? 120.0 : 100.0, (double)P.water_kg, (double)most[i]);
        TEST_ASSERT_TRUE(heating_state());
        if (!i) TEST_ASSERT_TRUE(pan_control_low_heat());
    }
    TEST_ASSERT_TRUE(most[0] < 610.0f); /* 1200 before */
    TEST_ASSERT_TRUE(most[1] > 500.0f); /* other limits hold here too */
}

/* Boiling water from a kettle does not show in the reading: the count goes on as if it had not come. The display has to say so. The knob helps a little and
 * for a while: a last puddle looks the same (test_the_knob_at_the_last_puddle), so it is not full power. */
static void test_water_from_a_kettle(void)
{
    pan(RP_CLAD, WATER, 0, 1750.0f);
    P.water_kg = 0.4f;
    high_up();
    start(100.0f, 10);
    for (int s = 0; s < 3000 && P.water_kg > 0.13f; s++) run_s(1.0f);
    P.water_kg += 1.5f;
    int s = 0;
    for (; s < 3000 && strcmp(mock_sm_get_last_display_message(), "LOW HEAT: SEE WATER") != 0; s++) run_s(1.0f);
    const float low = power_mean(60);
    const float was = sm_get_context()->target_temperature;
    click_knob(BUTTON_TEMP_UP);
    run_s(60.0f);
    const float again = power_mean(60);
    printf("1.5 kg from a kettle: %.0f W, said after %d s; turned up from %.0f to %.0f C: %.0f W\n", (double)low, s, (double)was, (double)sm_get_context()->target_temperature, (double)again);
    TEST_ASSERT_TRUE(s < 3000);
    TEST_ASSERT_TRUE(low < 400.0f);
    TEST_ASSERT_TRUE(again > 400.0f);
    TEST_ASSERT_TRUE(again < 610.0f);
    TEST_ASSERT_TRUE(heating_state());
}

/* The count holds a pot at 230 W for an hour. The current sense that dies then has to be noticed: the check used to look from 300 W up. */
static void test_a_dead_current_sense_at_low_heat(void)
{
    static const float LEFT[3] = {0.3f, 0.2f, 0.1f};
    for (int i = 0; i < 3; i++) {
        pan(RP_CLAD, WATER, 0, 1750.0f);
        high_up();
        start(100.0f, 10);
        P.odd = 0.0f;
        for (int s = 0; s < 14000 && heating_state() && P.water_kg > 1.5f * LEFT[i]; s++) run_s(1.0f);
        TEST_ASSERT_TRUE(heating_state());
        const float w = power_mean(60);
        TEST_ASSERT_TRUE(heating_state()); /* a sound one is not stopped */
        s_meter = 0.45f;                   /* nor one that reads what the pan that takes least would draw */
        run_s(120.0f);
        TEST_ASSERT_TRUE(heating_state());
        s_meter = 0.0f;
        int s = 0;
        for (; s < 600 && heating_state(); s++) run_s(1.0f);
        s_meter = 1.0f;
        printf("1.5 kg, %.0f %% left, %.0f W, the current sense dies: %s after %d s\n", (double)(100.0f * LEFT[i]), (double)w, state_machine_get_fault_string(state_machine_get_fault()), s);
        TEST_ASSERT_EQUAL_INT(FAULT_CURRENT_SENSE, state_machine_get_fault());
        TEST_ASSERT_TRUE(s <= 30);
    }
}

/* STOP and START at the boil: no way up shows the pan's gain again. The price: 0.25 kg in a wide pan then hardly boil on, until the knob asks for more. */
static void test_start_again_at_the_boil(void)
{
    pan(RP_CLAD, WATER, 0, 1750.0f);
    swap_in(&THIN_PAN[1], 25.0f);
    P.t_bulk = 25.0f;
    P.water_kg = 0.4f;
    high_up();
    start(100.0f, 10);
    P.odd = 0.0f; /* odd readings can end a cook by themselves: PROBE OPEN */
    for (int s = 0; s < 3000 && P.water_kg > 0.25f; s++) run_s(1.0f);
    mock_sm_press_button(BUTTON_STOP);
    run_s(0.3f);
    mock_sm_release_button(BUTTON_STOP);
    run_s(3.0f);
    rig_start(100.0f);
    float ring = 0.0f;
    int s = 0;
    for (; s < 3000 && heating_state(); s++) { run_s(1.0f); ring = fmaxf(ring, ring_pan_hottest(&P)); }
    TEST_ASSERT_TRUE(heating_state());
    TEST_ASSERT_TRUE(pan_control_low_heat());
    printf("0.4 kg, STOP and START at 0.25 kg: hottest ring %.0f C, %.2f kg left after %d s, %s\n", (double)ring, (double)P.water_kg, s, state_machine_get_fault_string(state_machine_get_fault()));
    TEST_ASSERT_TRUE(ring < 220.0f);
}

/* What is in the pan is not known: no way up was seen, or somebody may have changed it. An independent review found the holes, 2026-12-30: 200 g at 85 C went to 425 C.
 * All at 92.5 C, where water boils in Mexico City; without this limit every one of these groups passes 280 C. */
static void stop_and_start(float target)
{
    mock_sm_press_button(BUTTON_STOP);
    run_s(0.3f);
    mock_sm_release_button(BUTTON_STOP);
    run_s(3.0f);
    rig_start(target);
}
static void test_start_on_a_warm_pan(void)
{
    static const float KG[3] = {0.03f, 0.08f, 0.2f}, FROM[2] = {72.0f, 85.0f};
    int n = 0, dry = 0;
    float hot = 0.0f;
    for (int t = 0; t < 2; t++) for (int k = 0; k < 3; k++) for (int c = 0; c < 2; c++) for (int v = 0; v < 4; v++) {
        pan(RP_CLAD, WATER, v, 1750.0f);
        swap_in(&THIN_PAN[t], FROM[c]);
        P.t_bulk = FROM[c];
        P.water_kg = KG[k];
        P.gain = v & 2 ? 0.97f : 1.0f;
        g_boil = 92.5;
        start(100.0f, 10);
        for (int s = 0; s < 5400 && heating_state(); s++) run_s(1.0f);
        n++;
        dry += P.water_kg <= 0.0f;
        hot = fmaxf(hot, P.peak_ring);
    }
    printf("START on thin pans at 72 and 85 C with 0.03 to 0.2 kg: %d cooks, %d dry, hottest ring %.0f C\n", n, dry, (double)hot);
    TEST_ASSERT_TRUE(dry >= 12);
    TEST_ASSERT_TRUE(hot < 225.0f);
}
/* 200 and 400 g from cold, boiled down to 20 g. how: 1 STOP and START, 2 the same five times, 3 the knob one down and one up, 4 the same every 20 s, 5 up at each LOW HEAT */
static float last_puddle(int how)
{
    float hot = 0.0f;
    for (int g = 0; g < 2; g++) for (int v = 0; v < 4; v++) {
        pan(RP_CLAD, WATER, v, 1750.0f);
        swap_in(&THIN_PAN[0], 25.0f);
        P.t_bulk = 25.0f;
        P.water_kg = 0.2f + 0.2f * (float)g;
        P.gain = 0.97f;
        g_boil = 92.5;
        start(100.0f, 10);
        P.odd = 0.0f;
        for (int s = 0; s < 2400 && P.water_kg > 0.02f; s++) run_s(1.0f);
        TEST_ASSERT_TRUE(heating_state() && P.water_kg > 0.0f && P.water_kg <= 0.02f);
        bool said = false;
        for (int s = 0; s < 1500 && heating_state(); s++) {
            if (how <= 2 && s % 20 == 0 && s < (how == 1 ? 1 : 100)) { stop_and_start(100.0f); P.odd = 0.0f; }
            if ((how == 3 && s == 0) || (how == 4 && s % 20 == 0 && s < 200)) { click_knob(BUTTON_TEMP_DOWN); click_knob(BUTTON_TEMP_UP); }
            const bool now = says("LOW HEAT: SEE WATER");
            if (how == 5 && now && !said) click_knob(BUTTON_TEMP_UP);
            said = now;
            run_s(1.0f);
        }
        hot = fmaxf(hot, P.peak_ring);
    }
    return hot;
}
static void test_start_at_the_last_puddle(void)
{
    const float once = last_puddle(1), five = last_puddle(2);
    printf("20 g left, STOP and START: hottest ring %.0f C; five times: %.0f C\n", (double)once, (double)five);
    TEST_ASSERT_TRUE(once < 220.0f); /* 316 before */
    TEST_ASSERT_TRUE(five < 220.0f);
}
static void test_the_knob_at_the_last_puddle(void)
{
    const float once = last_puddle(3), often = last_puddle(4), asked = last_puddle(5);
    printf("20 g left, the knob down and up: hottest ring %.0f C; ten times: %.0f C; up at each message: %.0f C\n", (double)once, (double)often, (double)asked);
    TEST_ASSERT_TRUE(once < 225.0f); /* 358 before */
    TEST_ASSERT_TRUE(often < 260.0f);
    TEST_ASSERT_TRUE(asked < 260.0f);
}
/* STOP at the boil of a big pot, a thin pan with little hot water in its place, START: nothing shows that */
static void test_another_hot_pan_after_stop(void)
{
    float hot = 0.0f;
    for (int k = 0; k < 3; k++) for (int t = 0; t < 2; t++) {
        pan(RP_CLAD, WATER, k, 1750.0f);
        g_boil = 92.5;
        P.gain = 0.97f;
        start(100.0f, 10);
        P.odd = 0.0f;
        for (int s = 0; s < 2400 && P.t_bulk < 92.0f; s++) run_s(1.0f);
        run_s(60.0f);
        TEST_ASSERT_TRUE(heating_state());
        mock_sm_press_button(BUTTON_STOP);
        run_s(0.3f);
        mock_sm_release_button(BUTTON_STOP);
        swap_in(&THIN_PAN[t], 90.0f);
        P.gain = 0.97f;
        P.t_bulk = 90.0f;
        P.water_kg = 0.03f + 0.05f * (float)k;
        run_s(3.0f);
        rig_start(100.0f);
        P.peak_ring = 0.0f;
        for (int s = 0; s < 3600 && heating_state(); s++) run_s(1.0f);
        hot = fmaxf(hot, P.peak_ring);
    }
    printf("another hot pan after STOP: hottest ring %.0f C\n", (double)hot);
    TEST_ASSERT_TRUE(hot < 225.0f);
}
/* The price, so that nobody is surprised: 3 kg that start at 80 C, or are stopped and started at the boil, simmer. From cold nothing changes. */
static void test_a_warm_big_pot_only_simmers(void)
{
    float w[2];
    for (int i = 0; i < 2; i++) {
        pan(RP_CLAD, WATER, 0, 1750.0f);
        if (i == 0) for (int n = 0; n < RP_N; n++) P.t[n] = 80.0f;
        if (i == 0) P.t_bulk = P.t_bead = P.t_cap = P.t_el = 80.0f;
        P.water_kg = 3.0f;
        P.gain = 0.97f;
        g_boil = 92.5;
        start(100.0f, 10);
        for (int s = 0; s < 2400 && P.t_bulk < 92.0f; s++) run_s(1.0f);
        if (i == 1) { run_s(120.0f); stop_and_start(100.0f); P.odd = 0.0f; }
        run_s(600.0f);
        TEST_ASSERT_TRUE(heating_state());
        TEST_ASSERT_TRUE(pan_control_low_heat()); /* it is said */
        w[i] = power_mean(120);
    }
    printf("3 kg, START at 80 C: %.0f W at the boil; STOP and START at the boil: %.0f W\n", (double)w[0], (double)w[1]);
    TEST_ASSERT_TRUE(w[0] < 300.0f && w[1] < 300.0f);
}

int main(int argc, char **argv)
{
    const char *g = argc > 1 ? argv[1] : "";
    UnityBegin("test_sprung_cooker.c");
    if (strcmp(g, "sensor") == 0) {
        RUN_TEST(test_flat_sensor_is_never_taken_for_c1);
        RUN_TEST(test_far_under_the_bead_is_not_c1);
        RUN_TEST(test_flat_sensor_on_iron_with_oil);
        RUN_TEST(test_c1_is_recognised);
    } else if (strcmp(g, "frozen") == 0) {
        RUN_TEST(test_frozen_and_drifting_readings);
        RUN_TEST(test_frozen_while_boiling_dry);
        RUN_TEST(test_wrong_gain);
    } else if (strcmp(g, "lost") == 0) {
        RUN_TEST(test_lost_contact_by_power);
        RUN_TEST(test_partly_lifted);
    } else if (strcmp(g, "fading") == 0) {
        RUN_TEST(test_contact_fades_in_ten_minutes);
        RUN_TEST(test_the_message_is_about_contact);
        RUN_TEST(test_a_pan_put_back_cooks_on);
        RUN_TEST(test_a_pan_put_back_under_a_lowered_setting_cooks_on);
        RUN_TEST(test_a_setting_raised_after_an_alarm_is_reached);
        RUN_TEST(test_a_thin_pan_gets_to_a_setting_raised_after_an_alarm);
        RUN_TEST(test_an_unreadable_bead_is_not_learned);
        RUN_TEST(test_reading_freezes_in_a_hold);
    } else if (strcmp(g, "hold") == 0) {
        RUN_TEST(test_the_ring_of_a_thin_pan);
        RUN_TEST(test_holds);
    } else if (strcmp(g, "cooking") == 0) {
        RUN_TEST(test_ordinary_cooking_goes_on);
        RUN_TEST(test_water_boils_on);
    } else if (strcmp(g, "swap") == 0) {
        RUN_TEST(test_a_cold_thin_pan_swapped_in);
        RUN_TEST(test_how_deep_a_fall);
        RUN_TEST(test_a_second_swap);
        RUN_TEST(test_a_heavy_pan_gets_there);
        RUN_TEST(test_a_swap_hides_no_fault);
        RUN_TEST(test_cold_food_is_not_another_pan);
    } else if (strcmp(g, "boildry") == 0) {
        RUN_TEST(test_a_thin_pan_boils_dry);
        RUN_TEST(test_a_big_pot_boils_as_before);
        RUN_TEST(test_water_into_a_hot_pan);
        RUN_TEST(test_water_from_a_kettle);
        RUN_TEST(test_start_again_at_the_boil);
        RUN_TEST(test_a_dead_current_sense_at_low_heat);
        g_boil = 100.0;
    } else if (strcmp(g, "unknown") == 0) {
        RUN_TEST(test_start_on_a_warm_pan);
        RUN_TEST(test_start_at_the_last_puddle);
        RUN_TEST(test_the_knob_at_the_last_puddle);
        RUN_TEST(test_another_hot_pan_after_stop);
        RUN_TEST(test_a_warm_big_pot_only_simmers);
    } else if (strcmp(g, "unplug") == 0) {
        RUN_TEST(test_unplug_is_said_and_stays);
        RUN_TEST(test_unplug_is_said_at_power_up);
        RUN_TEST(test_bus_fault_does_not_rename_a_stuck_stage);
    } else {
        printf("sensor, frozen, lost, fading, hold, cooking, swap, boildry, unknown or unplug?\n");
        return 2;
    }
    return UnityEnd();
}
