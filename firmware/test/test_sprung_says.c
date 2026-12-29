/* The sprung sensor's range as it would ship (its top setting is COOK_SPRUNG_TOP_C, not the 250 the other tests are built with): what can be set. */
#include "sprung_cooker_rig.h"
#include "../components/control/bench_cooker.h"
void setUp(void) { s_lies = false; }
void tearDown(void) {}
static void press(button_id_t b)
{
    mock_sm_press_button(b);
    run_s(0.05f);
    mock_sm_release_button(b);
    run_s(0.05f);
}
static void pan(int kind, uint32_t seed)
{
    rig_new(kind, 0.0f, 0.0f);
    P.rng = 77u + 104729u * seed;
    P.h_c = 3000.0f;
    P.gap_mm = 0.0f;
    P.bead_err_k = 0.0f;
    P.stage_w = 1750.0f;
}
static void test_the_top_setting(void)
{
    TEST_ASSERT_EQUAL_FLOAT(240.0f, COOK_MAX_TARGET_C);
    TEST_ASSERT_EQUAL_FLOAT(250.0f, COOK_PAN_CAP_C); /* the cap is not touched */
    pan(RP_CLAD, 0u);
    rig_power_up();
    state_machine_set_target_temp(235.0f);
    state_machine_set_target_temp(241.0f); /* refused */
    TEST_ASSERT_EQUAL_FLOAT(235.0f, sm_get_context()->target_temperature);
    for (int i = 0; i < 40; i++) press(BUTTON_TEMP_UP);
    TEST_ASSERT_EQUAL_FLOAT(240.0f, sm_get_context()->target_temperature);
}

int main(void)
{
    UnityBegin("test_sprung_says.c");
    RUN_TEST(test_the_top_setting);
    return UnityEnd();
}
