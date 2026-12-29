/* Magnetic knob (UI board U24, U25): angle steps with hysteresis, removal, re-acceptance, push.
 * Field sets are synthesised as a seated magnet of |B| = 55.7 mT (U25, 20 C) at a given angle. */
#include "knob.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

#define PI_F 3.14159265f
#define SEATED_MT 55.7f
#define DT 5u

static knob_t k;
static knob_out_t o;
static uint32_t now;

/* A set whose in-plane field points at `deg` (atan2(y, x)), with |B| = b (z carries the rest). */
static void feed(float deg, float b, bool valid)
{
    float r = deg * PI_F / 180.0f;
    float xy = 0.8f * b, z = 0.6f * b;
    now += DT;
    knob_update(&k, now, valid, xy * cosf(r), xy * sinf(r), z, &o);
}

/* Seat the knob at `deg` and run until it is PRESENT. */
static void seat(float deg)
{
    now = 0;
    knob_init(&k, now);
    for (unsigned i = 0; i < KNOB_ACQUIRE_MS / DT + 2u; i++) feed(deg, SEATED_MT, true);
    assert(k.state == KNOB_PRESENT);
}

/* Turn from a to b in small increments; return the summed steps. */
static int turn(float a, float b, float inc)
{
    int steps = 0;
    float d = b > a ? inc : -inc;
    for (float x = a; (d > 0) ? (x <= b + 1e-3f) : (x >= b - 1e-3f); x += d) {
        feed(x, SEATED_MT, true);
        steps += o.steps;
    }
    return steps;
}

static void test_acquires_after_200_ms_of_stable_valid_sets(void)
{
    now = 0;
    knob_init(&k, now);
    assert(k.state == KNOB_ABSENT);
    unsigned n = 0;
    while (k.state != KNOB_PRESENT && n < 1000u) {
        feed(30.0f, SEATED_MT, true);
        n++;
        assert(o.steps == 0);
    }
    printf("  present after %u sets (%u ms)\n", n, n * DT);
    assert(n * DT >= KNOB_ACQUIRE_MS && n * DT <= KNOB_ACQUIRE_MS + 2u * DT);
}

static void test_acquisition_restarts_on_an_invalid_set_or_unstable_field(void)
{
    now = 0;
    knob_init(&k, now);
    for (unsigned i = 0; i < 30u; i++) feed(0.0f, SEATED_MT, true); /* 150 ms */
    feed(0.0f, SEATED_MT, false);                                    /* one bad set */
    unsigned n = 0;
    while (k.state != KNOB_PRESENT) { feed(0.0f, SEATED_MT, true); n++; }
    assert(n * DT >= KNOB_ACQUIRE_MS); /* the full 200 ms again */
    /* a field that wanders by more than KNOB_ACQ_STABLE_FRAC restarts the window */
    now = 0;
    knob_init(&k, now);
    for (unsigned i = 0; i < 30u; i++) feed(0.0f, SEATED_MT, true);
    feed(0.0f, SEATED_MT * 1.10f, true);
    n = 0;
    while (k.state != KNOB_PRESENT) { feed(0.0f, SEATED_MT * 1.10f, true); n++; }
    assert(n * DT >= KNOB_ACQUIRE_MS - DT);
}

static void test_one_step_per_15_degrees_clockwise_is_temp_up(void)
{
    seat(0.0f);
    /* clockwise seen from the front = decreasing atan2 (KNOB_CW_SIGN) */
    int s = turn(0.0f, -(KNOB_STEP_DEG * 4.0f + KNOB_HYST_DEG + 0.5f), 0.5f);
    assert(s == (KNOB_CW_SIGN < 0 ? 4 : -4));
    /* back: the reverse thresholds sit a hysteresis beyond the old reference (ref + step + hyst) */
    s = turn(-(KNOB_STEP_DEG * 4.0f + KNOB_HYST_DEG + 0.5f), KNOB_HYST_DEG + 0.5f, 0.5f);
    assert(s == (KNOB_CW_SIGN < 0 ? -4 : 4));
}

