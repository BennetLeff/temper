/* TMAG5170A1 knob sensor: frames, CRC, U23 configuration, set acceptance and diagnostics.
 * See tmag5170.h; tests: firmware/test/test_tmag5170.c (register-level part model). */
#include "tmag5170.h"

#include <string.h>

/* SBASAF4 7.5.2.5: x^4 + x + 1, initial 1111, over the 28 source bits followed by four zeros
 * (the datasheet's shift-register code, bit 31 first). */
uint8_t tmag5170_crc4(uint32_t frame)
{
    uint32_t d = frame & ~0xFu;
    uint8_t crc = 0xFu;
    for (int i = 31; i >= 0; i--) {
        unsigned inv = ((d >> i) & 1u) ^ ((crc >> 3) & 1u);
        /* crc[3] = crc[2], crc[2] = crc[1], crc[1] = crc[0] ^ inv, crc[0] = inv */
        crc = (uint8_t)(((crc << 1) & 0xEu) ^ (inv ? 0x3u : 0x0u));
    }
    return crc;
}

uint32_t tmag5170_frame(bool read, uint8_t reg, uint16_t data)
{
    uint32_t f = (read ? 0x80000000u : 0u) | ((uint32_t)(reg & 0x7Fu) << 24) | ((uint32_t)data << 8);
    return f | tmag5170_crc4(f); /* CMD3..0 = 0 */
}

void tmag5170_decode(uint32_t rx, tmag5170_resp_t *r)
{
    r->crc_ok = (rx & 0xFu) == tmag5170_crc4(rx);
    r->prev_crc_err = (rx & TMAG5170_SDO_PREV_CRC_STAT) != 0u;
    r->cfg_reset = (rx & TMAG5170_SDO_CFG_RESET) != 0u;
    r->alert = (rx & TMAG5170_SDO_ALRT_STATUS) != 0u;
    r->error_stat = (rx & TMAG5170_SDO_ERROR_STAT) != 0u;
    r->set_count = (uint8_t)((rx >> 4) & 0x7u);
    r->data = (uint16_t)((rx >> 8) & 0xFFFFu);
}

float tmag5170_code_to_mt(uint16_t code)
{
    return (float)(int16_t)code * TMAG5170_RANGE_MT / 32768.0f; /* Equation 1 */
}

float tmag5170_temp_c(uint16_t code)
{
    return 25.0f + ((float)code - TMAG5170_TADC_T0) / TMAG5170_TADC_RES; /* Equation 3 */
}

const char *tmag5170_err_name(tmag5170_err_t e)
{
    switch (e) {
    case TMAG5170_OK: return "ok";
    case TMAG5170_ERR_NOT_READY: return "not-ready";
    case TMAG5170_ERR_BUS: return "bus";
    case TMAG5170_ERR_CRC: return "crc";
    case TMAG5170_ERR_STATUS: return "status";
    case TMAG5170_ERR_RESET: return "cfg-reset";
    case TMAG5170_ERR_VARIANT: return "variant";
    case TMAG5170_ERR_READBACK: return "readback";
    case TMAG5170_ERR_NO_DATA: return "no-data";
    case TMAG5170_ERR_SET_COUNT: return "set-count";
    case TMAG5170_ERR_STALE: return "stale";
    case TMAG5170_ERR_SLOW: return "slow";
    case TMAG5170_ERR_SATURATED: return "saturated";
    case TMAG5170_ERR_DIAG: return "diag";
    default: return "?";
    }
}

/* One frame. strict: the response must also be free of every status flag (CFG_RESET separately, so a
 * restarted sensor is told apart). Non-strict frames (init's clearing reads, status-register reads that
 * are judged by their data) need only a good CRC. */
static tmag5170_err_t xfer(tmag5170_t *d, uint32_t tx, bool strict, tmag5170_resp_t *r)
{
    uint32_t rx = 0;
    if (!d->ops.xfer32 || !d->ops.xfer32(d->ops.ctx, tx, &rx)) return TMAG5170_ERR_BUS;
    tmag5170_decode(rx, r);
    if (!r->crc_ok) return TMAG5170_ERR_CRC;
    if (!strict) return TMAG5170_OK;
    if (r->cfg_reset) return TMAG5170_ERR_RESET;
    if (r->prev_crc_err || r->alert || r->error_stat) return TMAG5170_ERR_STATUS;
    return TMAG5170_OK;
}

static tmag5170_err_t rd(tmag5170_t *d, uint8_t reg, bool strict, tmag5170_resp_t *r)
{
    return xfer(d, tmag5170_frame(true, reg, 0u), strict, r);
}

/* Write, then read back in the next frame. */
static tmag5170_err_t wr_verify(tmag5170_t *d, uint8_t reg, uint16_t v)
{
    tmag5170_resp_t r;
    tmag5170_err_t e = xfer(d, tmag5170_frame(false, reg, v), true, &r);
    if (e == TMAG5170_OK) e = rd(d, reg, true, &r);
    if (e == TMAG5170_OK && r.data != v) e = TMAG5170_ERR_READBACK;
    return e;
}

