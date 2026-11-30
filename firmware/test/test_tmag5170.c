/* TMAG5170A1 knob sensor (UI board U23): CRC, frames, init, the set acceptance rules, diagnostics.
 * The part is modelled at register level from SBASAF4 7.5.2 / 7.6: in-frame reads, SDI CRC check
 * (bad CRC: write ignored, CRC_STAT set, last SDO CRC bit inverted), RC status registers, SET_COUNT
 * from a fake microsecond clock (1.25 ms per set at 16x). Assertions are the oracle (-UNDEBUG). */
#include "tmag5170.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#define NEAR(a, b, tol) (fabs((double)(a) - (double)(b)) <= (tol))

/* ------------------------------------------------------------------ CRC: the datasheet's two forms */
static unsigned bit(uint32_t v, unsigned i) { return (v >> i) & 1u; }

/* Equations (10)-(13), SBASAF4 7.5.2.5: d = the 28 source bits followed by four zeros, crci = 1111. */
static uint8_t crc_equations(uint32_t frame)
{
    uint32_t d = frame & ~0xFu;
    const unsigned ci0 = 1, ci1 = 1, ci2 = 1, ci3 = 1;
    unsigned c0 = bit(d, 30) ^ bit(d, 26) ^ bit(d, 25) ^ bit(d, 24) ^ bit(d, 23) ^ bit(d, 21) ^ bit(d, 19) ^
                  bit(d, 18) ^ bit(d, 15) ^ bit(d, 11) ^ bit(d, 10) ^ bit(d, 9) ^ bit(d, 8) ^ bit(d, 6) ^
                  bit(d, 4) ^ bit(d, 3) ^ bit(d, 0) ^ ci2;
    unsigned c1 = bit(d, 31) ^ bit(d, 30) ^ bit(d, 27) ^ bit(d, 23) ^ bit(d, 22) ^ bit(d, 21) ^ bit(d, 20) ^
                  bit(d, 18) ^ bit(d, 16) ^ bit(d, 15) ^ bit(d, 12) ^ bit(d, 8) ^ bit(d, 7) ^ bit(d, 6) ^
                  bit(d, 5) ^ bit(d, 3) ^ bit(d, 1) ^ bit(d, 0) ^ ci2 ^ ci3;
    unsigned c2 = bit(d, 31) ^ bit(d, 28) ^ bit(d, 24) ^ bit(d, 23) ^ bit(d, 22) ^ bit(d, 21) ^ bit(d, 19) ^
                  bit(d, 17) ^ bit(d, 16) ^ bit(d, 13) ^ bit(d, 9) ^ bit(d, 8) ^ bit(d, 7) ^ bit(d, 6) ^
                  bit(d, 4) ^ bit(d, 2) ^ bit(d, 1) ^ ci0 ^ ci3;
    unsigned c3 = bit(d, 29) ^ bit(d, 25) ^ bit(d, 24) ^ bit(d, 23) ^ bit(d, 22) ^ bit(d, 20) ^ bit(d, 18) ^
                  bit(d, 17) ^ bit(d, 14) ^ bit(d, 10) ^ bit(d, 9) ^ bit(d, 8) ^ bit(d, 7) ^ bit(d, 5) ^
                  bit(d, 3) ^ bit(d, 2) ^ ci1;
    return (uint8_t)(c0 | (c1 << 1) | (c2 << 2) | (c3 << 3));
}

static void test_crc_matches_the_datasheet_example(void)
{
    /* SBASAF4 7.5.2.5 note: "To disable the CRC ... send the SPI SDI command x0F000407". */
    assert(tmag5170_crc4(0x0F000407u) == 0x7u);
    assert(tmag5170_crc4(0x0F000400u) == 0x7u); /* the low nibble is not part of the source */
}

static void test_crc_matches_the_datasheet_equations(void)
{
    uint32_t x = 0x12345678u;
    for (unsigned i = 0; i < 20000u; i++) {
        x = x * 1664525u + 1013904223u;
        assert(tmag5170_crc4(x) == crc_equations(x));
    }
    assert(tmag5170_crc4(0x00000000u) == crc_equations(0x00000000u));
    assert(tmag5170_crc4(0xFFFFFFF0u) == crc_equations(0xFFFFFFF0u));
}