static void test_no_step_until_step_plus_hysteresis(void)
{
    seat(0.0f);
    int s = turn(0.0f, KNOB_STEP_DEG + KNOB_HYST_DEG - 0.2f, 0.1f);
    assert(s == 0);
    feed(KNOB_STEP_DEG + KNOB_HYST_DEG + 0.05f, SEATED_MT, true);
    assert(o.steps == KNOB_CW_SIGN); /* counter-clockwise: TEMP_DOWN */
}

static void test_jitter_at_a_threshold_does_not_chatter(void)
{
    seat(0.0f);
    float th = KNOB_STEP_DEG + KNOB_HYST_DEG;
    feed(th + 0.1f, SEATED_MT, true);
    int s = o.steps;
    assert(s == KNOB_CW_SIGN);
    /* +/-0.69 degree p-p (U24 worst case) around the threshold for 2 s */
    for (unsigned i = 0; i < 400u; i++) {
        feed(th + ((i & 1u) ? 0.345f : -0.345f), SEATED_MT, true);
        s += o.steps;
    }
    assert(s == KNOB_CW_SIGN);
}

static void test_wraps_through_180_degrees(void)
{
    seat(170.0f);
    int s = turn(170.0f, 170.0f + 2.0f * KNOB_STEP_DEG + KNOB_HYST_DEG + 0.5f, 0.5f); /* through +/-180 */
    assert(s == 2 * KNOB_CW_SIGN);
    /* a full revolution is 24 steps */
    seat(0.0f);
    s = turn(0.0f, 360.0f + KNOB_HYST_DEG + 0.5f, 0.5f);
    assert(s == 24 * KNOB_CW_SIGN);
}

static void test_fast_turn_counts_every_step(void)
{
    seat(0.0f);
    /* 2 rev/s at 200 Hz = 3.6 degrees per set */
    int s = turn(0.0f, 720.0f + KNOB_HYST_DEG + 3.6f, 3.6f);
    assert(s == 48 * KNOB_CW_SIGN);
}

static void test_a_turn_between_two_sets_gives_every_step(void)
{
    /* sets missed (inhibited) while turning: the next valid one carries two steps */
    seat(0.0f);
    feed(2.0f * KNOB_STEP_DEG + KNOB_HYST_DEG + 0.5f, SEATED_MT, true);
    assert(o.steps == 2 * KNOB_CW_SIGN);
    feed(-(KNOB_STEP_DEG + KNOB_HYST_DEG + 1.0f), SEATED_MT, true); /* 48 degrees back */
    assert(o.steps == -3 * KNOB_CW_SIGN);
}

static void test_wraps_through_minus_180_degrees(void)
{
    seat(-170.0f);
    int s = turn(-170.0f, -170.0f - (2.0f * KNOB_STEP_DEG + KNOB_HYST_DEG + 0.5f), 0.5f);
    assert(s == -2 * KNOB_CW_SIGN && k.n_rereference == 0u);
}

static void test_an_implausible_jump_re_references_without_steps(void)
{
    seat(0.0f);
    feed(KNOB_MAX_JUMP_DEG + 20.0f, SEATED_MT, true);
    assert(o.steps == 0 && k.n_rereference == 1u);
    feed(KNOB_MAX_JUMP_DEG + 20.0f + 1.0f, SEATED_MT, true);
    assert(o.steps == 0);
}

/* SPEC (owned controls) line 50: any invalid sample latches the inhibit at that sample. */
static void test_an_invalid_set_is_absent_at_once(void)
{
    seat(0.0f);
    feed(90.0f, SEATED_MT, false);
    assert(k.state == KNOB_ABSENT && o.state_changed && o.steps == 0);
    /* back: 200 ms of valid data before any step, and the reference is taken fresh (no burst) */
    int s = 0;
    for (unsigned i = 0; i < KNOB_ACQUIRE_MS / DT - 1u; i++) {
        feed(90.0f, SEATED_MT, true);
        s += o.steps;
        assert(k.state != KNOB_PRESENT);
    }
    for (unsigned i = 0; i < 3u; i++) { feed(90.0f, SEATED_MT, true); s += o.steps; }
    assert(k.state == KNOB_PRESENT && s == 0);
}