/* AFE_STATUS and SYS_STATUS judged by their data (the frames' own flags would only say "some flag"). */
static tmag5170_err_t check_status(tmag5170_t *d, bool running)
{
    tmag5170_resp_t afe, sys;
    tmag5170_err_t e = rd(d, TMAG5170_REG_AFE_STATUS, false, &afe);
    if (e == TMAG5170_OK) e = rd(d, TMAG5170_REG_SYS_STATUS, false, &sys);
    if (e != TMAG5170_OK) return e;
    if (afe.data & TMAG5170_AFE_CFG_RESET) return TMAG5170_ERR_RESET;
    if ((afe.data & TMAG5170_AFE_FAULTS) || (sys.data & TMAG5170_SYS_FAULTS)) return TMAG5170_ERR_DIAG;
    if (running && ((sys.data >> TMAG5170_SYS_OPSTAT_SHIFT) & TMAG5170_SYS_OPSTAT_MASK) != TMAG5170_OPSTAT_CONTINUOUS)
        return TMAG5170_ERR_DIAG;
    return TMAG5170_OK;
}

void tmag5170_attach(tmag5170_t *d, const tmag5170_ops_t *ops)
{
    memset(d, 0, sizeof *d);
    d->ops = *ops;
    d->last_err = TMAG5170_ERR_NOT_READY;
}

void tmag5170_invalidate(tmag5170_t *d)
{
    d->ready = false;
    d->init_tried = false; /* re-init at the next poll, not after the retry interval */
    d->have_count = false;
}

tmag5170_err_t tmag5170_init(tmag5170_t *d)
{
    tmag5170_resp_t r;
    d->ready = false;
    d->have_count = false;
    d->die_valid = false;
    d->n_init++;
    /* Configuration mode first (a re-init may find the part running), then clear the RC flags
     * (CFG_RESET after power-up, CRC_STAT/FRAME_STAT from anything before) and judge them afresh: the
     * power-up AFE diagnostic. */
    tmag5170_err_t e = xfer(d, tmag5170_frame(false, TMAG5170_REG_DEVICE_CONFIG, TMAG5170_DEVICE_CONFIG_IDLE), false, &r);
    if (e == TMAG5170_OK) e = rd(d, TMAG5170_REG_AFE_STATUS, false, &r);
    if (e == TMAG5170_OK) e = rd(d, TMAG5170_REG_SYS_STATUS, false, &r);
    if (e == TMAG5170_OK) e = check_status(d, false);
    /* An A1 with CRC on: an A2 has 3x the range (the scale below would be wrong) and CRC off would make
     * every check here meaningless. TEST_CONFIG is never written. */
    if (e == TMAG5170_OK) e = rd(d, TMAG5170_REG_TEST_CONFIG, true, &r);
    if (e == TMAG5170_OK && (r.data & (TMAG5170_TEST_VER_MASK | TMAG5170_TEST_CRC_DIS))) e = TMAG5170_ERR_VARIANT;
    /* U23 order: SENSOR_CONFIG, SYSTEM_CONFIG, DEVICE_CONFIG last (it starts continuous conversion). */
    if (e == TMAG5170_OK) e = wr_verify(d, TMAG5170_REG_SENSOR_CONFIG, TMAG5170_SENSOR_CONFIG);
    if (e == TMAG5170_OK) e = wr_verify(d, TMAG5170_REG_SYSTEM_CONFIG, TMAG5170_SYSTEM_CONFIG);
    if (e == TMAG5170_OK) e = wr_verify(d, TMAG5170_REG_DEVICE_CONFIG, TMAG5170_DEVICE_CONFIG_RUN);
    d->last_err = e;
    if (e != TMAG5170_OK) return e;
    d->ready = true;
    d->bad_run = 0;
    d->polls_since_diag = 0;
    return TMAG5170_OK;
}

tmag5170_err_t tmag5170_diag(tmag5170_t *d)
{
    tmag5170_err_t e = check_status(d, true);
    tmag5170_resp_t r;
    if (e == TMAG5170_OK) e = rd(d, TMAG5170_REG_TEMP_RESULT, true, &r);
    if (e == TMAG5170_OK) {
        float t = tmag5170_temp_c(r.data);
        if (t < TMAG5170_DIE_MIN_C || t > TMAG5170_DIE_MAX_C) {
            e = TMAG5170_ERR_DIAG;
        } else {
            d->die_c = t;
            d->die_valid = true;
        }
    }
    if (e != TMAG5170_OK) {
        d->die_valid = false;
        d->ready = false;
    }
    d->last_err = e;
    return e;
}