static void test_frames_follow_figure_7_10(void)
{
    uint32_t f = tmag5170_frame(true, TMAG5170_REG_X_CH_RESULT, 0x0000u);
    assert((f >> 31) == 1u);                 /* read */
    assert(((f >> 24) & 0x7Fu) == 0x09u);    /* address */
    assert(((f >> 4) & 0xFu) == 0u);         /* CMD: no conversion start, STAT[2:0] = SET_COUNT */
    assert((f & 0xFu) == tmag5170_crc4(f));
    f = tmag5170_frame(false, TMAG5170_REG_DEVICE_CONFIG, 0x422Cu);
    assert((f >> 31) == 0u && ((f >> 24) & 0x7Fu) == 0u && ((f >> 8) & 0xFFFFu) == 0x422Cu);
    assert((f & 0xFu) == tmag5170_crc4(f));
    /* the datasheet's CRC-disable command is exactly what tmag5170_frame would build */
    assert(tmag5170_frame(false, TMAG5170_REG_TEST_CONFIG, 0x0004u) == 0x0F000407u);
}

static void test_decode_figure_7_11(void)
{
    uint32_t rx = 0x80000000u | 0x40000000u | 0x10000000u | (0xABCDu << 8) | 0x80u | (5u << 4);
    rx |= tmag5170_crc4(rx);
    tmag5170_resp_t r;
    tmag5170_decode(rx, &r);
    assert(r.crc_ok && r.prev_crc_err && r.cfg_reset && r.alert && r.error_stat);
    assert(r.set_count == 5u && r.data == 0xABCDu);
    tmag5170_decode(rx ^ 1u, &r);
    assert(!r.crc_ok);
}

static void test_field_and_temperature_scales(void)
{
    assert(NEAR(tmag5170_code_to_mt(0x4000u), 50.0, 1e-4));   /* code x 2 x 100 / 65536 */
    assert(NEAR(tmag5170_code_to_mt(0xC000u), -50.0, 1e-4));
    assert(NEAR(tmag5170_code_to_mt(0x8000u), -100.0, 1e-4));
    assert(NEAR(tmag5170_code_to_mt(1u), 100.0 / 32768.0, 1e-7));
    assert(NEAR(tmag5170_temp_c(17522u), 25.0, 1e-4));
    assert(NEAR(tmag5170_temp_c(17522u + 600u), 35.0, 1e-4));
}

/* ------------------------------------------------------------------ part model */
static struct {
    uint16_t reg[0x15];
    uint32_t now_us;
    uint32_t start_us;       /* continuous mode entered */
    bool running;
    bool prev_crc_err;
    uint16_t afe_stat, sys_rc; /* RC flags */
    uint16_t afe_sticky;       /* a fault that persists: re-asserted after every clearing read */
    uint8_t ver;
    bool crc_dis;
    bool frozen;             /* conversions stop (count and RDY stay) */
    uint8_t frozen_count;
    int16_t x, y, z;
    uint16_t temp;
    /* injection */
    int fail_xfer_at;        /* frame index that fails at the transport (-1 none) */
    int corrupt_rx_at;       /* frame index whose SDO CRC is broken */
    uint32_t force_rx;       /* if set, every SDO is this value (stuck bus) */
    bool force_rx_on;
    uint32_t us_per_frame;   /* clock advance per frame */
    int jump_at;             /* advance the clock by jump_us before this frame */
    uint32_t jump_us;
    int stuck_reg;           /* writes to this register are ignored (-1 none) */
    unsigned cfg_while_running; /* SENSOR/SYSTEM_CONFIG written outside configuration mode (U23) */
    unsigned frames;
    uint32_t tx_log[256];
    unsigned n_log;
} m;

static void model_power_up(void)
{
    memset(m.reg, 0, sizeof m.reg);
    m.reg[4] = m.reg[5] = m.reg[6] = 0x7D83u;
    m.reg[7] = 0x6732u;
    m.afe_stat = 0x8000u; /* CFG_RESET */
    m.sys_rc = 0;
    m.running = false;
    m.prev_crc_err = false;
    m.frozen = false;
}