/* SPEC line 50: missing samples latch the inhibit by 100 ms (a stalled poll is not a seated knob). */
static void test_100_ms_without_a_sample_is_absent(void)
{
    seat(0.0f);
    now += KNOB_LOST_MS - 2u * DT; /* the next feed lands 5 ms short of the limit */
    feed(0.0f, SEATED_MT, true);
    assert(k.state == KNOB_PRESENT);
    seat(0.0f);
    now += KNOB_LOST_MS - DT; /* the next feed lands exactly on the limit */
    feed(60.0f, SEATED_MT, true);
    assert(k.state != KNOB_PRESENT && o.state_changed && o.steps == 0);
    /* and a stall inside an acquisition starts the 200 ms over */
    now = 0;
    knob_init(&k, now);
    for (unsigned i = 0; i < 30u; i++) feed(0.0f, SEATED_MT, true); /* 150 ms */
    now += KNOB_LOST_MS;
    unsigned n = 0;
    while (k.state != KNOB_PRESENT) { feed(0.0f, SEATED_MT, true); n++; }
    assert(n * DT >= KNOB_ACQUIRE_MS);
}

/* ---- heating interlock (SPEC lines 50-52, DECISIONS U23 "Inhibit") */
static knob_gate_t g;

/* The knob on, nothing pressed, until `to`: a START counts after KNOB_RELEASE_MS of it. */
static void gate_free(uint32_t from, uint32_t to)
{
    for (uint32_t t = from; t <= to; t += 5u) knob_gate_sample(&g, t, true, false, false);
}
/* As from 10 s after the switch-on (test_gate_the_first_start). */
static void gate_on(void)
{
    knob_gate_init(&g, 0);
    g.first = true;
}
/* START goes down at t and is asked for at once. */
static bool gate_press(uint32_t t)
{
    knob_gate_sample(&g, t, true, true, false);
    return knob_gate_take_start(&g, t, true);
}

static void test_gate_boot_inhibits_until_seated_and_released(void)
{
    knob_gate_init(&g, 0);
    assert(!knob_gate_start_permitted(&g, 0));
    assert(knob_gate_take_stop(&g, 0)); /* no knob: STOP reads pressed */
    assert(!gate_press(5));             /* START, or anything, held through the acquisition */
    assert(!knob_gate_take_stop(&g, 5)); /* boot latches no STOP of its own */
    gate_free(10, 10 + KNOB_RELEASE_MS - 5u);
    assert(!gate_press(10 + KNOB_RELEASE_MS)); /* let go, but not for long enough */
    gate_free(400, 400 + KNOB_RELEASE_MS);
    assert(!gate_press(405 + KNOB_RELEASE_MS) && g.unused); /* the one before did nothing */
    gate_free(410 + KNOB_RELEASE_MS, 1000 + KNOB_RELEASE_MS);
    knob_gate_reuse(&g);
    assert(gate_press(1005 + KNOB_RELEASE_MS));
}

/* A START that nobody takes, or without the knob, blocks the next ones, for good; knob_gate_reuse() ends it, but not while START is down.
 * One held since the switch-on does not count. */
static void test_gate_an_unused_start(void)
{
    for (unsigned c = 0; c < 3u; c++) {
        gate_on();
        gate_free(5, 505);
        if (c == 0u) assert(gate_press(510)); /* that one was used */
        if (c == 1u) knob_gate_sample(&g, 510, true, true, false);
        if (c == 2u) knob_gate_sample(&g, 510, false, true, false);
        gate_free(515, 1000);
        assert(g.unused == (c != 0u) && gate_press(1005) == (c == 0u));
        gate_free(1010, 200000u);
        assert(gate_press(200005u) == (c == 0u));
        knob_gate_reuse(&g);
        assert(g.unused == (c != 0u));
        gate_free(200010u, 200005u + KNOB_WET_QUIET_MS); /* that was the third for nothing */
        knob_gate_reuse(&g);
        assert(!g.unused && gate_press(200010u + KNOB_WET_QUIET_MS));
    }
    knob_gate_init(&g, 0);
    knob_gate_sample(&g, 5, false, false, false);
    for (uint32_t t = 10; t < 5000u; t += 5u) knob_gate_sample(&g, t, t > 200u, true, false);
    gate_free(5000u, 4990u + KNOB_FIRST_MS);
    assert(!g.unused && !g.first);
    gate_free(4995u + KNOB_FIRST_MS, 4995u + KNOB_FIRST_MS);
    assert(!g.unused && gate_press(5000u + KNOB_FIRST_MS));
}

