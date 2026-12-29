/* UI board Rev 2 transport (zapote/ui-board DECISIONS U20, U21): the GP map, expander configuration,
 * the qualified chip-select sequence and expander-reset detection.
 *
 * Model: MCP23S08 registers (IODIR reset 0xFF, OLAT reset 0x00, GPPU), pin level = pull-up (1) while
 * an input, OLAT while an output (R26 on GP3 and R17 on GP7 hold the request lines high, U20); the
 * qualification gates CS_dev# = GPx OR NAND(CS_EXP#, CS_OLED#). Every model event checks the U20/U21
 * invariants: GP3 and GP7 never low together, a GP low only while the UI bus is locked, the buzzer
 * pin (GP6) never changes inside a qualified transfer, a raw frame only with exactly its own device
 * selected and >= 1 us after the select settled. */
#include <stdint.h>
#include "ui_board_map.h"
#include "ui_qual.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static struct {
    uint8_t iodir, olat, gppu, iocon, ipol;
    bool locked;
    bool dead;               /* no board: MISO pulled up, every read 0xFF, writes lost */
    int fail_write_at, fail_xfer, fail_lock;
    unsigned n_writes;
    /* event trace */
    uint8_t w_reg[64], w_val[64];
    unsigned n_w;
    unsigned xfers, xfer_bits;
    ui_qual_dev_t xfer_dev_selected; /* device seen selected during the raw frame */
    uint32_t us_since_select;        /* delay accumulated since the last OLAT change */
    uint32_t us_before_release;      /* delay between the raw frame and the next OLAT write */
    bool xfer_done;
    int gp6_watch;                   /* -1 = not watching, else the level GP6 must keep */
    unsigned violations;
    uint8_t min_iodir_seen;
} x;

static unsigned pin(unsigned gp)
{
    if (x.iodir & (1u << gp)) return 1u; /* input: board pull-up */
    return (x.olat >> gp) & 1u;
}

static void check_invariants(const char *where)
{
    if (!pin(3) + !pin(5) + !pin(7) > 1) { printf("  VIOLATION %s: two of GP3, GP5, GP7 low together\n", where); x.violations++; }
    if ((!pin(3) || !pin(5) || !pin(7)) && !x.locked) { printf("  VIOLATION %s: GP low outside the lock\n", where); x.violations++; }
    if (x.gp6_watch >= 0 && (int)pin(6) != x.gp6_watch) { printf("  VIOLATION %s: buzzer changed\n", where); x.violations++; }
}

static bool m_lock(void *c) { (void)c; if (x.fail_lock) return false; assert(!x.locked); x.locked = true; return true; }
static void m_unlock(void *c) { (void)c; assert(x.locked); x.locked = false; }

static bool m_write(void *c, uint8_t reg, uint8_t v)
{
    (void)c;
    unsigned i = x.n_writes++;
    if (!x.locked) { printf("  VIOLATION expander write outside the lock\n"); x.violations++; }
    if ((int)i == x.fail_write_at) return false;
    if (x.dead) return true;
    if (x.n_w < 64u) { x.w_reg[x.n_w] = reg; x.w_val[x.n_w] = v; x.n_w++; }
    if (reg == MCP23S08_OLAT && x.xfer_done) x.xfer_done = false;
    switch (reg) {
    case MCP23S08_IODIR: x.iodir = v; break;
    case MCP23S08_OLAT: x.olat = v; break;
    case MCP23S08_GPPU: x.gppu = v; break;
    case MCP23S08_IOCON: x.iocon = v; break;
    case MCP23S08_IPOL: x.ipol = v; break;
    default: break;
    }
    x.us_since_select = 0;
    check_invariants("exp_write");
    return true;
}

static bool m_read(void *c, uint8_t reg, uint8_t *v)
{
    (void)c;
    if (x.dead) { *v = 0xFFu; return true; }
    switch (reg) {
    case MCP23S08_IODIR: *v = x.iodir; break;
    case MCP23S08_OLAT: *v = x.olat; break;
    case MCP23S08_GPPU: *v = x.gppu; break;
    case MCP23S08_GPIO: *v = 0xFFu; break;
    default: *v = 0; break;
    }
    return true;
}

