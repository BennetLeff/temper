/* Independent PW package pin numbers and raw words, without the HAL bit macros. */
#include "controller_board.h"
#include <assert.h>
#include <stdio.h>

int main(void)
{
    unsigned clear_count = 0;
    for (unsigned raw = 0; raw < 65536; ++raw) {
        const ctrl_exp_inputs_t in = ctrl_exp_decode((uint16_t)raw);
        assert(in.rail_ok == !!(raw & 0x0004u));
        assert(in.latched_fault == !!(raw & 0x0100u));
        if (in.rtd_fault != !!(raw & 0x0200u)) {
            fprintf(stderr, "P11 polarity mismatch at 0x%04x\n", raw);
            return 2;
        }
        assert(in.hs_fault == !!(raw & 0x0400u));
        assert(in.coil_fault == !!(raw & 0x0800u));
        assert(in.sup_run_ok == !!(raw & 0x1000u));
        bool clear = (raw & 0x0e04u) == 0x0004u;
        ctrl_exp_cache_t cache = {0};
        ctrl_exp_record_poll(&cache, true, (uint16_t)raw, 100);
        assert(ctrl_exp_thermal_clear(&cache, 100) == clear);
        assert(ctrl_exp_thermal_clear(&cache, 50100) == clear);
        assert(!ctrl_exp_thermal_clear(&cache, 50101));
        assert(!ctrl_exp_thermal_clear(&cache, 99));
        ctrl_exp_record_poll(&cache, false, 0, 101);
        assert(!ctrl_exp_thermal_clear(&cache, 101));
        clear_count += clear;
    }
    assert(clear_count == 4096);
    puts("65536 expander words: P11 high means RTD fault. 4096 thermal-clear words.");
    return 0;
}
