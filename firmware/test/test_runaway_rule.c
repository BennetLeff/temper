/* The runaway supervisor's rule 2b, worked out here a second time from the reading alone: a rise over the target at zero command latches at
 * once. The stage is stuck on while the current sense reports only what was asked for, so nothing else can see it. Two builds:
 * - the sprung sensor's range compiled off: the contact detector runs there, too, but the rule holds as it is, lost contact or not;
 * - the range on: it holds as it is while the sensor touches the pan (after lost contact: test_c1_units.c). */
#include "sprung_cooker_rig.h"
void setUp(void) {}
void tearDown(void) {}

static bool s_stuck;
static float s_sec[6], s_acc;
static int s_n, s_zero, s_over, s_due; /* seconds at zero command, over the target, since a rise a little clearer than 2b's */

static void second(float set)
{
    bool zero = true, over = true;
    s_acc = 0.0f;
    s_n = 0;
    for (int i = 0; i < 100; i++) {
        const uint32_t level = mock_sm_get_power_level();
        mock_sm_advance_time(10u);
        s_ms += 10u;
        if (s_ms % 20u == 0u) {
            ring_pan_step(&P, s_stuck ? 100.0f : (float)level);
            reading();
        }
        s_stage_w = P.stage_w * (float)level / 100.0f;
        s_rim = P.t_bead + P.bead_err_k;
        if (s_rim > 70.0f) mock_sm_set_rim_temperature(s_rim, true);
        else mock_sm_set_rim_cold_or_open();
        state_machine_update();
        zero &= mock_sm_get_power_level() == 0u;
        over &= s_smp.t_c > set + 10.5f;
        s_acc += s_smp.t_c;
        s_n++;
    }
    memmove(s_sec, s_sec + 1, 5u * sizeof *s_sec);
    s_sec[5] = s_acc / (float)s_n;
    s_zero = zero ? s_zero + 1 : 0;
    s_over = over ? s_over + 1 : 0;
    s_due = s_zero >= 21 && s_over >= 1 && s_sec[5] - s_sec[0] >= 2.5f ? s_due + 1 : 0;
}

#if !CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
/* Contact is lost in a hold at 100 C; then the stage sticks on (stuck), or the setting goes down to 60 and the pan is put back. */
static void cooks(bool stuck, int *runaway, int *late, int *most)
{
    *runaway = *late = *most = 0;
    for (int seed = 0; seed < 12; seed++) for (int k = 0; k < RP_KINDS; k++) for (int w = 0; w < 2; w++) {
        rig_new(k, 0.0f, 0.0f);
        P.rng += 104729u * (uint32_t)seed;
        P.stage_w = w ? 1750.0f : 650.0f;
        P.h_c = 1000.0f + 400.0f * (float)seed;
        rig_power_up();
        rig_start(100.0f);
        s_stuck = false;
        s_zero = s_over = s_due = 0;
        memset(s_sec, 0, sizeof s_sec);
        for (int t = 0; t < 1500 && state_machine_get_state() == STATE_PREHEAT; t++) second(100.0f);
        for (int t = 0; t < 60; t++) second(100.0f);
        const float h0 = P.h_c;
        int told = 0;
        float set = 100.0f;
        for (int t = 1; t < 400 && heating_state(); t++) {
            if (told == 0) P.h_c = h0 * expf(logf(5.0f / h0) * fminf((float)t / 5.0f, 1.0f));
            if (told == 0 && strcmp(mock_sm_get_last_display_message(), "PAN MUST TOUCH SENSOR") == 0) told = t;
            if (told > 0 && stuck && t == told + 21) s_stuck = true;
            if (told > 0 && !stuck && t == told + 5) state_machine_set_target_temp(set = 60.0f);
            if (told > 0 && !stuck && t == told + 20) P.h_c = h0;
            second(set);
            if (s_due > *most) *most = s_due;
            if (s_due == 2) (*late)++;
        }
        *runaway += state_machine_get_fault() == FAULT_THERMAL_RUNAWAY;
        s_stuck = false;
    }
}
static void test_a_stuck_stage_while_contact_is_lost_latches_at_once(void)
{
    int runaway, late, most;
    cooks(true, &runaway, &late, &most);
    printf("range off, stage stuck on after lost contact: THERMAL RUNAWAY in %d cooks; not stopped within a second of a clear rise in %d, at most %d s\n", runaway, late, most);
    TEST_ASSERT_TRUE(runaway >= 6);
    TEST_ASSERT_EQUAL_INT(0, late);
}
static void test_a_pan_put_back_under_a_lowered_setting_latches_as_ever(void)
{
    int runaway, late, most;
    cooks(false, &runaway, &late, &most);
    printf("range off, setting lowered and pan put back: THERMAL RUNAWAY in %d cooks; not stopped within a second of a clear rise in %d, at most %d s\n", runaway, late, most);
    TEST_ASSERT_TRUE(runaway >= 7); /* 7 to 9 by the seed with the slow bursts, 9 to 14 without: fewer pans get so hot. Late in none */
    TEST_ASSERT_EQUAL_INT(0, late);
}
#else
static void test_a_stuck_stage_in_a_hold_latches_at_once(void)
{
    int n = 0, runaway = 0, late = 0, most = 0;
    for (int seed = 0; seed < 4; seed++) for (int k = 0; k < RP_KINDS; k++) for (int load = 0; load < 2; load++) for (int w = 0; w < 2; w++) {
        rig_new(k, load ? 1.0f : 0.0f, 0.0f);
        P.rng += 104729u * (uint32_t)seed;
        P.stage_w = w ? 1750.0f : 650.0f;
        P.h_c = 1500.0f + 1000.0f * (float)seed;
        rig_power_up();
        rig_start(200.0f);
        s_stuck = false;
        s_zero = s_over = s_due = 0;
        memset(s_sec, 0, sizeof s_sec);
        for (int t = 0; t < 2600 && state_machine_get_state() == STATE_PREHEAT; t++) second(200.0f);
        for (int t = 0; t < 120; t++) second(200.0f);
        if (!heating_state() || sm_get_context()->target_temperature < 200.0f) continue; /* undecided: 100 C */
        n++;
        s_stuck = true;
        for (int t = 0; t < 400 && heating_state(); t++) {
            second(200.0f);
            if (s_due > most) most = s_due;
            if (s_due == 2) late++;
        }
        runaway += state_machine_get_fault() == FAULT_THERMAL_RUNAWAY;
        s_stuck = false;
    }
    printf("range on, stage stuck on in a hold: %d cooks, THERMAL RUNAWAY in %d; not stopped within a second of a clear rise in %d, at most %d s\n", n, runaway, late, most);
    TEST_ASSERT_TRUE(runaway >= 30);
    TEST_ASSERT_TRUE(late <= 2); /* 1: noise, the same cook with and without the exception for lost contact */
}
#endif
int main(void)
{
    UnityBegin(__FILE__);
#if CONFIG_TEMPER_BENCH_SPRUNG_MAX_C
    RUN_TEST(test_a_stuck_stage_in_a_hold_latches_at_once);
#else
    RUN_TEST(test_a_stuck_stage_while_contact_is_lost_latches_at_once);
    RUN_TEST(test_a_pan_put_back_under_a_lowered_setting_latches_as_ever);
#endif
    return UnityEnd();
}