static bool m_xfer(void *c, const uint8_t *tx, uint8_t *rx, unsigned bits)
{
    (void)c;
    (void)tx;
    x.xfers++;
    x.xfer_bits = bits;
    if (!x.locked) { printf("  VIOLATION raw frame without the lock\n"); x.violations++; }
    /* CS_EXP# and CS_OLED# are both high during a raw frame: CS_dev# = GPx */
    bool tmag = pin(3) == 0, tmp = pin(7) == 0, food = pin(5) == 0;
    if (tmag + tmp + food != 1) { printf("  VIOLATION raw frame with %d selected\n", tmag + tmp + food); x.violations++; }
    x.xfer_dev_selected = tmag ? UI_QUAL_TMAG5170 : tmp ? UI_QUAL_TMP122 : UI_QUAL_FOOD;
    if (x.us_since_select < 1u) { printf("  VIOLATION raw frame < 1 us after select\n"); x.violations++; }
    for (unsigned i = 0; i < bits / 8u; i++) rx[i] = (uint8_t)(0xA0u + i);
    x.xfer_done = true;
    x.us_before_release = 0;
    return !x.fail_xfer;
}

static void m_delay(void *c, uint32_t us)
{
    (void)c;
    x.us_since_select += us;
    if (x.xfer_done) x.us_before_release += us;
}

static const ui_qual_ops_t OPS = {.bus_lock = m_lock, .bus_unlock = m_unlock, .exp_write = m_write,
                                  .exp_read = m_read, .xfer_nocs = m_xfer, .delay_us = m_delay, .ctx = NULL};

static void model_reset(void)
{
    memset(&x, 0, sizeof x);
    x.iodir = 0xFFu; /* MCP23S08 POR */
    x.olat = 0x00u;
    x.fail_write_at = -1;
    x.gp6_watch = -1;
}

/* Configured board, buzzer `buzz`. */
static void configured(bool buzz)
{
    model_reset();
    assert(ui_qual_exp_configure(&OPS));
    x.olat = (uint8_t)(UI_EXP_OLAT_IDLE | (buzz ? UI_BIT_BUZZER : 0u));
    x.n_w = 0;
    x.n_writes = 0;
}

/* ------------------------------------------------------------------ map (U20, U21) */
static void test_rev2_gp_map(void)
{
    assert(UI_BIT_BTN_START == 0x01u && UI_BIT_BTN_STOP == 0x02u && UI_BIT_BTN_BACK == 0x04u);
    assert(UI_BIT_TMAG_CS == 0x08u && UI_BIT_TMAG_ALERT == 0x10u && UI_BIT_FOOD_CS == 0x20u);
    assert(UI_BIT_BUZZER == 0x40u && UI_BIT_TMP_CS == 0x80u);
    assert(UI_EXP_OLAT_IDLE == 0xA8u);
    assert(UI_EXP_IODIR == 0x17u);
    assert(UI_EXP_GPPU == 0x17u); /* GP0-2, GP4 pulled up (inputs); never the outputs */
    assert((UI_EXP_GPPU & ~UI_EXP_IODIR) == 0u);
    assert((UI_EXP_GPPU & (UI_BIT_BTN_START | UI_BIT_BTN_STOP | UI_BIT_BTN_BACK)) ==
           (UI_BIT_BTN_START | UI_BIT_BTN_STOP | UI_BIT_BTN_BACK));
}

static void test_bus_timing_constants(void)
{
    /* U21 item 2: CS_EXP# held >= 600 ns after the last clock (TGPOV 500 ns). */
    assert(UI_EXP_CS_POSTTRANS_CYCLES >= 3);
    assert((double)UI_EXP_CS_POSTTRANS_CYCLES * 1e9 / (double)UI_EXP_SPI_CLOCK_HZ >= 600.0);
    assert(UI_EXP_SPI_CLOCK_HZ <= 5000000);
    /* U22: sensor frames at <= 2.5 MHz (1 MHz first); the TMP122 shares the device (<= 5 MHz). */
    assert(UI_QUAL_SPI_CLOCK_HZ <= 2500000 && UI_QUAL_SPI_CLOCK_HZ <= 5000000);
    assert(UI_QUAL_SETTLE_US >= 1u);
}