/* Up for KNOB_FIRST_MS on end after the switch-on, or a click, before the first one counts. */
static void test_gate_the_first_start(void)
{
    knob_gate_init(&g, 0);
    gate_free(5, KNOB_FIRST_MS - 10u);
    assert(!gate_press(KNOB_FIRST_MS - 5u) && g.unused);
    gate_free(KNOB_FIRST_MS, KNOB_FIRST_MS + 1000u);
    assert(!g.first);
    knob_gate_reuse(&g);
    assert(gate_press(KNOB_FIRST_MS + 1005u));
    knob_gate_init(&g, 0);
    gate_free(5, KNOB_FIRST_MS);
    assert(gate_press(KNOB_FIRST_MS + 5u));
}

/* Two for nothing: the click counts at once. Three: only after KNOB_WET_QUIET_MS without another; one more starts that again. */
static void test_gate_a_wet_start(void)
{
    for (unsigned n = 2; n <= 4u; n++) {
        gate_on();
        uint32_t t = 0;
        for (unsigned k = 0; k < n; k++, t += 1000u) {
            gate_free(t + 5u, t + 995u);
            knob_gate_sample(&g, t + 1000u, true, true, false);
        }
        gate_free(t + 5u, t + 995u);
        assert(knob_gate_wet(&g) == (n > 2u));
        knob_gate_reuse(&g);
        assert(g.unused == (n > 2u));
        if (n == 2u) continue;
        gate_free(t + 1000u, t + KNOB_WET_QUIET_MS - 5u);
        assert(knob_gate_wet(&g));
        knob_gate_reuse(&g);
        assert(g.unused);
        gate_free(t + KNOB_WET_QUIET_MS, t + KNOB_WET_QUIET_MS);
        assert(!knob_gate_wet(&g) && g.unused); /* and the click is still asked for */
        knob_gate_reuse(&g);
        assert(!g.unused && gate_press(t + KNOB_WET_QUIET_MS + 5u));
    }
}

/* One press, one start; held on, it starts nothing more, however often it is asked for. */
static void test_gate_a_press_counts_once(void)
{
    gate_on();
    gate_free(5, 505);
    assert(gate_press(510));
    for (uint32_t t = 515; t < 200000u; t += 5u) assert(!gate_press(t));
    gate_free(200000u, 200000u + KNOB_RELEASE_MS);
    assert(gate_press(200005u + KNOB_RELEASE_MS));
}

/* It goes down while nobody asks for START (cooking, cooling down) and stays down: too old when somebody does. */
static void test_gate_an_old_press_does_not_count(void)
{
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 510, true, true, false);
    assert(knob_gate_start_permitted(&g, 510 + KNOB_LOST_MS - 1u));
    for (uint32_t t = 515; t <= 510 + KNOB_PRESS_MS; t += 5u) {
        knob_gate_sample(&g, t, true, true, false);
        assert(knob_gate_start_permitted(&g, t));
    }
    knob_gate_sample(&g, 515 + KNOB_PRESS_MS, true, true, false);
    assert(!knob_gate_take_start(&g, 515 + KNOB_PRESS_MS, true));
}

/* A wet contact that comes and goes faster than KNOB_RELEASE_MS never starts anything after its first press. */
static void test_gate_a_flickering_contact(void)
{
    gate_on();
    gate_free(5, 505);
    unsigned n = 0;
    for (uint32_t t = 510; t < 60000u; t += 5u) {
        bool on = t / 50u % 6u == 0u; /* down 50 ms, up 250 */
        knob_gate_sample(&g, t, true, on, false);
        n += knob_gate_take_start(&g, t, on);
    }
    assert(n == 1u);
}

