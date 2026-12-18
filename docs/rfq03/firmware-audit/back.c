/* Run the R8 UI task with the existing emulated expander, sensors and clock. */
#include "transport.inc"

/* Queue one step in each direction through TMAG register reads.
 * Shift 45 degrees to approximately 22 or 68 degrees at similar magnitude. */
static int direction;
static void turn(unsigned t)
{
    if (t != 320) return;
    m.x = direction > 0 ? 10700 : 4300;
    m.y = direction > 0 ? 4300 : 10700;
    bus.buttons = 0xfeu; /* Leave a valid Start waiting for the same consumer. */
}

static void check_age(uint64_t age)
{
    unsigned starts = 0, stops = 0, temps = 0, linked = 0;
    for (direction = -1; direction <= 1; direction += 2) {
        for (unsigned phase = 0; phase < 5; ++phase) {
            setup(0);
            run_task(350 + phase, turn);
            platform_ui_diag_t d;
            assert(platform_ui_diag(&d) && d.enc_steps == direction && d.knob == KNOB_PRESENT);
            assert(d.set_age_ms >= 1 && d.set_age_ms <= 5);
            clock_ms += age - d.set_age_ms;
            linked += platform_ui_diag(&d);
            bool fresh = age < 100;
            assert(d.set_age_ms == (age > UINT32_MAX ? UINT32_MAX : age));
            assert(d.knob == (fresh ? KNOB_PRESENT : KNOB_ABSENT));
            assert(platform_ui_knob_state(NULL) == d.knob);
            assert(d.enc_steps == (fresh ? direction : 0));
            starts += button_is_pressed(BUTTON_START);
            assert(!button_is_pressed(BUTTON_START));
            /* Preserve IDLE push-button read order when Start was refused. */
            bool up = button_is_pressed(BUTTON_TEMP_UP);
            bool down = button_is_pressed(BUTTON_TEMP_DOWN);
            assert(direction > 0 ? !down : !up);
            temps += up || down;
            assert(!button_is_pressed(BUTTON_TEMP_UP) && !button_is_pressed(BUTTON_TEMP_DOWN));
            stops += button_is_pressed(BUTTON_STOP);
        }
    }
    assert(starts == (age < 100 ? 10u : 0u));
    assert(stops == (age < 100 ? 0u : 10u));
    printf("Hall age %llu ms, 10 trials: link %u, Start %u, Stop %u, accepted steps %u\n",
           (unsigned long long)age, linked, starts, stops, temps);
}

static void check_fascia(void)
{
    setup(0);
    run_task(1100, NULL);
    uint64_t sample = s_ui.fascia.last_good_ms;
    assert(s_ui.fascia.n_ok && sample < clock_ms && clock_ms - sample < 3500);
    const uint64_t ages[] = {3499, 3500, 1ULL << 32};
    for (unsigned i = 0; i < 3; ++i) {
        clock_ms = sample + ages[i];
        platform_ui_diag_t d;
        assert(!platform_ui_diag(&d) && !d.raw_ok && !d.tmag_ready && d.fascia_have);
        float temp;
        bool valid = platform_ui_fascia_temperature(&temp);
        assert(valid == (i == 0) && valid == d.fascia_valid);
        assert(valid ? temp == 25 && d.fascia_c == 25 : isnan(temp) && isnan(d.fascia_c));
        assert(platform_ui_fascia_derate_temp_c() == (valid ? 25 : TMP122_FAILSAFE_HOT_C));
    }
    puts("Fascia API and diagnostics agree at 3499, 3500 and 4294967296 ms.");
}


enum { CUT = 360, RELEASE = 15 };
static unsigned low_polls, misses, asserted, valid, first_clear;
static uint64_t gap_ms;
static bool intermittent;

static void probe(unsigned t)
{
    if (t == CUT - low_polls) bus.buttons = 0xfbu; /* GP2 active low */
    if (t == CUT) {
        assert(button_is_pressed(BUTTON_BACK) == (low_polls >= 15));
        bus.buttons = 0xffu;
        clock_ms += gap_ms;
        assert(!platform_ui_present() && !button_is_pressed(BUTTON_BACK));
        return;
    }
    if (t < CUT) return;
    unsigned n = t - CUT;
    platform_ui_diag_t d;
    assert(platform_ui_diag(&d));
    if (bus.fail_input) {
        assert(!d.raw_ok);
        ++misses;
    } else {
        assert(d.raw_ok && (d.raw_inputs & 4u));
        ++valid;
    }
    assert(!button_is_pressed(BUTTON_START));
    if (n == 1) assert(button_is_pressed(BUTTON_STOP));
    if (button_is_pressed(BUTTON_BACK)) ++asserted;
    else if (!first_clear) first_clear = n;
    /* Break every release run after 14 good reads, then allow one full run. */
    bus.fail_input = intermittent && n < 1500 && (n + 1) % RELEASE == 0;
}

