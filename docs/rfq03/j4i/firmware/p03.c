#include "p03.h"

_Static_assert(CTRL_TCA9555_ADDR == 0x20 && CTRL_I2C_HZ == 400000, "Check U8 bus");
_Static_assert(TCA9555_REG_INPUT0 == 0 && TCA9555_REG_POLARITY0 == 4 &&
               TCA9555_REG_CONFIG0 == 6, "Check U8 register map");
enum { ARMED_MASK = 1u << 3, POLL_US = 900 }; /* Host budget only */

bool j11_p03_read(void *ctx, bool *high, uint64_t *sampled_us)
{
    j11_p03_t *p = ctx;
    if (!p || !high || !sampled_us || !p->now_us || !p->try_claim ||
        !p->release || !p->read_pair || !p->invalidate) return false;
    uint64_t start = p->now_us(p->ctx), last = start;
    if (!p->try_claim(p->ctx)) return false;
    const uint8_t plan[] = {TCA9555_REG_CONFIG0, TCA9555_REG_POLARITY0, TCA9555_REG_INPUT0,
                            TCA9555_REG_POLARITY0, TCA9555_REG_CONFIG0};
    uint8_t cfg0 = 0, port0 = 0;
    uint64_t observed = 0;
    bool valid = false;
    for (size_t n = 0; n < sizeof plan; n++) {
        uint64_t before = p->now_us(p->ctx);
        if (before < last || before - start >= POLL_US) goto done;
        uint8_t rx[2] = {0};
        if (p->read_pair(p->ctx, CTRL_TCA9555_ADDR, plan[n], rx,
                         POLL_US - (uint32_t)(before - start)) != 2) goto done;
        last = p->now_us(p->ctx);
        if (last <= before || last - start > POLL_US) goto done;
        if (plan[n] == TCA9555_REG_CONFIG0) {
            /* P06 may be selected. No changes allowed over the poll.
             * The FAN_OFF output on P15 distinguishes this plan from reset. */
            if ((rx[0] != ctrl_exp_config0(false) && rx[0] != ctrl_exp_config0(true)) ||
                rx[1] != (uint8_t)(0xffu & ~(1u << (CTRL_EXP_FAN_OFF - 8))) || (n && rx[0] != cfg0)) goto done;
            cfg0 = rx[0];
        } else if (plan[n] == TCA9555_REG_POLARITY0) {
            if (rx[0] || rx[1]) goto done;
        } else {
            /* Conservative bound on time of observation, before the INPUT pair. */
            observed = before;
            port0 = rx[0];
        }
    }
    valid = observed > p->last_input_us;
done:
    p->release(p->ctx);
    uint64_t end = p->now_us(p->ctx);
    if (!valid || end < last || end - start > POLL_US) {
        p->invalidate(p->ctx);
        return false;
    }
    p->last_input_us = observed;
    *sampled_us = observed;
    *high = (port0 & ARMED_MASK) != 0;
    return true;
}
