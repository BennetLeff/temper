/* The sprung sensor's range, on the ring pan (sprung_cooker_rig.h). One group a run.
 * stuck: a power stage that stays on, a coil reading that shows what was asked for, and contact that comes and goes. The stop is off_check.c's and
 * wall_current.c's own code; the wall and bus figures it is given are a table worked out from the watts (off_check.h), nothing measured. */
#include "sprung_cooker_rig.h"
#include "../components/power/include/off_check.h"
#include "../components/power/include/wall_current.h"
void setUp(void) {}
void tearDown(void) {}
extern void mock_sm_set_stage_tripped(bool t);

static const ring_pan_kind_t THIN = {"1 mm steel", 0.100f, 50.0f * 1e-3f, 7850.0f * 470.0f * 1e-3f, 0.7f, 0.05f, 7850.0f * 470.0f * 1e-3f};
#define KINDS (RP_KINDS + 1) /* the last is THIN */
static uint32_t s_r;
static float u(void)
{
    s_r = s_r * 1103515245u + 12345u;
    uint32_t x = s_r;
    x = (x ^ (x >> 15)) * 2246822519u;
    return (float)((x ^ (x >> 13)) >> 8) / 16777216.0f;
}
/* Bead, gap, contact, coupling and noise by the seed. */
static void pan(int k, bool oil, bool strong, uint32_t seed)
{
    ring_pan_init(&P, k == RP_KINDS ? &THIN : &RP_KIND[k], 25.0f);
    P.oil_kg = oil ? 1.0f : 0.0f;
    s_r = seed * 2654435761u + (uint32_t)(k * 97 + oil * 13 + strong * 7);
    for (int i = 0; i < 6; i++) (void)u();
    P.rng = (uint32_t)(u() * 4e9f);
    P.bead_err_k = -5.0f + 10.0f * u();
    P.h_c = 888.0f * expf(logf(6000.0f / 888.0f) * u());
    P.gap_mm = 0.3f * u();
    P.eta = 0.82f + 0.10f * u();
    P.stage_w = strong ? 1750.0f : 650.0f;
}
/* False: it stayed at 100 C (sensor not recognised), was too slow, or an odd reading stopped it. */
static bool hold(float set)
{
    rig_power_up();
    sm_get_context()->intensity_level = 10u;
    rig_start(set);
    for (int s = 0; s < 2690 && state_machine_get_state() == STATE_PREHEAT; s++) run_s(1.0f);
    if (state_machine_get_state() != STATE_HEATING || sm_get_context()->target_temperature < set) return false;
    P.odd = 0.0f; /* the reading guard stops one cook in twenty on them: not what is asked here */
    run_s(300.0f);
    return heating_state();
}
/* ---- stuck ---- */