/* STOP, BACK or the pushed knob held: START does nothing, and neither does a START that was down before they came up. */
static void test_gate_other_controls_block_start(void)
{
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 510, true, false, true);
    knob_gate_sample(&g, 515, true, true, true);
    assert(!knob_gate_take_start(&g, 515, true));
    knob_gate_sample(&g, 520, true, true, false);
    assert(!knob_gate_take_start(&g, 520, true));
    gate_free(525, 525 + KNOB_RELEASE_MS);
    knob_gate_reuse(&g); /* each step by its own rule, not by the last START's */
    knob_gate_sample(&g, 900, true, true, false);
    knob_gate_sample(&g, 905, true, true, true); /* STOP right after START, before anyone asked: no start */
    assert(!knob_gate_take_start(&g, 905, true));
    gate_free(910, 910 + KNOB_RELEASE_MS);
    knob_gate_reuse(&g);
    knob_gate_sample(&g, 1300, true, true, true); /* both in one sample */
    assert(!knob_gate_take_start(&g, 1300, true));
}

static void test_gate_one_unseated_sample_latches_stop_until_taken(void)
{
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 510, false, false, false); /* one invalid / lifted sample */
    /* seated again (a control held) before the control task looked */
    knob_gate_sample(&g, 515, true, true, false);
    assert(knob_gate_take_stop(&g, 515));  /* the STOP is not lost */
    assert(!knob_gate_take_stop(&g, 516)); /* delivered once */
    /* never resumes by itself: only after a release seen while seated */
    assert(!knob_gate_start_permitted(&g, 516));
    gate_free(520, 520 + KNOB_RELEASE_MS);
    knob_gate_reuse(&g); /* that START did nothing */
    assert(gate_press(525 + KNOB_RELEASE_MS));
}

static void test_gate_stop_reads_pressed_while_unseated(void)
{
    gate_on();
    gate_free(5, 505);
    for (uint32_t t = 510; t < 1200; t += 5) {
        knob_gate_sample(&g, t, false, t > 900, false);
        assert(knob_gate_take_stop(&g, t));
        assert(!knob_gate_take_start(&g, t, t > 900));
    }
}

static void test_gate_missing_samples_inhibit_by_100_ms(void)
{
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 510, true, true, false);
    assert(knob_gate_start_permitted(&g, 510 + KNOB_LOST_MS - 1u));
    assert(!knob_gate_take_stop(&g, 510 + KNOB_LOST_MS - 1u));
    assert(knob_gate_take_stop(&g, 510 + KNOB_LOST_MS)); /* no sample for 100 ms */
    assert(!knob_gate_start_permitted(&g, 510 + KNOB_LOST_MS));
    /* a stall that ends before anyone looked still latches the STOP */
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 505 + KNOB_LOST_MS, true, false, false);
    assert(knob_gate_take_stop(&g, 506 + KNOB_LOST_MS) && knob_gate_take_stop(&g, 507 + KNOB_LOST_MS)); /* that sample does not seat it */
    knob_gate_sample(&g, 510 + KNOB_LOST_MS, true, false, false);
    assert(!gate_press(515 + KNOB_LOST_MS)); /* and the release starts over */
}

static void test_gate_explicit_start_clears_a_stop_latched_while_idle(void)
{
    /* Lifted and replaced while idle (nothing reads STOP there): the explicit Start that follows must
     * not be cancelled by the old latch. */
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 510, false, false, false);
    knob_gate_sample(&g, 515, true, true, false);    /* re-seated with Start already held */
    assert(!knob_gate_take_start(&g, 515, true));    /* refused, latch kept */
    gate_free(520, 520 + KNOB_RELEASE_MS);
    assert(!knob_gate_take_start(&g, 825, false));   /* not pressed */
    knob_gate_reuse(&g);                             /* that START did nothing */
    assert(gate_press(825));                         /* the deliberate press */
    assert(!knob_gate_take_stop(&g, 826));
}

static void test_gate_refused_start_keeps_the_latch(void)
{
    gate_on();
    gate_free(5, 505);
    knob_gate_sample(&g, 510, false, true, false);
    assert(!knob_gate_take_start(&g, 510, true));
    gate_free(515, 515);
    assert(knob_gate_take_stop(&g, 515));
}