static void model_reset(void)
{
    memset(&m, 0, sizeof m);
    model_power_up();
    m.fail_xfer_at = m.corrupt_rx_at = m.jump_at = m.stuck_reg = -1;
    m.us_per_frame = 40u;
    m.now_us = 1000000u;
    m.x = 0x2000; /* 25 mT */
    m.y = 0x2000;
    m.z = 0x3000;
    m.temp = 17522u + 600u; /* 35 C */
}

static uint8_t model_count(void)
{
    if (!m.running) return 0;
    if (m.frozen) return m.frozen_count;
    return (uint8_t)(((m.now_us - m.start_us) / 1250u) & 7u);
}

static bool model_rdy(void) { return m.running && (m.frozen || m.now_us - m.start_us >= 1250u); }

static uint16_t model_read(uint8_t a)
{
    switch (a) {
    case TMAG5170_REG_CONV_STATUS: {
        uint16_t v = (uint16_t)(model_count() << 4);
        if (model_rdy()) v |= 0x2000u | 0x0800u | 0x0700u;
        if (m.afe_stat & (TMAG5170_AFE_FAULTS | 0x8000u)) v |= 1u;
        if (m.sys_rc & TMAG5170_SYS_FAULTS) v |= 2u;
        return v;
    }
    case TMAG5170_REG_X_CH_RESULT: return model_rdy() ? (uint16_t)m.x : 0u;
    case TMAG5170_REG_Y_CH_RESULT: return model_rdy() ? (uint16_t)m.y : 0u;
    case TMAG5170_REG_Z_CH_RESULT: return model_rdy() ? (uint16_t)m.z : 0u;
    case TMAG5170_REG_TEMP_RESULT: return model_rdy() ? m.temp : 0u;
    case TMAG5170_REG_AFE_STATUS: { uint16_t v = m.afe_stat; m.afe_stat = m.afe_sticky; return v; }
    case TMAG5170_REG_SYS_STATUS: {
        uint16_t v = (uint16_t)(m.sys_rc | (((m.reg[0] >> 4) & 7u) << 8));
        m.sys_rc = 0;
        return v;
    }
    case TMAG5170_REG_TEST_CONFIG:
        return (uint16_t)(0xFFC0u | ((unsigned)m.ver << 4) | (m.crc_dis ? 4u : 0u));
    default: return a < 0x15u ? m.reg[a] : 0u;
    }
}

static void model_write(uint8_t a, uint16_t v)
{
    if ((int)a == m.stuck_reg) return;
    if ((a == TMAG5170_REG_SENSOR_CONFIG || a == TMAG5170_REG_SYSTEM_CONFIG) && ((m.reg[0] >> 4) & 7u) != 0u)
        m.cfg_while_running++;
    if (a == TMAG5170_REG_DEVICE_CONFIG) {
        unsigned mode = (v >> 4) & 7u;
        if (mode == 2u && !m.running) { m.running = true; m.start_us = m.now_us; }
        if (mode != 2u) m.running = false;
    }
    if (a == TMAG5170_REG_TEST_CONFIG) { m.crc_dis = (v & 4u) != 0; return; }
    if (a < 0x15u) m.reg[a] = v;
}