/* ------------------------------------------------------------------ configuration (U21 item 1) */
static void test_configure_writes_olat_before_iodir_and_no_cs_glitches(void)
{
    model_reset();
    /* every intermediate state is checked: GP3/GP7 never low */
    bool ok = ui_qual_exp_configure(&OPS);
    assert(ok && x.violations == 0u);
    int i_olat = -1, i_iodir = -1;
    for (unsigned i = 0; i < x.n_w; i++) {
        if (x.w_reg[i] == MCP23S08_OLAT && i_olat < 0) i_olat = (int)i;
        if (x.w_reg[i] == MCP23S08_IODIR && i_iodir < 0) i_iodir = (int)i;
    }
    assert(i_olat >= 0 && i_iodir > i_olat);
    assert(x.w_val[i_olat] == 0xA8u); /* idle, buzzer off */
    assert(x.iodir == 0x17u && x.olat == 0xA8u && x.gppu == UI_EXP_GPPU);
    assert(pin(3) == 1u && pin(7) == 1u);
    assert(pin(6) == 0u); /* the buzzer output starts off: OLAT bit 6 was 0 before IODIR */
    assert(!x.locked);
}

static void test_configure_reports_an_absent_board(void)
{
    model_reset();
    x.dead = true;
    assert(!ui_qual_exp_configure(&OPS));
    assert(!x.locked);
}

static void test_configure_never_drives_a_cs_low_even_from_a_stale_olat(void)
{
    /* a reset after which OLAT read 0x00 and IODIR 0xFF: the worst start */
    model_reset();
    x.gp6_watch = -1;
    assert(ui_qual_exp_configure(&OPS));
    assert(x.violations == 0u);
}

/* ------------------------------------------------------------------ qualified transfer (U21) */
static void test_tmag_frame_is_32_bits_with_only_gp3_low(void)
{
    for (int buzz = 0; buzz <= 1; buzz++) {
        configured(buzz != 0);
        x.gp6_watch = buzz;
        uint8_t tx[4] = {0x89, 0, 0, 0}, rx[4] = {0};
        assert(ui_qual_transfer(&OPS, UI_QUAL_TMAG5170, buzz != 0, tx, rx));
        assert(x.violations == 0u);
        assert(x.xfers == 1u && x.xfer_bits == 32u && x.xfer_dev_selected == UI_QUAL_TMAG5170);
        assert(rx[0] == 0xA0u && rx[3] == 0xA3u);
        /* exactly two OLAT writes: select (GP3 low, buzzer kept) then release (both high, buzzer kept) */
        assert(x.n_w == 2u && x.w_reg[0] == MCP23S08_OLAT && x.w_reg[1] == MCP23S08_OLAT);
        assert(x.w_val[0] == (uint8_t)(0xA0u | (buzz ? 0x40u : 0u)));
        assert(x.w_val[1] == (uint8_t)(0xA8u | (buzz ? 0x40u : 0u)));
        assert(x.us_before_release >= 1u);
        assert(!x.locked && pin(3) == 1u && pin(7) == 1u);
    }
}

static void test_tmp122_frame_is_16_bits_with_only_gp7_low(void)
{
    for (int buzz = 0; buzz <= 1; buzz++) {
        configured(buzz != 0);
        x.gp6_watch = buzz;
        uint8_t tx[2] = {0, 0}, rx[2] = {0};
        assert(ui_qual_transfer(&OPS, UI_QUAL_TMP122, buzz != 0, tx, rx));
        assert(x.violations == 0u);
        assert(x.xfers == 1u && x.xfer_bits == 16u && x.xfer_dev_selected == UI_QUAL_TMP122);
        assert(x.w_val[0] == (uint8_t)(0x28u | (buzz ? 0x40u : 0u)));
        assert(x.w_val[1] == (uint8_t)(0xA8u | (buzz ? 0x40u : 0u)));
        assert(!x.locked && pin(3) == 1u && pin(7) == 1u);
    }
}

