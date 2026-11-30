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

static void gate_seat(uint32_t t)
{
    knob_gate_sample(&g, t, true, true);
}

static void test_gate_boot_inhibits_until_seated_and_released(void)
{
    knob_gate_init(&g, 0);
    assert(!knob_gate_start_permitted(&g, 0));
    assert(knob_gate_take_stop(&g, 0)); /* no knob: STOP reads pressed */
    /* seated, but Start (or any control) held through the acquisition: not armed */
    knob_gate_sample(&g, 5, true, false);
    assert(!knob_gate_start_permitted(&g, 5));
    assert(!knob_gate_take_stop(&g, 5)); /* boot latches no STOP of its own */
    knob_gate_sample(&g, 10, true, true); /* released while seated */
    assert(knob_gate_start_permitted(&g, 10));
    knob_gate_sample(&g, 15, true, false); /* the Start press itself does not disarm */
    assert(knob_gate_start_permitted(&g, 15));
}

static void test_gate_one_unseated_sample_latches_stop_until_taken(void)
{
    knob_gate_init(&g, 0);
    gate_seat(5);
    knob_gate_sample(&g, 10, false, true); /* one invalid / lifted sample */
    /* seated again (a control held) before the control task looked */
    knob_gate_sample(&g, 15, true, false);
    assert(knob_gate_take_stop(&g, 15));  /* the STOP is not lost */
    assert(!knob_gate_take_stop(&g, 16)); /* delivered once */
    /* never resumes by itself: re-armed only by a release seen while seated after the inhibit */
    assert(!knob_gate_start_permitted(&g, 16));
    gate_seat(20);
    assert(knob_gate_start_permitted(&g, 20));
}

static void test_gate_stop_reads_pressed_while_unseated(void)
{
    knob_gate_init(&g, 0);
    gate_seat(5);
    knob_gate_sample(&g, 10, false, true);
    for (uint32_t t = 10; t < 200; t += 5) {
        knob_gate_sample(&g, t, false, true);
        assert(knob_gate_take_stop(&g, t));
        assert(!knob_gate_start_permitted(&g, t));
    }
}

static void test_gate_missing_samples_inhibit_by_100_ms(void)
{
    knob_gate_init(&g, 0);
    gate_seat(5);
    assert(knob_gate_start_permitted(&g, 5 + KNOB_LOST_MS - 1u));
    assert(!knob_gate_take_stop(&g, 5 + KNOB_LOST_MS - 1u));
    assert(knob_gate_take_stop(&g, 5 + KNOB_LOST_MS)); /* no sample for 100 ms */
    assert(!knob_gate_start_permitted(&g, 5 + KNOB_LOST_MS));
    /* a stall that ends before anyone looked still latches the STOP */
    knob_gate_init(&g, 0);
    gate_seat(5);
    gate_seat(5 + KNOB_LOST_MS);
    assert(knob_gate_take_stop(&g, 6 + KNOB_LOST_MS));
    assert(!knob_gate_start_permitted(&g, 6 + KNOB_LOST_MS)); /* and disarms */
}

static void test_gate_explicit_start_clears_a_stop_latched_while_idle(void)
{
    /* Lifted and replaced while idle (nothing reads STOP there): the explicit Start that follows must
     * not be cancelled by the old latch. */
    knob_gate_init(&g, 0);
    gate_seat(5);
    knob_gate_sample(&g, 10, false, true);
    knob_gate_sample(&g, 15, true, false);       /* re-seated with Start already held */
    assert(!knob_gate_take_start(&g, 15, true)); /* not re-armed yet: refused, latch kept */
    gate_seat(20);                               /* released while seated: armed */
    assert(!knob_gate_take_start(&g, 20, false)); /* not pressed */
    knob_gate_sample(&g, 25, true, false);       /* the deliberate press */
    assert(knob_gate_take_start(&g, 25, true));
    assert(!knob_gate_take_stop(&g, 26));
}

static void test_gate_refused_start_keeps_the_latch(void)
{
    knob_gate_init(&g, 0);
    gate_seat(5);
    knob_gate_sample(&g, 10, false, true);
    assert(!knob_gate_take_start(&g, 10, true));
    gate_seat(15);
    assert(knob_gate_take_stop(&g, 15));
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
    test_gate_one_unseated_sample_latches_stop_until_taken();
    test_gate_stop_reads_pressed_while_unseated();
    test_gate_missing_samples_inhibit_by_100_ms();
    test_gate_explicit_start_clears_a_stop_latched_while_idle();
    test_gate_refused_start_keeps_the_latch();
    printf("knob: all tests passed\n");
    return 0;
}