static void test_lifting_the_knob_is_absent_at_once(void)
{
    seat(0.0f);
    feed(0.0f, KNOB_REMOVAL_MT + 0.5f, true);
    assert(k.state == KNOB_PRESENT);
    feed(0.0f, KNOB_REMOVAL_MT - 0.1f, true);
    assert(k.state == KNOB_ABSENT && o.state_changed && o.steps == 0);
    /* a weak field (no knob) never acquires */
    for (unsigned i = 0; i < 200u; i++) {
        feed(0.0f, 6.4f, true); /* 15 mm away: U25 */
        assert(k.state == KNOB_ABSENT);
    }
}

static void test_push_is_an_8_percent_rise_over_the_slow_baseline(void)
{
    seat(0.0f);
    feed(0.0f, SEATED_MT * 1.07f, true);
    assert(!o.pushed);
    feed(0.0f, SEATED_MT * 1.153f, true); /* 0.5 mm push: +15.3 % (U25) */
    assert(o.pushed && o.push_edge && k.n_pushes == 1u);
    feed(0.0f, SEATED_MT * 1.153f, true);
    assert(o.pushed && !o.push_edge);
    feed(0.0f, SEATED_MT * 1.05f, true); /* above the release level: still pushed */
    assert(o.pushed);
    feed(0.0f, SEATED_MT * 1.01f, true);
    assert(!o.pushed);
}

static void test_slow_drift_is_tracked_not_a_push(void)
{
    seat(0.0f);
    /* temperature and gap drift: +10 % over 60 s (time constant 10 s) */
    float b = SEATED_MT;
    for (unsigned i = 0; i < 12000u; i++) {
        b = SEATED_MT * (1.0f + 0.10f * (float)i / 12000.0f);
        feed(0.0f, b, true);
        assert(!o.pushed);
    }
    /* and a push on top of the drifted field is still seen */
    feed(0.0f, b * 1.12f, true);
    assert(o.pushed);
}

static void test_baseline_is_frozen_while_pushed(void)
{
    seat(0.0f);
    float base = k.baseline_mt;
    for (unsigned i = 0; i < 2000u; i++) feed(0.0f, SEATED_MT * 1.15f, true); /* held for 10 s */
    assert(o.pushed);
    assert(fabsf(k.baseline_mt - base) < 1e-3f);
}

int main(void)
{
    test_acquires_after_200_ms_of_stable_valid_sets();
    test_acquisition_restarts_on_an_invalid_set_or_unstable_field();
    test_one_step_per_15_degrees_clockwise_is_temp_up();
    test_no_step_until_step_plus_hysteresis();
    test_jitter_at_a_threshold_does_not_chatter();
    test_wraps_through_180_degrees();
    test_fast_turn_counts_every_step();
    test_a_turn_between_two_sets_gives_every_step();
    test_wraps_through_minus_180_degrees();
    test_an_implausible_jump_re_references_without_steps();
    test_an_invalid_set_is_absent_at_once();
    test_100_ms_without_a_sample_is_absent();
    test_lifting_the_knob_is_absent_at_once();
    test_push_is_an_8_percent_rise_over_the_slow_baseline();
    test_slow_drift_is_tracked_not_a_push();
    test_baseline_is_frozen_while_pushed();
    test_gate_boot_inhibits_until_seated_and_released();
    test_gate_an_unused_start();
    test_gate_the_first_start();
    test_gate_a_wet_start();
    test_gate_a_press_counts_once();
    test_gate_an_old_press_does_not_count();
    test_gate_a_flickering_contact();
    test_gate_other_controls_block_start();
    test_gate_one_unseated_sample_latches_stop_until_taken();
    test_gate_stop_reads_pressed_while_unseated();
    test_gate_missing_samples_inhibit_by_100_ms();
    test_gate_explicit_start_clears_a_stop_latched_while_idle();
    test_gate_refused_start_keeps_the_latch();
    printf("knob: all tests passed\n");
    return 0;
}