static void test_select_values_are_mutually_exclusive(void)
{
    for (int b = 0; b <= 1; b++) {
        uint8_t t = ui_qual_olat_select(UI_QUAL_TMAG5170, b != 0);
        uint8_t p = ui_qual_olat_select(UI_QUAL_TMP122, b != 0);
        assert((t & 0xA8u) == 0xA0u && (p & 0xA8u) == 0x28u);
        assert(((t >> 6) & 1u) == (unsigned)b && ((p >> 6) & 1u) == (unsigned)b);
        assert((t & 0x17u) == 0u && (p & 0x17u) == 0u); /* input bits stay 0 in OLAT */
        assert(ui_qual_olat_idle(b != 0) == (uint8_t)(0xA8u | (b ? 0x40u : 0u)));
        /* an unknown device selects nothing */
        assert(ui_qual_olat_select(UI_QUAL_N, b != 0) == ui_qual_olat_idle(b != 0));
    }
    assert(ui_qual_frame_bits(UI_QUAL_TMAG5170) == 32u && ui_qual_frame_bits(UI_QUAL_TMP122) == 16u);
    assert(ui_qual_frame_bits(UI_QUAL_N) == 0u);
}

static void test_failed_select_write_still_releases_and_skips_the_frame(void)
{
    configured(false);
    x.fail_write_at = 0;
    uint8_t tx[4] = {0}, rx[4] = {0};
    assert(!ui_qual_transfer(&OPS, UI_QUAL_TMAG5170, false, tx, rx));
    assert(x.xfers == 0u);
    assert(x.n_w == 1u && x.w_reg[0] == MCP23S08_OLAT && x.w_val[0] == 0xA8u); /* release attempted */
    assert(!x.locked && x.violations == 0u);
}

static void test_failed_frame_still_releases(void)
{
    configured(true);
    x.fail_xfer = 1;
    uint8_t tx[2] = {0}, rx[2] = {0};
    assert(!ui_qual_transfer(&OPS, UI_QUAL_TMP122, true, tx, rx));
    assert(x.n_w == 2u && x.w_val[1] == 0xE8u);
    assert(!x.locked && pin(7) == 1u && x.violations == 0u);
}

static void test_failed_release_is_reported(void)
{
    configured(false);
    x.fail_write_at = 1;
    uint8_t tx[4] = {0}, rx[4] = {0};
    assert(!ui_qual_transfer(&OPS, UI_QUAL_TMAG5170, false, tx, rx));
    assert(!x.locked);
}

static void test_no_lock_or_unknown_device_touches_nothing(void)
{
    configured(false);
    x.fail_lock = 1;
    uint8_t tx[4] = {0}, rx[4] = {0};
    assert(!ui_qual_transfer(&OPS, UI_QUAL_TMAG5170, false, tx, rx));
    assert(x.n_writes == 0u && x.xfers == 0u);
    configured(false);
    assert(!ui_qual_transfer(&OPS, UI_QUAL_N, false, tx, rx));
    assert(x.n_writes == 0u && x.xfers == 0u && !x.locked);
}

