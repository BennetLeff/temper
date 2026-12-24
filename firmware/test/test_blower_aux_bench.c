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
    /* 0.26 A of supplies plus 39 W of fans at the adapter's worst efficiency, power factor and line. Above the 37.4 W the
     * five fans draw. */
    assert(worst > 0.26f + 37.4f / 0.9f / (0.875f * 0.67f * 108.0f) && worst < 1.03f);
    /* The board fans turn at 9000 rpm: one that drops below two thirds of that counts as stopped, on both speed inputs. */
    assert(BLOWER_STALL_RPM == 6000.0f && 7864320u / BOARD_FAN_COUNT_MAX >= 6000u && 7864320u / 9000u < BOARD_FAN_COUNT_MAX);
    assert(BLOWER_STALL_TIME_MS == 5000u); /* time to reach 6000 rpm from rest before the self-test calls it stopped */
    /* An absent supply is not a stopped fan, however it was found out; every other refusal is a fan. */
    assert(!strcmp(blower_refusal_text(true, BLOWER_DIAG_PS3_ABSENT), "NO BLOWER PWR"));
    assert(!strcmp(blower_refusal_text(false, BLOWER_DIAG_OK), "NO BLOWER PWR"));
    assert(!strcmp(blower_refusal_text(true, BLOWER_DIAG_OK), "A FAN HAS STOPPED"));
    assert(!strcmp(blower_refusal_text(true, BLOWER_DIAG_BLOWER_FAILED), "A FAN HAS STOPPED"));
    printf("bench cooker inlet allowance: %.3f A\n", (double)worst);
    return 0;
}
