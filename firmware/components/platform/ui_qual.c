/* UI board Rev 2 transport: expander configuration and the U21 qualified chip-select sequence.
 * See ui_qual.h; tests: firmware/test/test_ui_qual.c. */
#include <stdint.h>

#include "ui_board_map.h"
#include "ui_qual.h"

static const uint8_t SELECT_BIT[UI_QUAL_N] = {
    [UI_QUAL_TMAG5170] = (uint8_t)UI_BIT_TMAG_CS,
    [UI_QUAL_TMP122] = (uint8_t)UI_BIT_TMP_CS,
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

/* A local SPI completion does not acknowledge the latch. Send independent
 * transactions, including on error. A burst of two lost writes still leaves
 * one idle command. A reported fault blocks normal traffic until readback. */
static bool idle_locked(const ui_qual_ops_t *ops, uint8_t idle)
{
    bool ok = true;
    for (unsigned i = 0; i < 3u; ++i) {
        if (!ops->exp_write(ops->ctx, MCP23S08_OLAT, idle)) ok = false;
    }
    if (!ok && ops->guard) {
        ops->guard->idle = idle;
        ops->guard->pending = true;
    }
    return ok;
}

static bool matches_locked(const ui_qual_ops_t *ops, uint8_t reg, uint8_t expected)
{
    uint8_t value = 0;
    return ops->exp_read(ops->ctx, reg, &value) && value == expected;
}

bool ui_qual_recover_locked(const ui_qual_ops_t *ops)
{
    if (!ops || !ops->guard) return false;
    if (!ops->guard->pending) return true;
    uint8_t idle = ops->guard->idle;
    if (!idle_locked(ops, idle) || !matches_locked(ops, MCP23S08_OLAT, idle)) return false;
    ops->guard->pending = false;
    return true;
}

bool ui_qual_transfer(const ui_qual_ops_t *ops, ui_qual_dev_t dev, bool buzzer_on, const uint8_t *tx,
                      uint8_t *rx)
{
    unsigned bits = ui_qual_frame_bits(dev);
    if (!ops || bits == 0u || !tx || !rx) return false;
    if (!ops->bus_lock(ops->ctx)) return false;

    /* Both readbacks run behind the physical select mask. A dropped request
     * must not clock an unintended frame. Reject reset-to-input as well. */
    uint8_t select = ui_qual_olat_select(dev, buzzer_on);
    bool ok = ops->exp_write(ops->ctx, MCP23S08_OLAT, select) &&
              matches_locked(ops, MCP23S08_IODIR, UI_EXP_IODIR) &&
              matches_locked(ops, MCP23S08_OLAT, select);
    if (ok) {
        ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);
        ok = ops->xfer_nocs(ops->ctx, tx, rx, bits);
        ops->delay_us(ops->ctx, UI_QUAL_SETTLE_US);
    }
    /* Release whatever happened above: a failed select write may still have landed. */
    uint8_t idle = ui_qual_olat_idle(buzzer_on);
    bool released = idle_locked(ops, idle) && matches_locked(ops, MCP23S08_OLAT, idle);
    if (!released && ops->guard) {
        ops->guard->idle = idle;
        ops->guard->pending = true;
    }
    ops->bus_unlock(ops->ctx);
    return ok && released;
}

bool ui_qual_exp_configure(const ui_qual_ops_t *ops)
{
    if (!ops || !ops->bus_lock(ops->ctx)) return false;
    const uint8_t idle = ui_qual_olat_idle(false);

    /* The MCU can reboot while the expander retains an earlier selection.
     * Issue idle even on an IOCON transport failure. Verify polarity too:
     * stale IPOL could invert a button. Read OLAT last before enabling. */
    bool setup = ops->exp_write(ops->ctx, MCP23S08_IOCON, 0x00u);
    bool ok = idle_locked(ops, idle) && setup &&
              ops->exp_write(ops->ctx, MCP23S08_IPOL, 0x00u) &&
              ops->exp_write(ops->ctx, MCP23S08_GPPU, UI_EXP_GPPU) &&
              matches_locked(ops, MCP23S08_IOCON, 0x00u) &&
              matches_locked(ops, MCP23S08_IPOL, 0x00u) &&
              matches_locked(ops, MCP23S08_GPPU, UI_EXP_GPPU) &&
              matches_locked(ops, MCP23S08_OLAT, idle);
    if (ok) {
        /* The ESP32 sends idle and direction in a single CS window.
         * Still restore idle BEFORE the next read even if
         * the write reported failure. GPPU recheck catches that reset. */
        bool enabled = ops->exp_write(ops->ctx, MCP23S08_IODIR, UI_EXP_IODIR);
        ok = idle_locked(ops, idle) && enabled &&
             matches_locked(ops, MCP23S08_IODIR, UI_EXP_IODIR) &&
             matches_locked(ops, MCP23S08_GPPU, UI_EXP_GPPU) &&
             matches_locked(ops, MCP23S08_OLAT, idle);
    }
    ops->bus_unlock(ops->ctx);
    return ok;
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