static bool saturated(uint16_t code)
{
    int32_t c = (int16_t)code;
    return c >= TMAG5170_SATURATION_CODE || c <= -TMAG5170_SATURATION_CODE;
}

tmag5170_err_t tmag5170_read_set(tmag5170_t *d, tmag5170_set_t *out)
{
    memset(out, 0, sizeof *out);
    out->err = TMAG5170_ERR_NOT_READY;
    if (!d->ready) return out->err;

    static const uint8_t REGS[4] = {TMAG5170_REG_CONV_STATUS, TMAG5170_REG_X_CH_RESULT,
                                    TMAG5170_REG_Y_CH_RESULT, TMAG5170_REG_Z_CH_RESULT};
    tmag5170_resp_t r[4];
    uint32_t t0 = d->ops.now_us ? d->ops.now_us(d->ops.ctx) : 0u;
    tmag5170_err_t e = TMAG5170_OK;
    for (unsigned i = 0; i < 4u && e == TMAG5170_OK; i++) e = rd(d, REGS[i], true, &r[i]);
    uint32_t t1 = d->ops.now_us ? d->ops.now_us(d->ops.ctx) : 0u;

    if (e == TMAG5170_OK && !(r[0].data & TMAG5170_CONV_RDY)) e = TMAG5170_ERR_NO_DATA;
    if (e == TMAG5170_OK && (r[0].data & TMAG5170_CONV_ALRT_STATUS)) e = TMAG5170_ERR_STATUS;
    if (e == TMAG5170_OK &&
        (r[1].set_count != r[0].set_count || r[2].set_count != r[0].set_count || r[3].set_count != r[0].set_count))
        e = TMAG5170_ERR_SET_COUNT;
    if (e == TMAG5170_OK && (uint32_t)(t1 - t0) > TMAG5170_SET_WINDOW_MAX_US) e = TMAG5170_ERR_SLOW;
    if (e == TMAG5170_OK) {
        bool stale = d->have_count && r[0].set_count == d->last_count;
        d->last_count = r[0].set_count;
        d->have_count = true;
        if (stale) e = TMAG5170_ERR_STALE;
    }
    if (e == TMAG5170_OK && (saturated(r[1].data) || saturated(r[2].data) || saturated(r[3].data)))
        e = TMAG5170_ERR_SATURATED;

    if (e == TMAG5170_ERR_RESET) d->ready = false;
    out->err = e;
    d->last_err = e;
    if (e != TMAG5170_OK) return e;
    out->valid = true;
    out->x_mt = tmag5170_code_to_mt(r[1].data);
    out->y_mt = tmag5170_code_to_mt(r[2].data);
    out->z_mt = tmag5170_code_to_mt(r[3].data);
    out->set_count = r[0].set_count;
    return TMAG5170_OK;
}

tmag5170_err_t tmag5170_poll(tmag5170_t *d, uint32_t now_ms, tmag5170_set_t *out)
{
    memset(out, 0, sizeof *out);
    if (!d->ready) {
        if (d->init_tried && (uint32_t)(now_ms - d->last_init_ms) < TMAG5170_REINIT_MS) {
            out->err = TMAG5170_ERR_NOT_READY;
            return out->err;
        }
        d->init_tried = true;
        d->last_init_ms = now_ms;
        tmag5170_err_t e = tmag5170_init(d);
        /* Ready: the first set is still converting. */
        out->err = e == TMAG5170_OK ? TMAG5170_ERR_NO_DATA : e;
        return out->err;
    }

    tmag5170_err_t e = tmag5170_read_set(d, out);
    /* A set boundary fell inside the four frames. The poll (5 ms) and the set period (1.25 ms, the
     * sensor's own oscillator) are close to phase-locked, so without a retry the same straddle would
     * repeat for many polls as the phase drifts; the boundary has just passed, so one immediate re-read
     * lands well inside the next set. */
    if (e == TMAG5170_ERR_SET_COUNT) {
        d->n_retry++;
        e = tmag5170_read_set(d, out);
    }
    if (e == TMAG5170_OK) {
        d->n_sets++;
        d->bad_run = 0;
    } else {
        d->n_bad++;
        if (++d->bad_run >= TMAG5170_REINIT_AFTER_BAD) {
            d->ready = false; /* 100 ms without a good set: start again from configuration mode */
            d->bad_run = 0;
        }
    }
    if (d->ready && ++d->polls_since_diag >= TMAG5170_DIAG_EVERY) {
        d->polls_since_diag = 0;
        tmag5170_err_t de = tmag5170_diag(d);
        if (de != TMAG5170_OK) {
            out->valid = false;
            out->err = de;
        }
    }
    /* Fell out of service (reset, diagnostic, 100 ms of bad sets): the first re-init is at the next
     * poll; only repeated failures wait TMAG5170_REINIT_MS. */
    if (!d->ready) d->init_tried = false;
    return out->err;
}
