/* The bench cooker's inlet allowance: fans on the 15 V adapter, not the product blower. */
#include "blower_aux.h"
#include "input_limits.h"
#include "../components/control/thermal_mgmt.h"
#include "../components/control/bench_cooker.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
    blower_aux_cfg_t c = blower_aux_native21();
    float worst = blower_aux_worst_a(&c);
    assert(blower_aux_config_ok(&c));
    /* 0.26 A of supplies plus 31 W of fans at the adapter's worst efficiency, power factor and line. Above the 28.8 W the
     * two fans draw at full speed. */
    assert(worst > 0.26f + 28.8f / 0.9f / (0.875f * 0.67f * 108.0f) && worst < 0.88f);
    assert(BLOWER_STALL_TIME_MS == 5000u); /* time to come up from rest before the self-test calls it stopped */
    /* An absent supply is not a stopped fan, however it was found out; every other refusal is a fan. */
    assert(!strcmp(blower_refusal_text(true, BLOWER_DIAG_PS3_ABSENT), "NO BLOWER PWR"));
    assert(!strcmp(blower_refusal_text(false, BLOWER_DIAG_OK), "NO BLOWER PWR"));
    assert(!strcmp(blower_refusal_text(true, BLOWER_DIAG_OK), "A FAN HAS STOPPED"));
    assert(!strcmp(blower_refusal_text(true, BLOWER_DIAG_BLOWER_FAILED), "A FAN HAS STOPPED"));
    printf("bench cooker inlet allowance: %.3f A\n", (double)worst);
    return 0;
}