static void trial(unsigned lows, uint64_t gap, bool faults)
{
    setup(0);
    gap_ms = gap;
    low_polls = lows;
    intermittent = faults;
    misses = asserted = valid = first_clear = 0;
    run_task(CUT + (faults ? 1515 : 15) + 1, probe);
    printf("%u prior lows, %llu ms pause, %u good highs, %u misses: Back true %u, first false poll %u\n",
           lows, (unsigned long long)gap, valid, misses, asserted, first_clear);
    assert(valid + misses == (faults ? 1515u : 15u));
    assert(misses == (faults ? 100u : 0u));
    assert(first_clear && first_clear == asserted + 1);
}

/* Keep holding across the outage, release, and press again. A driver that
 * simply ignores all Back events must fail the last check. */
static unsigned held_samples;
static void hold(unsigned t)
{
    if (t == CUT - 15) bus.buttons = 0xfbu;
    if (t == CUT) {
        assert(button_is_pressed(BUTTON_BACK));
        clock_ms += 101;
        assert(!button_is_pressed(BUTTON_BACK));
    }
    if (t <= CUT) return;
    unsigned n = t - CUT;
    if (n <= 30 && button_is_pressed(BUTTON_BACK)) ++held_samples;
    if (n == 30) bus.buttons = 0xffu;
    if (n == 45) bus.buttons = 0xfbu;
    if (n >= 45) assert(button_is_pressed(BUTTON_BACK) == (n == 60));
}

/* Let the producer run first after the same stall. Advance to one
 * millisecond before resumption. The task harness adds the last tick. */
static unsigned cut_at;
static uint64_t resume_age;
static unsigned consumed, seated, starts_again;
static void resume(unsigned tick)
{
    turn(tick);
    if (tick == cut_at) {
        platform_ui_diag_t d;
        assert(platform_ui_diag(&d) && d.enc_steps == direction);
        clock_ms += resume_age - 1 - d.set_age_ms;
    }
    if (tick <= cut_at) return;
    platform_ui_diag_t d;
    bool good = platform_ui_diag(&d);
    if (tick == cut_at + 1) seated += good && d.knob == KNOB_PRESENT;
    if (button_is_pressed(BUTTON_START)) ++starts_again;
    if (button_is_pressed(BUTTON_TEMP_UP)) { assert(direction > 0); ++consumed; }
    if (button_is_pressed(BUTTON_TEMP_DOWN)) { assert(direction < 0); ++consumed; }
}
static void recovery(void)
{
    const uint64_t ages[] = {99,100,101,102,103,104,105,1ULL<<32};
    for (unsigned i=0;i<8;i++) {
        resume_age = ages[i];
        consumed = seated = starts_again = 0;
        for (direction=-1; direction<=1; direction+=2) {
            for (cut_at=349;cut_at<=353;cut_at++) {
                setup(0);
                run_task(cut_at+41, resume);
            }
        }
        unsigned expected = resume_age < 100 ? 10u : 0u;
        assert(seated == expected && consumed == expected && starts_again == expected);
        printf("Resumed at Hall age %llu, 10 trials: seated %u, steps %u, Start %u\n", (unsigned long long)resume_age, seated, consumed, starts_again);
    }
}

int main(void)
{
    assert(transport_suite() == 0);
    recovery();
    check_age(99);
    check_age(100);
    check_age(101);
    check_age(102);
    check_age(103);
    check_age(104);
    check_age(105);
    check_age(1ULL << 32);
    check_fascia();
    trial(0, 101, false);
    trial(14, 101, false);
    trial(15, 101, false);
    trial(15, 1ULL << 32, false);
    trial(14, 101, true);
    trial(15, 101, true);
    setup(0);
    run_task(CUT + 61, hold);
    printf("Held over gap: %u/30 asserted. New press accepted on poll 15.\n", held_samples);
    return 0;
}