static bool model_xfer(void *ctx, uint32_t tx, uint32_t *rx)
{
    (void)ctx;
    int idx = (int)m.frames++;
    if (m.n_log < 256u) m.tx_log[m.n_log++] = tx;
    if (idx == m.jump_at) m.now_us += m.jump_us;
    m.now_us += m.us_per_frame;
    if (idx == m.fail_xfer_at) return false;
    bool crc_bad = (tx & 0xFu) != tmag5170_crc4(tx);
    bool read = (tx >> 31) != 0;
    uint8_t a = (uint8_t)((tx >> 24) & 0x7Fu);
    uint16_t data = 0;
    /* status as it stands when the frame starts (STAT[11:4] go out first) */
    uint32_t hi = 0;
    if (m.prev_crc_err) hi |= 0x80000000u;
    if (m.afe_stat & 0x8000u) hi |= 0x40000000u;
    if (m.afe_stat & (TMAG5170_AFE_FAULTS | 0x8000u)) hi |= 0x10000000u;
    if (m.sys_rc & TMAG5170_SYS_FAULTS) hi |= 0x20000000u;
    if (model_rdy()) hi |= 0x0F000000u;
    if (!crc_bad) {
        if (read) data = model_read(a);
        else model_write(a, (uint16_t)((tx >> 8) & 0xFFFFu));
    } else {
        m.sys_rc |= 0x1000u; /* CRC_STAT */
    }
    bool err = (m.afe_stat & (TMAG5170_AFE_FAULTS | 0x8000u)) || (m.sys_rc & TMAG5170_SYS_FAULTS);
    uint32_t out = hi | ((uint32_t)data << 8) | (err ? 0x80u : 0u) | ((uint32_t)model_count() << 4);
    out |= tmag5170_crc4(out);
    if (crc_bad) out ^= 1u; /* 7.5.2.5: last SDO CRC bit inverted */
    m.prev_crc_err = crc_bad;
    if (idx == m.corrupt_rx_at) out ^= 0x00010000u; /* a data bit flips on the wire */
    *rx = m.force_rx_on ? m.force_rx : out;
    return true;
}

static uint32_t model_now(void *ctx) { (void)ctx; return m.now_us; }

static tmag5170_t dev;
static void attach(void)
{
    tmag5170_ops_t ops = {.xfer32 = model_xfer, .now_us = model_now, .ctx = NULL};
    tmag5170_attach(&dev, &ops);
}

/* Init, then let one set complete. */
static void ready_device(void)
{
    model_reset();
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_OK);
    assert(dev.ready);
    m.now_us += 1300u;
}

/* ------------------------------------------------------------------ init */
static void test_init_writes_u23_words_in_config_mode_device_config_last(void)
{
    model_reset();
    attach();
    tmag5170_err_t e = tmag5170_init(&dev);
    printf("  init: %s after %u frames\n", tmag5170_err_name(e), m.frames);
    assert(e == TMAG5170_OK && dev.ready);
    assert(m.reg[TMAG5170_REG_SENSOR_CONFIG] == 0x01EAu);
    assert(m.reg[TMAG5170_REG_SYSTEM_CONFIG] == 0x0000u);
    assert(m.reg[TMAG5170_REG_DEVICE_CONFIG] == 0x422Cu);
    assert(!m.crc_dis);
    /* Order: DEVICE_CONFIG = config mode first, SENSOR and SYSTEM written while in config mode,
     * DEVICE_CONFIG = 0x422C last of the writes; TEST_CONFIG never written (CRC stays on). */
    int first_dev = -1, sensor = -1, system = -1, run = -1;
    for (unsigned i = 0; i < m.n_log; i++) {
        uint32_t t = m.tx_log[i];
        if (t >> 31) continue;
        uint8_t a = (uint8_t)((t >> 24) & 0x7Fu);
        uint16_t v = (uint16_t)(t >> 8);
        assert(a != TMAG5170_REG_TEST_CONFIG);
        if (a == 0 && v == 0x0000u && first_dev < 0) first_dev = (int)i;
        if (a == 1) sensor = (int)i;
        if (a == 2) system = (int)i;
        if (a == 0 && v == 0x422Cu) run = (int)i;
    }
    assert(first_dev >= 0 && first_dev < sensor && sensor < run && system < run && first_dev < system);
    assert(m.cfg_while_running == 0u);
    /* a re-init of a running part goes back to configuration mode before touching the configuration */
    m.now_us += 5000u;
    assert(tmag5170_init(&dev) == TMAG5170_OK && m.cfg_while_running == 0u);
    /* the power-up CFG_RESET flag has been read (cleared) */
    assert((m.afe_stat & 0x8000u) == 0u);
}

static void test_init_rejects_a2_variant_and_crc_disabled(void)
{
    model_reset();
    m.ver = 1u;
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_ERR_VARIANT && !dev.ready);
    model_reset();
    m.crc_dis = true;
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_ERR_VARIANT && !dev.ready);
}

