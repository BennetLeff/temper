/* The bench cooker's inlet allowance: fans on the 15 V adapter, not the product blower. */
#include "blower_aux.h"
#include "input_limits.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    blower_aux_cfg_t c = blower_aux_native21();
    float worst = blower_aux_worst_a(&c);
    assert(blower_aux_config_ok(&c));
    /* 0.26 A of supplies plus 14 W of fans at the adapter's worst efficiency, power factor and line. Above the 13.6 W the
     * fans draw, below the product blower's 0.89 A. */
    assert(worst > 0.26f + 13.6f / 0.9f / (0.875f * 0.67f * 108.0f) && worst < 0.56f);
    printf("bench cooker inlet allowance: %.3f A\n", (double)worst);
    return 0;
}
