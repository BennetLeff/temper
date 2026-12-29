/* The loud sounder J17: silent in every normal state. The `inhibited` image, for BENCH-S57 B to D, stands in the fault state by design
 * ("SETUP: NO HEATING"): silent there, but not when power flows on after a stop. Built twice, once with CONFIG_TEMPER_POWER_MODE_INHIBITED. */
#define main bench_main
#include "test_bench_cooker.c"
#undef main
extern void mock_sm_set_still_on(bool s);
extern void mock_sm_set_alarm(bool a);
extern bool state_machine_sounder(void);
static void test_sounder(void)
{
    power_up(1.0f, 1800.0f, 0.0f, 1000.0f);
    TEST_ASSERT_FALSE(state_machine_sounder());
    sm_get_context()->fault_code = FAULT_SELF_TEST_FAILED;
    transition_to(STATE_FAULT);
#if CONFIG_TEMPER_POWER_MODE_INHIBITED
    TEST_ASSERT_FALSE(state_machine_sounder());
    mock_sm_set_still_on(true);
    TEST_ASSERT_TRUE(state_machine_sounder());
    mock_sm_set_still_on(false);
    TEST_ASSERT_FALSE(state_machine_sounder());
    mock_sm_set_alarm(true); /* K2 STUCK CLOSED, POWER STAGE FAILED */
    TEST_ASSERT_TRUE(state_machine_sounder());
    mock_sm_set_alarm(false);
    TEST_ASSERT_FALSE(state_machine_sounder());
#else
    TEST_ASSERT_TRUE(state_machine_sounder());
#endif
    sm_get_context()->fault_code = FAULT_FAN_FAILURE;
    TEST_ASSERT_TRUE(state_machine_sounder());
}
int main(void) { UnityBegin("test_sounder.c"); RUN_TEST(test_sounder); return UnityEnd(); }
