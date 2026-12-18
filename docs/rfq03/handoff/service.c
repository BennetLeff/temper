// Keep the real service unbound. Observe the two calls separately from
// the simulation of a successful self-test.
#define power_set_level unbound_request
#define test_pwm_generation unbound_pwm
#include "../components/power/power_service.c"
#include <assert.h>

void assert_inhibited(void)
{
    assert(!bound && !bridge.armed && bridge.requested_w == 0);
    assert(!unbound_pwm() && !burst.on && burst_demand_w == 0);
}