static void test_init_detects_a_word_that_does_not_stick(void)
{
    model_reset();
    m.stuck_reg = TMAG5170_REG_SENSOR_CONFIG;
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_ERR_READBACK && !dev.ready);
}

static void test_init_fails_on_bus_and_crc_errors(void)
{
    model_reset();
    m.fail_xfer_at = 3;
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_ERR_BUS && !dev.ready);
    model_reset();
    m.corrupt_rx_at = 5;
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_ERR_CRC && !dev.ready);
}

static void test_init_fails_on_a_power_up_afe_fault(void)
{
    /* A persistent LDO fault: init's clearing read does not clear it, the power-up diagnostic sees it. */
    model_reset();
    m.afe_sticky = 0x0001u;
    m.afe_stat |= m.afe_sticky;
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_ERR_DIAG && !dev.ready);
}

static void test_stuck_miso_never_initialises(void)
{
    model_reset();
    m.force_rx_on = true;
    m.force_rx = 0xFFFFFFFFu;
    attach();
    assert(tmag5170_init(&dev) != TMAG5170_OK && !dev.ready);
    model_reset();
    m.force_rx_on = true;
    m.force_rx = 0x00000000u;
    attach();
    assert(tmag5170_init(&dev) != TMAG5170_OK && !dev.ready);
}

/* ------------------------------------------------------------------ sets */
static void test_a_clean_set_is_accepted_with_its_fields(void)
{
    ready_device();
    m.x = 0x2000;          /* 25 mT */
    m.y = (int16_t)0xE000; /* -25 mT */
    m.z = 0x1000;          /* 12.5 mT */
    tmag5170_set_t s;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_OK && s.valid);
    assert(NEAR(s.x_mt, 25.0, 1e-3) && NEAR(s.y_mt, -25.0, 1e-3) && NEAR(s.z_mt, 12.5, 1e-3));
    /* the four frames read CONV_STATUS first and the three results after it */
    unsigned n = m.n_log;
    assert(((m.tx_log[n - 4] >> 24) & 0x7Fu) == TMAG5170_REG_CONV_STATUS);
    assert(((m.tx_log[n - 3] >> 24) & 0x7Fu) == TMAG5170_REG_X_CH_RESULT);
    assert(((m.tx_log[n - 2] >> 24) & 0x7Fu) == TMAG5170_REG_Y_CH_RESULT);
    assert(((m.tx_log[n - 1] >> 24) & 0x7Fu) == TMAG5170_REG_Z_CH_RESULT);
}

static void test_a_set_boundary_inside_the_reads_is_rejected(void)
{
    ready_device();
    /* the next set completes between the Y and Z frames */
    uint32_t into = (m.now_us - m.start_us) % 1250u;
    m.jump_at = (int)m.frames + 3;
    m.jump_us = 1250u - into;
    tmag5170_set_t s;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_SET_COUNT && !s.valid);
    /* and also between CONV_STATUS and X */
    m.now_us += 5000u;
    into = (m.now_us - m.start_us) % 1250u;
    m.jump_at = (int)m.frames + 1;
    m.jump_us = 1250u - into;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_SET_COUNT && !s.valid);
}

static void test_a_slow_read_that_could_wrap_the_count_is_rejected(void)
{
    ready_device();
    tmag5170_set_t s;
    m.jump_at = (int)m.frames + 2;
    m.jump_us = 10000u; /* exactly 8 sets: the 3-bit count reads the same */
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_SLOW && !s.valid);
}

static void test_a_frozen_sensor_is_stale(void)
{
    ready_device();
    tmag5170_set_t s;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_OK);
    m.frozen = true;
    m.frozen_count = s.set_count; /* conversions stop: the count stays where the last set left it */
    m.now_us += 5000u;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_STALE && !s.valid);
}

static void test_no_data_before_the_first_set(void)
{
    model_reset();
    attach();
    assert(tmag5170_init(&dev) == TMAG5170_OK);
    m.now_us = m.start_us + 100u; /* first set not complete: RDY = 0 */
    tmag5170_set_t s;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_NO_DATA && !s.valid);
}

