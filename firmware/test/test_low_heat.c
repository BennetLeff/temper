/* How often the stage starts when a pan needs less than it can give steadily (slow_burst.h), on the pan models of test_dry_pan.c, or with -DSPRUNG
 * of test_sprung_cooker.c. The stage answers 20 ms late, as the real one does. Before 2026-12-29: 1,100 to 17,300 starts an hour here. */
#include "../main/state_machine.h"
static void counted_update(void);
#include "../main/pan_control.h"
extern uint32_t late_level(void);
#define state_machine_update counted_update
#define mock_sm_get_power_level late_level
#if SPRUNG
#include "sprung_cooker_rig.h"
#else
#include "dry_pan_rig.h"
#endif
#undef state_machine_update
#undef mock_sm_get_power_level
extern uint32_t mock_sm_get_power_level(void);

static uint32_t s_level, s_on, s_off;                          /* ticks since it was asked for, since it went off */
static int s_starts, s_soon;                                  /* s_soon: started within 1.5 s of a stop */
uint32_t late_level(void) { return s_on > 2u ? s_level : 0u; }
static void counted_update(void)
{
    state_machine_update();
    const uint32_t w = mock_sm_get_power_level();
    if (w && !s_level) { s_starts++; s_soon += s_off < 150u; }
    s_off = w ? 0u : s_off + 1u;
    s_on = w ? s_on + 1u : 0u;
    s_level = w;
}
void setUp(void) {}
void tearDown(void) {}

/* 40 min to settle, then 20 min counted */
static void held(const char *what, float set, float food_by)
{
    rig_start(set);
    for (int s = 0; s < 2400; s++) run_s(1.0f);
    s_starts = s_soon = 0;
    float lo = 1e9f, hi = -1e9f;
    int worst = 0, in_min = 0;
    for (int s = 0; s < 1200; s++) {
        const int n = s_starts;
        run_s(1.0f);
        in_min = s % 60 ? in_min + s_starts - n : s_starts - n;
        worst = in_min > worst ? in_min : worst;
#if SPRUNG
        const float c = P.t_bulk;
#else
        const float c = bulk_c();
#endif
        lo = fminf(lo, c);
        hi = fmaxf(hi, c);
    }
    TEST_ASSERT_TRUE(heating_state());
    printf("%-36s %4d starts/h, at most %2d a minute; food %.1f to %.1f C\n", what, 3 * s_starts, worst, (double)lo, (double)hi);
    TEST_ASSERT_TRUE(s_starts > 5); /* it does need little heat */
    TEST_ASSERT_TRUE(3 * s_starts <= 1000 && worst <= 17);
    TEST_ASSERT_EQUAL_INT(0, s_soon);
    if (food_by > 0.0f) TEST_ASSERT_TRUE(lo >= set - food_by && hi <= set + food_by);
}

static void test_few_starts(void)
{
    char what[64];
#if SPRUNG
    static const float SET[] = {60.0f, 90.0f};
    for (int k = 0; k < RP_KINDS; k++) for (int t = 0; t < 2; t++) {
        rig_new(k, 0.0f, 1.5f);
        P.bead_err_k = 0.0f;
        P.h_c = 2000.0f;
        P.gap_mm = 0.0f;
        P.stage_w = 1750.0f;
        rig_power_up();
        s_level = s_on = s_off = 0u;
        (void)snprintf(what, sizeof what, "%s, 1.5 kg, %.0f C", RP_KIND[k].name, (double)SET[t]);
        held(what, SET[t], 1.0f);
    }
#else
    static const plate_kind_t K = {"0.8 mm steel", 0.110f, 0.8e-3f, 45, 3.69e6f, 0.12f, 0.8e-3f, 0.85f};
    static const float SET[] = {60.0f, 90.0f, 100.0f};
    for (int m = 0; m < 2; m++) for (int t = 0; t < 3; t++) {
        PLATE = m;
        rig_pan(&K, 1.5f, 0, 0.25f, 1000, 0.87f, 1800, 3u);
        R.odd = 0;
        rig_power_up(true);
        s_level = s_on = s_off = 0u;
        (void)snprintf(what, sizeof what, "%s, %s, 1.5 kg, %.0f C", K.name, PLATE ? "plate" : "ring", (double)SET[t]);
        held(what, SET[t], 0.0f); /* the dry-pan guard holds the food under its setting (OPEN.md R13) */
    }
#endif
}
#if SPRUNG
/* The flat sensor, set to 230 C: the cook goes on at 100 C and the panel says so, in the unit it shows everything else in. */
static void test_the_slow_sensors_limit_in_both_units(void)
{
    static const char *const SAYS[2] = {"SLOW SENSOR: MAX 100C", "SLOW SENSOR: MAX 212F"};
    for (int f = 0; f < 2; f++) {
        rig_new(1, 0.0f, 1.5f);
        P.sensor = RP_FLAT;
        P.flat_gap_mm = 0.0f;
        P.stage_w = 1750.0f;
        rig_power_up();
        if (f) sm_get_context()->menu.prefs |= COOK_PREF_F;
        rig_start(230.0f);
        bool said = false, other = false;
        for (int n = 0; n < 150000 && !said; n++) {
            tick();
            said = !strcmp(mock_sm_get_last_display_message(), SAYS[f]);
            other = other || !strcmp(mock_sm_get_last_display_message(), SAYS[!f]);
        }
        TEST_ASSERT_TRUE(said && !other && heating_state());
        TEST_ASSERT_EQUAL_FLOAT(100.0f, sm_get_context()->target_temperature);
    }
}
#endif
int main(void)
{
    UnityBegin("test_low_heat.c");
    RUN_TEST(test_few_starts);
#if SPRUNG
    RUN_TEST(test_the_slow_sensors_limit_in_both_units);
#endif
    return UnityEnd();
}