/* ------------------------------------------------------------------ expander reset (U21 item 8) */
static void test_reset_needs_two_consecutive_mismatches(void)
{
    ui_exp_watch_t w = {0};
    assert(ui_exp_watch_step(&w, true, 0x17u) == UI_EXP_FINE);
    assert(ui_exp_watch_step(&w, true, 0xFFu) == UI_EXP_SUSPECT);
    assert(ui_exp_watch_step(&w, true, 0x17u) == UI_EXP_FINE); /* a one-off bad read */
    assert(ui_exp_watch_step(&w, true, 0xFFu) == UI_EXP_SUSPECT);
    assert(ui_exp_watch_step(&w, false, 0x00u) == UI_EXP_SUSPECT); /* failed read: neutral */
    assert(ui_exp_watch_step(&w, true, 0xFFu) == UI_EXP_RESET);
    assert(w.mismatches == 0u);
    assert(ui_exp_watch_step(&w, true, 0xFFu) == UI_EXP_SUSPECT);
    /* the values before panel R2 are mismatches too */
    ui_exp_watch_t w2 = {0}, w3 = {0};
    assert(ui_exp_watch_step(&w3, true, 0x37u) == UI_EXP_SUSPECT);
    assert(ui_exp_watch_step(&w2, true, 0x3Fu) == UI_EXP_SUSPECT);
}

static void test_reset_recovery_restores_both_selects_high(void)
{
    configured(true);
    /* power blip: registers back to POR */
    x.iodir = 0xFFu;
    x.olat = 0x00u;
    ui_exp_watch_t w = {0};
    uint8_t v;
    m_read(NULL, MCP23S08_IODIR, &v);
    assert(ui_exp_watch_step(&w, true, v) == UI_EXP_SUSPECT);
    m_read(NULL, MCP23S08_IODIR, &v);
    assert(ui_exp_watch_step(&w, true, v) == UI_EXP_RESET);
    x.violations = 0;
    assert(ui_qual_exp_configure(&OPS));
    assert(x.violations == 0u && x.iodir == 0x17u && pin(5) == 1u && pin(3) == 1u && pin(7) == 1u && pin(6) == 0u);
}

