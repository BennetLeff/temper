/* UI board Rev 2 transport: expander configuration and the U21 qualified chip-select sequence.
 * See ui_qual.h; tests: firmware/test/test_ui_qual.c. */
#include <stdint.h>

#include "ui_board_map.h"
#include "ui_qual.h"

static const uint8_t SELECT_BIT[UI_QUAL_N] = {
    [UI_QUAL_TMAG5170] = (uint8_t)UI_BIT_TMAG_CS,
    [UI_QUAL_TMP122] = (uint8_t)UI_BIT_TMP_CS,
    [UI_QUAL_FOOD] = (uint8_t)UI_BIT_FOOD_CS,
};

unsigned ui_qual_frame_bits(ui_qual_dev_t dev)
{
    switch (dev) {
    case UI_QUAL_TMAG5170: return 32u; /* SBASAF4: fixed 32-bit frame; FRAME_STAT on any other count */
    case UI_QUAL_TMP122: return 16u;   /* SBOS272B: the temperature word, nothing after it */
    default: return 0u;
    }
}

uint8_t ui_qual_olat_idle(bool buzzer_on)
{
    return (uint8_t)(UI_EXP_OLAT_IDLE | (buzzer_on ? UI_BIT_BUZZER : 0u));
}

uint8_t ui_qual_olat_select(ui_qual_dev_t dev, bool buzzer_on)
{
    uint8_t v = ui_qual_olat_idle(buzzer_on);
    if ((unsigned)dev < (unsigned)UI_QUAL_N) v = (uint8_t)(v & ~SELECT_BIT[dev]); /* exactly one bit low */
    return v;
}

bool ui_qual_transfer(const ui_qual_ops_t *ops, ui_qual_dev_t dev, bool buzzer_on, const uint8_t *tx,
                      uint8_t *rx)
{
    unsigned bits = ui_qual_frame_bits(dev);
    if (!ops || bits == 0u || !tx || !rx) return false;
    if (!ops->bus_lock(ops->ctx)) return false;

    bool ok = ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_select(dev, buzzer_on));
    if (ok) {
        ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);
        ok = ops->xfer_nocs(ops->ctx, tx, rx, bits);
        ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);
    }
    /* Release whatever happened above: a failed select write may still have landed. */
    bool released = ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_idle(buzzer_on));
    ops->bus_unlock(ops->ctx);
    return ok && released;
}

bool ui_qual_food_select(const ui_qual_ops_t *ops, bool selected, bool buzzer_on)
{
    if (!selected) ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US); /* after the frame */
    bool ok = ops->exp_write(ops->ctx, MCP23S08_OLAT, selected ? ui_qual_olat_select(UI_QUAL_FOOD, buzzer_on) : ui_qual_olat_idle(buzzer_on));
    if (selected) ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);
    return ok;
}

bool ui_qual_exp_configure(const ui_qual_ops_t *ops)
{
    if (!ops || !ops->bus_lock(ops->ctx)) return false;
    uint8_t iodir = 0, gppu = 0, olat = 0;
    /* OLAT first (GP3, GP5, GP7 high, buzzer off), so no output ever starts at the wrong level. */
    bool ok = ops->exp_write(ops->ctx, MCP23S08_IOCON, 0x00u) &&
              ops->exp_write(ops->ctx, MCP23S08_OLAT, ui_qual_olat_idle(false)) &&
              ops->exp_write(ops->ctx, MCP23S08_IPOL, 0x00u) &&
              ops->exp_write(ops->ctx, MCP23S08_GPPU, UI_EXP_GPPU) &&
              ops->exp_write(ops->ctx, MCP23S08_IODIR, UI_EXP_IODIR) &&
              ops->exp_read(ops->ctx, MCP23S08_IODIR, &iodir) && ops->exp_read(ops->ctx, MCP23S08_GPPU, &gppu) &&
              ops->exp_read(ops->ctx, MCP23S08_OLAT, &olat);
    ops->bus_unlock(ops->ctx);
    /* An absent board reads 0xFF on every register (MISO pull-up), which never matches. */
    return ok && iodir == UI_EXP_IODIR && gppu == UI_EXP_GPPU && olat == ui_qual_olat_idle(false);
}

ui_exp_verdict_t ui_exp_watch_step(ui_exp_watch_t *w, bool read_ok, uint8_t iodir)
{
    if (!read_ok) return w->mismatches ? UI_EXP_SUSPECT : UI_EXP_FINE;
    if (iodir == UI_EXP_IODIR) {
        w->mismatches = 0;
        return UI_EXP_FINE;
    }
    if (++w->mismatches >= 2u) {
        w->mismatches = 0;
        return UI_EXP_RESET;
    }
    return UI_EXP_SUSPECT;
}