static off_check_t s_off;
static uint8_t s_wall_bad;
static float s_v, s_wall_gain, s_noise, s_last_a, s_acc;
static bool s_was_on, s_trip;
static void board_new(void)
{
    s_off = (off_check_t){0};
    s_wall_bad = 0u;
    s_acc = s_last_a = 0.0f;
    s_was_on = s_trip = false;
    s_v = 108.0f + 24.0f * u();
    s_wall_gain = 0.97f + 0.06f * u();
    s_noise = u(); /* up to 1 A, 8 mV on the pin */
}
/* Lowest over highest bus voltage in a half, by the watts drawn: the higher of 108 and 132 V, pan as a resistor, capacitors at 22.4 uF (20.4 + 10 %). */
static float bus_dip(float w)
{
    static const float W[] = {0, 40, 60, 100, 150, 200, 400, 650, 1750}, Q[] = {0.93f, 0.68f, 0.58f, 0.44f, 0.37f, 0.32f, 0.22f, 0.17f, 0.14f};
    for (int i = 1; i < 9; i++) if (w <= W[i]) return Q[i - 1] + (Q[i] - Q[i - 1]) * (w - W[i - 1]) / (W[i] - W[i - 1]);
    return 0.14f;
}
/* One line half, as n21_binding.c takes it: the wall against the coil while on, wall and bus while off. shown_w: what the coil reading says. */
static void half(bool on, float real_w, float shown_w)
{
    const float a = real_w / s_v + 0.24f, both = sqrtf(0.5f * (a * a + s_last_a * s_last_a)), n = s_noise * (0.8f + 0.4f * u());
    s_last_a = a;
    const float wall = s_wall_gain * sqrtf(both * both + n * n), peak = 1.414f * s_v, low = peak * bus_dip(real_w) - 5.0f + 10.0f * u(), coil = shown_w / 0.93f / s_v;
    s_wall_bad = on && s_was_on && wall_disagrees(wall, coil, 0.26f, 0.10f, coil * 1.10f + 0.89f) ? (uint8_t)(s_wall_bad + 1u) : 0u;
    s_was_on = on;
    const bool off = off_check_half(&s_off, !on, wall, low, peak);
    if (!s_trip && (off || s_wall_bad >= WALL_FAULT_HALVES)) {
        s_trip = true;
        mock_sm_set_stage_tripped(true); /* the fault drops the pads and K2 */
        P.stuck_w = 0.0f;
    }
}
static void run_board(float s)
{
    for (int n = (int)(s * 100.0f); n > 0; n--) {
        tick();
        const float asked = 18.0f * (float)mock_sm_get_power_level();
        for (s_acc += 0.010f; s_acc >= 1.0f / 120.0f; s_acc -= 1.0f / 120.0f) half(asked > 0.0f, P.p_w, s_stage_w);
    }
}
static void test_a_stuck_stage_is_stopped(void)
{
    static const char *const HOW[] = {"touches half of every 1.2 s", "lifted", "touches, set 80 C lower"};
    for (int how = 0; how < 3; how++) {
        int n = 0, on = 0, hot = 0, ring = 0;
        float mid = 0.0f, worst = 0.0f, slow = 0.0f;
        for (int k = 0; k < KINDS; k++) for (int oil = 0; oil < 2; oil++) for (int strong = 0; strong < 2; strong++) for (uint32_t seed = 0; seed < 4; seed++) {
            pan(k, oil, strong, 300u + seed);
            if (!hold(230.0f)) continue;
            board_new();
            run_board(20.0f);
            TEST_ASSERT_TRUE(heating_state() && !s_trip);
            const float h0 = P.h_c, shift = 1.2f * u();
            P.peak_mid = P.t[0];
            P.peak_ring = 0.0f;
            P.stuck_w = P.stage_w;
            s_lies = true;
            if (how == 2) state_machine_set_target_temp(150.0f);
            int t = 0;
            for (; t < 6000 && heating_state(); t++) {
                if (how == 0) P.h_c = fmodf(0.1f * (float)t + shift, 1.2f) < 0.6f ? h0 : 5.0f;
                if (how == 1) P.h_c = 5.0f;
                run_board(0.1f);
            }
            n++;
            run_board(60.0f);
            on += heating_state() || P.stuck_w > 0.0f;
            hot += P.peak_mid > 280.0f;
            ring += P.peak_ring > 300.0f;
            mid = fmaxf(mid, P.peak_mid);
            worst = fmaxf(worst, P.peak_ring);
            slow = fmaxf(slow, 0.1f * (float)t);
        }
        printf("stage stuck on, coil reading as asked, %s: %d cooks, still on %d, slowest stop %.1f s; middle at most %.0f C, over 280 in %d; ring %.0f, over 300 in %d\n", HOW[how], n, on, (double)slow, (double)mid, hot, (double)worst, ring);
        TEST_ASSERT_TRUE(n >= 60);
        TEST_ASSERT_EQUAL_INT(0, on);
        TEST_ASSERT_EQUAL_INT(0, hot);
        TEST_ASSERT_TRUE(ring * 50 <= n);
    }
}
/* And with nothing wrong it stops nothing: an hour and a half of holds, wall sensor at its noisiest. */
static void test_a_good_stage_is_not_stopped(void)
{
    int n = 0;
    for (int k = 0; k < KINDS; k++) for (int strong = 0; strong < 2; strong++) for (uint32_t seed = 0; seed < 2; seed++) {
        pan(k, false, strong, 400u + seed);
        if (!hold(200.0f)) continue;
        board_new();
        s_noise = 1.0f;
        for (int s = 0; s < 240; s++) {
            run_board(1.0f);
            if (s == 120) state_machine_set_target_temp(150.0f); /* off for a while */
        }
        TEST_ASSERT_FALSE(s_trip);
        n++;
    }
    printf("good stage: %d cooks, none stopped\n", n);
    TEST_ASSERT_TRUE(n >= 18);
}

int main(int argc, char **argv)
{
    const char *g = argc > 1 ? argv[1] : "";
    UnityBegin("test_sprung_quiet.c");
    if (strcmp(g, "stuck") == 0) {
        RUN_TEST(test_a_stuck_stage_is_stopped);
        RUN_TEST(test_a_good_stage_is_not_stopped);
    } else {
        printf("stuck?\n");
        return 2;
    }
    return UnityEnd();
}