/* ------------------------------------------------------------------ the food probe's converter (panel R2, U11) */
#include "max31865.h"
#include "rtd_food_service.h"
static bool m_food_dead;       /* U11 answers nothing: its data line reads high */
static uint8_t m_cfg, m_fault;
static uint16_t m_code;
static bool m_buzz;
static bool f_select(void *c, bool sel) { (void)c; return ui_qual_food_select(&OPS, sel, m_buzz); }
static bool f_xfer(void *c, const uint8_t *tx, uint8_t *rx, size_t n)
{
    bool ok = m_xfer(c, tx, rx, 8u * (unsigned)n);
    assert(x.xfer_dev_selected == UI_QUAL_FOOD && n >= 2 && n <= 4);
    if (tx[0] & 0x80u) { if (tx[0] == 0x80u) { m_cfg = tx[1]; if (tx[1] == MAX31865_CONFIG_MANUAL_STEP2) m_cfg = MAX31865_CONFIG_BIAS_ON; } return ok; }
    for (size_t i = 1; i < n; i++) {
        uint8_t reg = (uint8_t)(tx[0] + i - 1);
        uint16_t w = (uint16_t)(m_code << 1);
        rx[i] = m_food_dead ? 0xFFu : reg == 0u ? m_cfg : reg == 1u ? (uint8_t)(w >> 8) : reg == 2u ? (uint8_t)w : reg == 7u ? m_fault : 0u;
    }
    return ok;
}
static const rtd_food_link_t FLINK = {.bus_lock = m_lock, .bus_unlock = m_unlock, .select = f_select, .xfer = f_xfer};
static float food_run(rtd_food_service_t *s, uint64_t *now, unsigned ms, rtd_food_state_t *st)
{
    float t;
    for (unsigned i = 0; i < ms; i++, *now += 1000u) {
        unsigned was = x.xfers;
        rtd_food_service_tick(s, *now);
        assert(x.xfers - was <= 1u && !x.locked && x.violations == 0u);  /* one hold a pass, and the buttons' next read finds the bus free */
        assert(pin(3) == 1u && pin(5) == 1u && pin(7) == 1u);
        assert(pin(6) == (m_buzz ? 1u : 0u));                            /* the buzzer does not click */
    }
    *st = rtd_food_service_state(s, &t);
    return t;
}
static void test_food_probe_through_the_panel(void)
{
    for (int b = 0; b <= 1; b++) {
        assert(ui_qual_olat_select(UI_QUAL_FOOD, b != 0) == (uint8_t)(0x88u | (b ? 0x40u : 0u)));
        configured(b != 0);
        m_buzz = b != 0;
        x.gp6_watch = b;
        m_food_dead = false; m_fault = 0;
        rtd_food_params_t p;
        rtd_food_default_params(&p);
        p.lead_ohm = RTD_FOOD_PANEL_LEAD_OHM;
        const double r = 1385.055 + 0.16, q = r * (1.0 / 4300.0 + 1.0 / 1.0e6);  /* 100 C at the tip, IEC 60751, and the cable */
        m_code = (uint16_t)(q * 32768.0 + 0.5);
        rtd_food_service_t s;
        rtd_food_service_init(&s, &FLINK, &p);
        uint64_t now = 1000000u;
        rtd_food_state_t st;
        float t = food_run(&s, &now, 1000u, &st);
        assert(st == RTD_FOOD_OK && t > 99.95f && t < 100.05f);
        unsigned n = x.xfers;
        (void)food_run(&s, &now, 1000u, &st);
        assert(x.xfers - n == 5u);                                       /* five readings a second */
        m_fault = MAX31865_FAULT_REFIN_HIGH; m_code = 0x7FFFu;           /* pulled out */
        t = food_run(&s, &now, 3000u, &st);
        assert(st == RTD_FOOD_UNPLUGGED && t != t && rtd_food_fault_word(st) == NULL);
        m_fault = 0; m_code = 3000u;                                     /* a thermocouple or a short */
        (void)food_run(&s, &now, 3000u, &st);
        assert(st == RTD_FOOD_OPEN_LEAD && !strcmp(rtd_food_fault_word(st), "WRONG OR BROKEN PROBE") && strlen(rtd_food_fault_word(st)) <= 21);
        m_food_dead = true;
        t = food_run(&s, &now, 3000u, &st);
        assert(st != RTD_FOOD_OK && t != t);
        m_food_dead = false; m_code = 11600u;                            /* it comes back by itself */
        (void)food_run(&s, &now, 3000u, &st);
        assert(st == RTD_FOOD_OK);
        /* The ice point. */
        float k = -1.0f;
        assert(rtd_food_ice_offset(&p, 0.8f, &k) && k > 0.79f && k < 0.81f);
        p.ice_offset_k = k;
        assert(rtd_food_ice_offset(&p, 0.0f, &k) && k > 0.79f && k < 0.81f); /* asked for twice: the same */
        assert(!rtd_food_ice_offset(&p, 5.0f, &k) && !rtd_food_ice_offset(&p, 20.0f, &k) && !rtd_food_ice_offset(&p, 0.0f / 0.0f, &k));
    }
}

/* No START before START, STOP and BACK were all seen up once. */
static void test_a_held_button_is_not_released(void)
{
    for (unsigned in = 0; in < 256u; in++) {
        bool up = (in & 1u) && (in & 2u) && (in & 4u);
        assert(ui_controls_released((uint8_t)in, false) == up && !ui_controls_released((uint8_t)in, true));
    }
}

int main(void)
{
    test_a_held_button_is_not_released();
    test_food_probe_through_the_panel();
    test_rev2_gp_map();
    test_bus_timing_constants();
    test_configure_writes_olat_before_iodir_and_no_cs_glitches();
    test_configure_reports_an_absent_board();
    test_configure_never_drives_a_cs_low_even_from_a_stale_olat();
    test_tmag_frame_is_32_bits_with_only_gp3_low();
    test_tmp122_frame_is_16_bits_with_only_gp7_low();
    test_select_values_are_mutually_exclusive();
    test_failed_select_write_still_releases_and_skips_the_frame();
    test_failed_frame_still_releases();
    test_failed_release_is_reported();
    test_no_lock_or_unknown_device_touches_nothing();
    test_reset_needs_two_consecutive_mismatches();
    test_reset_recovery_restores_both_selects_high();
    printf("ui_qual: all tests passed\n");
    return 0;
}