static void test_response_faults_reject_the_set(void)
{
    tmag5170_set_t s;
    /* CRC wrong on the X frame */
    ready_device();
    m.corrupt_rx_at = (int)m.frames + 1;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_CRC && !s.valid);
    /* transport failure */
    ready_device();
    m.fail_xfer_at = (int)m.frames + 2;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_BUS && !s.valid);
    /* PREV_CRC_STAT: the previous SDI frame was corrupted on the way in */
    ready_device();
    m.prev_crc_err = true;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_STATUS && !s.valid);
    /* ERROR_STAT / ALRT_STATUS: a fault flag became set (VCC under-voltage) */
    ready_device();
    m.sys_rc |= 0x0010u;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_STATUS && !s.valid);
    /* CFG_RESET: the sensor restarted */
    ready_device();
    model_power_up();
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_RESET && !s.valid);
    assert(!dev.ready);
}

static void test_a_saturated_axis_is_rejected(void)
{
    ready_device();
    tmag5170_set_t s;
    m.z = 32500;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_SATURATED && !s.valid);
    ready_device();
    m.x = -32500;
    assert(tmag5170_read_set(&dev, &s) == TMAG5170_ERR_SATURATED && !s.valid);
}

/* ------------------------------------------------------------------ diagnostics and the schedule */
static void test_diag_reads_temperature_and_checks_state(void)
{
    ready_device();
    assert(tmag5170_diag(&dev) == TMAG5170_OK);
    assert(dev.die_valid && NEAR(dev.die_c, 35.0, 1e-3));
    m.afe_stat = 0x0400u; /* Z hall diagnostic failed */
    assert(tmag5170_diag(&dev) == TMAG5170_ERR_DIAG);
    ready_device();
    m.sys_rc = 0x0800u; /* FRAME_STAT */
    assert(tmag5170_diag(&dev) == TMAG5170_ERR_DIAG);
    ready_device();
    m.reg[0] = 0x4210u; /* operating mode changed to stand-by behind our back */
    assert(tmag5170_diag(&dev) == TMAG5170_ERR_DIAG);
    ready_device();
    m.temp = 0u; /* -267 C: implausible */
    assert(tmag5170_diag(&dev) == TMAG5170_ERR_DIAG);
}

static void test_poll_schedule_inits_reads_and_runs_diag_once_a_second(void)
{
    model_reset();
    attach();
    tmag5170_set_t s;
    uint32_t t = 0;
    assert(tmag5170_poll(&dev, t, &s) != TMAG5170_ERR_NOT_READY); /* first poll runs init */
    assert(dev.ready && !s.valid);
    unsigned diag_reads = 0, ok = 0;
    for (unsigned i = 0; i < 400u; i++) {
        t += TMAG5170_POLL_MS;
        m.now_us += 5000u - 4u * m.us_per_frame;
        m.n_log = 0;
        if (tmag5170_poll(&dev, t, &s) == TMAG5170_OK) ok++;
        for (unsigned j = 0; j < m.n_log; j++)
            if (((m.tx_log[j] >> 24) & 0x7Fu) == TMAG5170_REG_AFE_STATUS) diag_reads++;
    }
    printf("  400 polls: %u sets accepted, %u AFE reads\n", ok, diag_reads);
    assert(ok == 400u);
    assert(diag_reads == 2u);
}

/* Put the next CONV_STATUS response `lead_us` before a set boundary (two or more sets from now). */
static void align_before_boundary(uint32_t lead_us)
{
    uint32_t k = (m.now_us - m.start_us) / 1250u + 2u;
    m.now_us = m.start_us + k * 1250u - lead_us - m.us_per_frame; /* the model adds one frame first */
}

/* The 5 ms poll and the 1.25 ms set period are near phase-locked, so a straddle repeats poll after poll.
 * Every poll here is aligned so that a boundary falls between the CONV_STATUS and X frames; the re-read
 * must turn every one into an accepted set. */
static void test_phase_locked_boundary_straddle_is_retried(void)
{
    model_reset();
    attach();
    tmag5170_set_t s;
    uint32_t t = 0;
    tmag5170_poll(&dev, t, &s);
    unsigned ok = 0;
    for (unsigned i = 0; i < 100u; i++) {
        align_before_boundary(20u);
        uint32_t before = dev.n_retry;
        if (tmag5170_poll(&dev, t += 5u, &s) == TMAG5170_OK) ok++;
        assert(dev.n_retry == before + 1u); /* every poll straddled */
    }
    assert(ok == 100u);
}

static void test_poll_reinits_after_a_sensor_reset_and_rate_limits_retries(void)
{
    ready_device();
    tmag5170_set_t s;
    uint32_t t = 1000u;
    model_power_up(); /* the tab browned out */
    assert(tmag5170_poll(&dev, t, &s) == TMAG5170_ERR_RESET && !dev.ready);
    /* the first re-init is at the next poll */
    tmag5170_poll(&dev, t += 5u, &s);
    assert(dev.ready && m.reg[0] == 0x422Cu);
    /* a re-init that fails is retried only every TMAG5170_REINIT_MS */
    model_power_up();
    m.stuck_reg = TMAG5170_REG_SENSOR_CONFIG;
    assert(tmag5170_poll(&dev, t += 5u, &s) == TMAG5170_ERR_RESET);
    assert(tmag5170_poll(&dev, t += 5u, &s) == TMAG5170_ERR_READBACK);
    unsigned frames = m.frames;
    uint32_t failed_at = t;
    for (; t + 5u - failed_at < TMAG5170_REINIT_MS;) {
        assert(tmag5170_poll(&dev, t += 5u, &s) == TMAG5170_ERR_NOT_READY);
        assert(m.frames == frames); /* no bus traffic while waiting */
    }
    m.stuck_reg = -1;
    tmag5170_poll(&dev, t += 5u, &s);
    assert(dev.ready && m.frames > frames);
}

static void test_poll_reinits_after_twenty_bad_sets(void)
{
    ready_device();
    tmag5170_set_t s;
    uint32_t t = 0;
    m.prev_crc_err = true; /* model: every response flags PREV_CRC (sticky in this test) */
    for (unsigned i = 0; i < TMAG5170_REINIT_AFTER_BAD; i++) {
        t += 5u;
        m.now_us += 5000u;
        m.prev_crc_err = true;
        tmag5170_poll(&dev, t, &s);
        assert(!s.valid);
        if (i + 1u < TMAG5170_REINIT_AFTER_BAD) assert(dev.ready);
    }
    assert(!dev.ready);
}

static void test_invalidate_forces_reinit(void)
{
    ready_device();
    tmag5170_invalidate(&dev);
    assert(!dev.ready);
    tmag5170_set_t s;
    unsigned n = m.frames;
    tmag5170_poll(&dev, 50000u, &s);
    assert(dev.ready && m.frames > n);
}

int main(void)
{
    test_crc_matches_the_datasheet_example();
    test_crc_matches_the_datasheet_equations();
    test_frames_follow_figure_7_10();
    test_decode_figure_7_11();
    test_field_and_temperature_scales();
    test_init_writes_u23_words_in_config_mode_device_config_last();
    test_init_rejects_a2_variant_and_crc_disabled();
    test_init_detects_a_word_that_does_not_stick();
    test_init_fails_on_bus_and_crc_errors();
    test_init_fails_on_a_power_up_afe_fault();
    test_stuck_miso_never_initialises();
    test_a_clean_set_is_accepted_with_its_fields();
    test_a_set_boundary_inside_the_reads_is_rejected();
    test_a_slow_read_that_could_wrap_the_count_is_rejected();
    test_a_frozen_sensor_is_stale();
    test_no_data_before_the_first_set();
    test_response_faults_reject_the_set();
    test_a_saturated_axis_is_rejected();
    test_diag_reads_temperature_and_checks_state();
    test_poll_schedule_inits_reads_and_runs_diag_once_a_second();
    test_phase_locked_boundary_straddle_is_retried();
    test_poll_reinits_after_a_sensor_reset_and_rate_limits_retries();
    test_poll_reinits_after_twenty_bad_sets();
    test_invalidate_forces_reinit();
    printf("tmag5170: all tests passed\n");
    return 0;
}
