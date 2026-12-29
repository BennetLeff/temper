/* Integrated controller pin map (layout L2 + L3 blower lines): the table, the boot sequence, RUN_EN,
 * the strap rules, the UART0 console rule and the TCA9555 plan. Assertions are the oracle (built
 * with -UNDEBUG). The map itself is cross-checked against the controller ato by
 * firmware/tools/check_controller_pinmap.py (pytest: firmware/tools/test_check_controller_pinmap.py).
 *
 * Strap rules are restated here from the ESP32-S3 datasheet (Table 2-1/2-2, "Strapping Pins")
 * rather than taken from the firmware, so the table is checked against an independent copy. */
#include "controller_board.h"
#include "n21_pins.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#ifndef SDKCONFIG_DEFAULTS_PATH
#error "SDKCONFIG_DEFAULTS_PATH must point at firmware/sdkconfig.defaults"
#endif

static unsigned tests;
#define TEST(fn) do { fn(); tests++; printf("PASS %s\n", #fn); } while (0)

/* ------------------------------------------------------------------ recording GPIO fake */
typedef struct { int gpio; char op; int arg; ctrl_pull_t pull; } op_t; /* op: 'L' level, 'C' config */
static op_t ops_log[128];
static unsigned n_ops;
static int level[49];
static bool fail_gpio[49];

static bool f_set(void *c, int gpio, int lvl)
{
    (void)c;
    assert(n_ops < 128);
    ops_log[n_ops++] = (op_t){gpio, 'L', lvl, CTRL_PULL_NONE};
    if (fail_gpio[gpio]) return false;
    level[gpio] = lvl;
    return true;
}
static bool f_cfg(void *c, int gpio, bool output, ctrl_pull_t pull)
{
    (void)c;
    assert(n_ops < 128);
    ops_log[n_ops++] = (op_t){gpio, 'C', output, pull};
    return !fail_gpio[gpio];
}
static const ctrl_gpio_ops_t OPS = {.set_level = f_set, .config = f_cfg, .ctx = NULL};
static void fake_reset(void)
{
    n_ops = 0;
    memset(level, 0, sizeof level);
    memset(fail_gpio, 0, sizeof fail_gpio);
    for (int g = 0; g < 49; g++) level[g] = -1; /* unknown until written */
}

/* ------------------------------------------------------------------ map */
static bool module_gpio(int g)
{
    /* ESP32-S3-WROOM-1U-N8 pins: GPIO0-21 and 35-48. 26-32 are the in-package flash; 22-25
     * do not exist; 33/34 are not on the module's pads. */
    return (g >= 0 && g <= 21) || (g >= 35 && g <= 48);
}

static void test_no_duplicate_gpio_or_net(void)
{
    for (size_t i = 0; i < ctrl_pins_count; i++) {
        assert(module_gpio(ctrl_pins[i].gpio));
        for (size_t j = i + 1; j < ctrl_pins_count; j++) {
            if (ctrl_pins[i].gpio == ctrl_pins[j].gpio)
                printf("duplicate GPIO%d: %s / %s\n", ctrl_pins[i].gpio, ctrl_pins[i].net, ctrl_pins[j].net);
            assert(ctrl_pins[i].gpio != ctrl_pins[j].gpio);
            assert(strcmp(ctrl_pins[i].net, ctrl_pins[j].net) != 0);
        }
    }
    /* Every module GPIO is used on this board: there is no spare pin to move anything to. */
    unsigned module = 0;
    for (int g = 0; g < 49; g++) module += module_gpio(g);
    assert(ctrl_pins_count == module);
}

static void test_expander_bits_unique(void)
{
    const int bits[] = {CTRL_EXP_RTD_DRDY, CTRL_EXP_LATCHED_FAULT_RB, CTRL_EXP_RTD_FAULT_RB,
                        CTRL_EXP_HS_FAULT_RB, CTRL_EXP_COIL_FAULT_RB, CTRL_EXP_SUP_RUN_OK_RB,
                        CTRL_EXP_FAN_OFF, CTRL_EXP_BLW_PG, CTRL_EXP_RTD_FOOD_CS_N,
                        CTRL_EXP_RTD_FOOD_DRDY_N, CTRL_EXP_BAY_FAN_ALERT_N};
    const size_t n = sizeof bits / sizeof bits[0];
    for (size_t i = 0; i < n; i++) {
        assert(bits[i] >= 0 && bits[i] <= 15);
        for (size_t j = i + 1; j < n; j++) assert(bits[i] != bits[j]);
    }
    /* The pins that moved onto the expander in L2 are no longer GPIOs. */
    assert(ctrl_pin_by_net("rtd_drdy") == NULL);
    assert(ctrl_pin_by_net("sup_run_ok_rb") == NULL);
    /* J13 rail merge: RAIL_OK_RB moved to expander P02, and GPIO35 is the J4.1 BIAS_GOOD input. */
    assert(ctrl_pin_by_net("rail_ok_rb") == NULL);
    assert(ctrl_pin_by_net("bias_good_rb") != NULL && CTRL_GPIO_BIAS_GOOD_RB == 35);
    assert(CTRL_EXP_RAIL_OK_RB == 2 && CTRL_EXP_CM_HA_OK_RB == 0 && CTRL_EXP_CM_LA_OK_RB == 1); /* P02, P00, P01 */
    assert(CTRL_EXP_RTD_DRDY == 7);       /* P07 */
    assert(CTRL_EXP_SUP_RUN_OK_RB == 12); /* P14 */
    assert(CTRL_EXP_FAN_OFF == 13);       /* P15 */
    assert(CTRL_EXP_BLW_PG == 8 * 1 + 6); /* P16 (C33): port 1, bit 6 */
}

static void test_l2_moves(void)
{
    /* The L2 list, one assertion per moved signal. */
    assert(ctrl_pin_find(14) == ctrl_pin_by_net("run_en"));
    assert(ctrl_pin_find(37) == ctrl_pin_by_net("i2c_sda"));
    assert(ctrl_pin_find(0) == ctrl_pin_by_net("boot_io0") && CTRL_GPIO_I2C_SCL == 0);
    assert(ctrl_pin_find(9) == ctrl_pin_by_net("rim_adc") && CTRL_ADC1_CH_RIM_ADC == 8);
    assert(ctrl_pin_find(40) == ctrl_pin_by_net("ui_sck"));
    assert(ctrl_pin_find(41) == ctrl_pin_by_net("ui_mosi"));
    assert(ctrl_pin_find(44) == ctrl_pin_by_net("ui_miso"));
    assert(ctrl_pin_find(47) == ctrl_pin_by_net("ui_cs_oled_n"));
    assert(ctrl_pin_find(45) == ctrl_pin_by_net("ui_dc"));
    assert(ctrl_pin_find(48) == ctrl_pin_by_net("ui_cs_exp_n"));
    /* ESP32-S3 ADC1: GPIOn is ADC1_CH(n-1) for n = 1..10; every analog row is on ADC1. */
    const struct { int gpio, ch; } adc[] = {
        {CTRL_GPIO_CT_MON_ADC, CTRL_ADC1_CH_CT_MON_ADC}, {CTRL_GPIO_VBUS_ADC, CTRL_ADC1_CH_VBUS_ADC},
        {CTRL_GPIO_HS_ADC, CTRL_ADC1_CH_HS_ADC}, {CTRL_GPIO_COIL_ADC, CTRL_ADC1_CH_COIL_ADC},
        {CTRL_GPIO_BAY_ADC, CTRL_ADC1_CH_BAY_ADC}, {CTRL_GPIO_RIM_ADC, CTRL_ADC1_CH_RIM_ADC}};
    for (size_t i = 0; i < sizeof adc / sizeof adc[0]; i++) {
        assert(adc[i].ch == adc[i].gpio - 1);
        assert(ctrl_pin_find(adc[i].gpio)->fn == CTRL_FN_ADC);
    }
    for (size_t i = 0; i < ctrl_pins_count; i++)
        if (ctrl_pins[i].fn == CTRL_FN_ADC) assert(ctrl_pins[i].gpio >= 1 && ctrl_pins[i].gpio <= 10);
    /* The UI bus and the RTD / MCP3208 bus share no pin (C26). */
    const int ui[] = {40, 41, 44, 45, 47, 48}, rtd[] = {10, 11, 12, 13, 42};
    for (size_t i = 0; i < 6; i++)
        for (size_t j = 0; j < 5; j++) assert(ui[i] != rtd[j]);
    /* The native-21 binding sees the same numbers. */
    assert(N21_GPIO_RUN_EN == 14 && N21_EXP_SUP_RUN_OK_RB == CTRL_EXP_SUP_RUN_OK_RB);
    assert(N21_GPIO_SPI_SCK == 11 && N21_GPIO_SPI_MOSI == 13 && N21_GPIO_SPI_MISO == 12);
    assert(N21_ADC1_CH_RIM == 8);
}

/* ------------------------------------------------------------------ straps */
typedef enum { MUST_READ_HIGH, MUST_READ_LOW, EFUSE_ONLY } strap_kind_t;
static const struct {
    int gpio;
    strap_kind_t kind;
    unsigned allowed_fns; /* bit per ctrl_fn_t */
} STRAPS[] = {
    {0, MUST_READ_HIGH, 1u << CTRL_FN_I2C | 1u << CTRL_FN_GPIO_IN},            /* SPI boot */
    {3, EFUSE_ONLY, 1u << CTRL_FN_GPIO_IN | 1u << CTRL_FN_PCNT},               /* JTAG select */
    {45, MUST_READ_LOW, 1u << CTRL_FN_GPIO_OUT | 1u << CTRL_FN_GPIO_IN},       /* VDD_SPI 3.3 V */
    {46, MUST_READ_LOW, 1u << CTRL_FN_GPIO_OUT},                               /* EN_24V: relay K2 */
};

static void test_strap_pins_used_only_as_allowed(void)
{
    for (size_t i = 0; i < sizeof STRAPS / sizeof STRAPS[0]; i++) {
        const ctrl_pin_t *p = ctrl_pin_find(STRAPS[i].gpio);
        assert(p);
        assert(STRAPS[i].allowed_fns & (1u << p->fn));
        switch (STRAPS[i].kind) {
        case MUST_READ_HIGH:
            assert(p->external_pull == CTRL_PULL_UP && p->internal_pull != CTRL_PULL_DOWN);
            assert(p->fn != CTRL_FN_GPIO_OUT);
            break;
        case MUST_READ_LOW:
            assert(p->external_pull == CTRL_PULL_DOWN && p->internal_pull != CTRL_PULL_UP);
            if (p->fn == CTRL_FN_GPIO_OUT) assert(p->init_level == 0);
            break;
        case EFUSE_ONLY:
            assert(p->fn == CTRL_FN_GPIO_IN || p->fn == CTRL_FN_PCNT);
            break;
        }
    }
    /* What the boot sequence actually does to them. */
    fake_reset();
    assert(ctrl_board_apply_pins(&OPS));
    for (unsigned k = 0; k < n_ops; k++) {
        const op_t *o = &ops_log[k];
        if (o->gpio == 45 || o->gpio == 46) {
            assert(!(o->op == 'C' && o->pull == CTRL_PULL_UP));
            assert(!(o->op == 'L' && o->arg != 0));
        }
        /* GPIO0 and GPIO3 belong to the I2C and PCNT drivers, not the boot table. */
        assert(o->gpio != 0 && o->gpio != 3);
        assert(o->gpio != 46 || o->op == 'C' || o->arg == 0); /* EN_24V: low from the first moment */
    }
}

/* ------------------------------------------------------------------ RUN_EN */
/* The left fan's speed reading. Its supply is fixed (R2): GPIO46 no longer trims it. */
static void test_fan_tach_pin(void)
{
    const ctrl_pin_t *tach = ctrl_pin_find(CTRL_GPIO_FAN_TACH);
    const ctrl_pin_t *pwm = ctrl_pin_find(CTRL_GPIO_EN_24V);
    assert(pwm && pwm->external_pull == CTRL_PULL_DOWN && pwm->internal_pull != CTRL_PULL_UP && pwm->init_level == 0);
    assert(CTRL_GPIO_EN_24V == 46 && pwm->fn == CTRL_FN_GPIO_OUT && pwm->owner == CTRL_OWNER_N21 && pwm->boot_apply);
    assert(tach && tach->gpio == 3 && tach->fn == CTRL_FN_PCNT && tach->owner == CTRL_OWNER_BLOWER);
    assert(tach->external_pull == CTRL_PULL_UP && !tach->boot_apply);
    assert(CTRL_BLOWER_TACH_GLITCH_NS <= 12700u);
}

/* EN_24V (R2, GPIO46): relay K2 stays open through a reset and through the boot table. The first touch of the pad writes 0. */
static void test_en_24v_low_from_the_first_moment(void)
{
    const ctrl_pin_t *p = ctrl_pin_by_net("en_24v");
    assert(p && p->gpio == 46 && p->gpio == CTRL_GPIO_EN_24V && p->fn == CTRL_FN_GPIO_OUT);
    assert(p->init_level == 0 && p->boot_apply && p->external_pull == CTRL_PULL_DOWN && p->internal_pull == CTRL_PULL_NONE);
    fake_reset();
    assert(ctrl_board_apply_pins(&OPS));
    int first = -1, config = -1;
    for (unsigned k = 0; k < n_ops; k++) {
        if (ops_log[k].gpio != CTRL_GPIO_EN_24V) continue;
        if (first < 0) first = (int)k;
        if (ops_log[k].op == 'L') assert(ops_log[k].arg == 0);
        if (ops_log[k].op == 'C') { config = (int)k; assert(ops_log[k].arg == 1 && ops_log[k].pull == CTRL_PULL_NONE); }
    }
    assert(first >= 0 && config > first && ops_log[first].op == 'L' && level[CTRL_GPIO_EN_24V] == 0);
}

static void test_run_en_defaults_low(void)
{
    const ctrl_pin_t *p = ctrl_pin_find(CTRL_GPIO_RUN_EN);
    assert(p && p->fn == CTRL_FN_GPIO_OUT && p->boot_apply && p->owner == CTRL_OWNER_BOARD);
    assert(p->init_level == 0 && p->internal_pull != CTRL_PULL_UP && p->external_pull == CTRL_PULL_DOWN);

    /* Boot: the first touch of GPIO14 writes 0, then makes it an output; it is never 1. */
    fake_reset();
    assert(ctrl_board_apply_pins(&OPS));
    int first = -1, config = -1;
    for (unsigned k = 0; k < n_ops; k++) {
        if (ops_log[k].gpio != CTRL_GPIO_RUN_EN) continue;
        if (first < 0) first = (int)k;
        if (ops_log[k].op == 'C') { config = (int)k; assert(ops_log[k].arg == 1); }
        if (ops_log[k].op == 'L') assert(ops_log[k].arg == 0);
        if (ops_log[k].op == 'C') assert(ops_log[k].pull != CTRL_PULL_UP);
    }
    assert(first >= 0 && config > first && ops_log[first].op == 'L' && ops_log[first].arg == 0);
    assert(level[CTRL_GPIO_RUN_EN] == 0);

    /* Run gate: on, off, kill; after the kill "on" is refused and the pad stays low. */
    ctrl_run_en_t st = {0};
    assert(!st.on && !st.killed);
    assert(ctrl_run_en_request(&st, &OPS, true) && level[CTRL_GPIO_RUN_EN] == 1 && st.on);
    assert(ctrl_run_en_request(&st, &OPS, false) && level[CTRL_GPIO_RUN_EN] == 0 && !st.on);
    assert(ctrl_run_en_request(&st, &OPS, true) && level[CTRL_GPIO_RUN_EN] == 1);
    assert(ctrl_run_en_kill(&st, &OPS) && level[CTRL_GPIO_RUN_EN] == 0);
    assert(!ctrl_run_en_request(&st, &OPS, true) && level[CTRL_GPIO_RUN_EN] == 0 && !st.on);
    assert(ctrl_run_en_request(&st, &OPS, false));
    /* A failed write never reports "on". */
    ctrl_run_en_t st2 = {0};
    fail_gpio[CTRL_GPIO_RUN_EN] = true;
    assert(!ctrl_run_en_request(&st2, &OPS, true) && !st2.on);
}

static void test_boot_outputs_preset_before_enable(void)
{
    fake_reset();
    assert(ctrl_board_apply_pins(&OPS));
    for (size_t i = 0; i < ctrl_pins_count; i++) {
        const ctrl_pin_t *p = &ctrl_pins[i];
        if (!p->boot_apply || p->fn != CTRL_FN_GPIO_OUT) continue;
        int seen_level = 0;
        for (unsigned k = 0; k < n_ops; k++) {
            if (ops_log[k].gpio != p->gpio) continue;
            if (ops_log[k].op == 'L') { assert(ops_log[k].arg == p->init_level); seen_level = 1; }
            if (ops_log[k].op == 'C') assert(seen_level);
        }
        assert(level[p->gpio] == p->init_level);
    }
    /* A failing pad is reported, and the other rows are still applied. */
    fake_reset();
    fail_gpio[CTRL_GPIO_IL_WDI] = true;
    assert(!ctrl_board_apply_pins(&OPS));
    assert(level[CTRL_GPIO_RUN_EN] == 0 && level[CTRL_GPIO_UI_DC] == 0);
}

/* ------------------------------------------------------------------ console */
static void test_uart0_console_disabled_when_gpio44_is_spi(void)
{
    const ctrl_pin_t *p = ctrl_pin_find(44);
    assert(p && p->fn == CTRL_FN_SPI && strcmp(p->net, "ui_miso") == 0);
    assert(CTRL_CONSOLE_UART0_ALLOWED == 0);
    /* No row is a UART RX, and USB-Serial-JTAG keeps 19/20. */
    assert(ctrl_pin_find(19)->fn == CTRL_FN_USB && ctrl_pin_find(20)->fn == CTRL_FN_USB);

    FILE *f = fopen(SDKCONFIG_DEFAULTS_PATH, "r");
    assert(f);
    char line[256];
    bool usb_jtag = false, uart_console = false, secondary_none = false;
    while (fgets(line, sizeof line, f)) {
        if (line[0] == '#') continue;
        if (strstr(line, "CONFIG_ESP_CONSOLE_USB_SERIAL_JTAG=y")) usb_jtag = true;
        if (strstr(line, "CONFIG_ESP_CONSOLE_UART_DEFAULT=y") ||
            strstr(line, "CONFIG_ESP_CONSOLE_UART_CUSTOM=y") ||
            strstr(line, "CONFIG_ESP_CONSOLE_UART=y") ||
            strstr(line, "CONFIG_ESP_CONSOLE_SECONDARY_USB_SERIAL_JTAG=y"))
            uart_console = true;
        if (strstr(line, "CONFIG_ESP_CONSOLE_SECONDARY_NONE=y")) secondary_none = true;
    }
    fclose(f);
    assert(usb_jtag && !uart_console && secondary_none);
}

/* ------------------------------------------------------------------ TCA9555 */
static void test_expander_plan_and_decode(void)
{
    ctrl_i2c_write_t w[6];
    size_t n = ctrl_exp_init_writes(false, w);
    bool cfg0 = false, cfg1 = false, out0 = false;
    for (size_t i = 0; i < n; i++) {
        if (w[i].reg == TCA9555_REG_CONFIG0) { cfg0 = true; assert(out0 && w[i].value == 0xF7); } /* P03 only */
        if (w[i].reg == TCA9555_REG_CONFIG1) { cfg1 = true; assert(w[i].value == 0xFF); }
        if (w[i].reg == TCA9555_REG_OUTPUT0) { out0 = true; assert(!(w[i].value & CTRL_EXP_BIT(CTRL_EXP_SOUNDER))); }
        assert(w[i].reg != TCA9555_REG_OUTPUT1);
        if (w[i].reg == TCA9555_REG_POLARITY0 || w[i].reg == TCA9555_REG_POLARITY1) assert(w[i].value == 0);
    }
    assert(cfg0 && cfg1);

    /* L3: FAN_OFF output. Its latch is written 0 (blower on) BEFORE P15 becomes an output. */
    n = ctrl_exp_init_writes(true, w);
    int out1 = -1, conf1 = -1;
    for (size_t i = 0; i < n; i++) {
        if (w[i].reg == TCA9555_REG_OUTPUT1) { out1 = (int)i; assert(!(w[i].value & (1u << (CTRL_EXP_FAN_OFF - 8)))); }
        if (w[i].reg == TCA9555_REG_CONFIG1) {
            conf1 = (int)i;
            assert(w[i].value == (uint8_t)~(1u << (CTRL_EXP_FAN_OFF - 8))); /* only P15 is an output */
        }
        if (w[i].reg == TCA9555_REG_CONFIG0) assert(w[i].value == 0xF7);    /* P03 the sounder; P07 DRDY stays an input */
    }
    assert(out1 >= 0 && conf1 > out1);
    /* FAN_OFF requests: only P15 changes; "on" is the value the init plan latches. */
    assert(ctrl_exp_output1(false) == w[out1].value);
    assert(ctrl_exp_output1(true) == 0xFF);
    assert((ctrl_exp_output1(true) ^ ctrl_exp_output1(false)) == (1u << (CTRL_EXP_FAN_OFF - 8)));

    /* Decode: idle board (all pulled high, DRDY high) = run ok, no faults, no DRDY. */
    ctrl_exp_inputs_t in = ctrl_exp_decode(0xFFFF & ~(CTRL_EXP_BIT(CTRL_EXP_LATCHED_FAULT_RB) |
                                                       CTRL_EXP_BIT(CTRL_EXP_RTD_FAULT_RB) |
                                                       CTRL_EXP_BIT(CTRL_EXP_HS_FAULT_RB) |
                                                       CTRL_EXP_BIT(CTRL_EXP_COIL_FAULT_RB)));
    assert(!in.rtd_drdy && in.sup_run_ok && !in.latched_fault && !in.rtd_fault && !in.hs_fault && !in.coil_fault);
    in = ctrl_exp_decode(0x0000);
    assert(in.rtd_drdy && !in.sup_run_ok);
    assert(!in.rail_ok && ctrl_exp_decode(CTRL_EXP_BIT(CTRL_EXP_RAIL_OK_RB)).rail_ok);
    assert(!ctrl_exp_decode((uint16_t)~CTRL_EXP_BIT(CTRL_EXP_RAIL_OK_RB)).rail_ok);
    in = ctrl_exp_decode(CTRL_EXP_BIT(CTRL_EXP_HS_FAULT_RB));
    assert(in.hs_fault && !in.coil_fault && in.rtd_drdy && !in.sup_run_ok);

    /* Freshness: invalid, stale and future snapshots are not ok. */
    ctrl_exp_cache_t c = {.raw = 0xFFFF, .t_us = 1000, .valid = false};
    assert(!ctrl_exp_fresh(&c, 1000, CTRL_EXP_MAX_AGE_US));
    c.valid = true;
    assert(ctrl_exp_fresh(&c, 1000 + CTRL_EXP_MAX_AGE_US, CTRL_EXP_MAX_AGE_US));
    assert(!ctrl_exp_fresh(&c, 1001 + CTRL_EXP_MAX_AGE_US, CTRL_EXP_MAX_AGE_US));
    assert(!ctrl_exp_fresh(&c, 999, CTRL_EXP_MAX_AGE_US));
    assert(!ctrl_exp_fresh(NULL, 1000, CTRL_EXP_MAX_AGE_US));
}

/* BLW_PG (P16, C33) is driven by the V15_BLW divider: it must never become an expander output. */
static void test_blw_pg_stays_input(void)
{
    const uint8_t bit = (uint8_t)(1u << (CTRL_EXP_BLW_PG - 8));
    for (int fan_off_output = 0; fan_off_output < 2; fan_off_output++) {
        ctrl_i2c_write_t w[6];
        size_t n = ctrl_exp_init_writes(fan_off_output != 0, w);
        bool cfg1 = false;
        for (size_t i = 0; i < n; i++) {
            if (w[i].reg == TCA9555_REG_CONFIG1) { cfg1 = true; assert(w[i].value & bit); }
            if (w[i].reg == TCA9555_REG_POLARITY1) assert(!(w[i].value & bit)); /* not inverted */
        }
        assert(cfg1);
    }
    /* The only run-time port-1 write is OUTPUT1 (FAN_OFF); it leaves every other bit at 1, and the
     * output latch of an input pin has no effect on the pin. */
    assert(ctrl_exp_output1(false) & bit);
    assert(ctrl_exp_output1(true) & bit);

    /* Decode: P16 high = PS3 present. */
    assert(ctrl_exp_decode(CTRL_EXP_BIT(CTRL_EXP_BLW_PG)).blw_pg);
    assert(!ctrl_exp_decode((uint16_t)~CTRL_EXP_BIT(CTRL_EXP_BLW_PG)).blw_pg);
}

/* BLW_PG debounce: CTRL_BLW_PG_DEBOUNCE_POLLS equal reads (3 x 10 ms) before a state; a failed
 * expander read is UNKNOWN at once, never "present". */
static void test_blw_pg_debounce(void)
{
    const uint16_t hi = CTRL_EXP_BIT(CTRL_EXP_BLW_PG), lo = (uint16_t)~hi;
    assert(CTRL_BLW_PG_DEBOUNCE_POLLS == 3u);
    ctrl_blw_pg_debounce_t d;
    ctrl_blw_pg_init(&d);
    assert(d.state == CTRL_BLW_PG_UNKNOWN);
    /* Boot with PS3 present. */
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_PRESENT);
    /* One or two low reads (a glitch) do not declare PS3 absent. */
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_PRESENT);
    /* The third consecutive low read does. */
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_ABSENT);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_ABSENT);
    /* Return needs three high reads as well. */
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_ABSENT);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_ABSENT);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_PRESENT);
    /* Many identical reads: the run counter saturates, the state holds. */
    for (int i = 0; i < 1000; i++) assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_PRESENT);
    /* Only P16 counts. */
    for (int i = 0; i < 5; i++) assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, true, 0xFFFF) == CTRL_BLW_PG_PRESENT);

    /* Expander read failure: UNKNOWN at once (whatever the last level), and three good reads again. */
    assert(ctrl_blw_pg_update(&d, false, hi) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, hi) == CTRL_BLW_PG_PRESENT);
    /* Low, low, failed read, low: the failure restarts the count. */
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_blw_pg_update(&d, false, 0) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_blw_pg_update(&d, true, lo) == CTRL_BLW_PG_ABSENT);
    assert(ctrl_blw_pg_update(NULL, true, lo) == CTRL_BLW_PG_UNKNOWN);

    /* Consumers: a stale or invalid snapshot is UNKNOWN, whatever the cached state. */
    ctrl_exp_cache_t c = {.raw = hi, .t_us = 1000, .valid = true, .blw_pg = CTRL_BLW_PG_PRESENT};
    assert(ctrl_exp_blw_pg(&c, 1000 + CTRL_EXP_MAX_AGE_US, CTRL_EXP_MAX_AGE_US) == CTRL_BLW_PG_PRESENT);
    assert(ctrl_exp_blw_pg(&c, 1001 + CTRL_EXP_MAX_AGE_US, CTRL_EXP_MAX_AGE_US) == CTRL_BLW_PG_UNKNOWN);
    c.blw_pg = CTRL_BLW_PG_ABSENT;
    assert(ctrl_exp_blw_pg(&c, 2000, CTRL_EXP_MAX_AGE_US) == CTRL_BLW_PG_ABSENT);
    c.valid = false;
    assert(ctrl_exp_blw_pg(&c, 2000, CTRL_EXP_MAX_AGE_US) == CTRL_BLW_PG_UNKNOWN);
    assert(ctrl_exp_blw_pg(NULL, 2000, CTRL_EXP_MAX_AGE_US) == CTRL_BLW_PG_UNKNOWN);
    /* A zeroed cache (before the first poll) is UNKNOWN, not "absent". */
    ctrl_exp_cache_t z = {0};
    assert(z.blw_pg == CTRL_BLW_PG_UNKNOWN);
}

/* C51 food-probe CS# (P06): selected = P06 an output driving its latch 0; released = P06 an
 * input, as the init plan leaves it, so R136 deselects. Only P03, the sounder, is an output besides. */
static void test_food_cs_on_p06_only(void)
{
    const uint8_t bit = (uint8_t)(1u << CTRL_EXP_RTD_FOOD_CS_N);
    assert(CTRL_EXP_RTD_FOOD_CS_N < 8);
    assert(ctrl_exp_config0(false) == 0xF7);
    assert(ctrl_exp_config0(true) == (uint8_t)(0xF7u & ~bit));
    assert(!(ctrl_exp_output0(false) & bit) && !(ctrl_exp_output0(true) & bit));
    ctrl_i2c_write_t w[6];
    for (int fo = 0; fo <= 1; fo++) {
        size_t n = ctrl_exp_init_writes(fo != 0, w);
        for (size_t i = 0; i < n; i++)
            if (w[i].reg == TCA9555_REG_CONFIG0) assert(w[i].value == ctrl_exp_config0(false));
    }
}

/* ------------------------------------------------------------------ TCA9555 register model (F5) */
typedef struct {
    uint8_t reg[8];
    int fail_reads, fail_writes; /* next N transfers fail */
    unsigned writes, reads;
    ctrl_i2c_write_t log[32];
    unsigned n_log;
    int p03_max_level;                /* the sounder */
    int p06_min_level, p15_max_level; /* lowest / highest pad level seen during a write sequence */
} tca_t;
static tca_t T;

/* Power-on reset values (TCA9555 data sheet, register table): outputs 1, polarity 0, all inputs. */
static void tca_por(void)
{
    for (int r = 0; r < 8; r++) T.reg[r] = 0xFF;
    T.reg[TCA9555_REG_POLARITY0] = T.reg[TCA9555_REG_POLARITY1] = 0x00;
}
static void tca_new(void)
{
    memset(&T, 0, sizeof T);
    tca_por();
}
/* Pad levels: an output drives its latch; an input reads its pull (R136 10 k pull-up on P06, the 10 k gate
 * pull-down on P15). */
static int tca_p06(void)
{
    const uint8_t b = (uint8_t)(1u << CTRL_EXP_RTD_FOOD_CS_N);
    return (T.reg[TCA9555_REG_CONFIG0] & b) ? 1 : ((T.reg[TCA9555_REG_OUTPUT0] & b) ? 1 : 0);
}
static int tca_p15(void)
{
    const uint8_t b = (uint8_t)(1u << (CTRL_EXP_FAN_OFF - 8));
    return (T.reg[TCA9555_REG_CONFIG1] & b) ? 0 : ((T.reg[TCA9555_REG_OUTPUT1] & b) ? 1 : 0);
}
static int tca_p03(void) /* 10 k pull-down */
{
    const uint8_t b = (uint8_t)(1u << CTRL_EXP_SOUNDER);
    return (T.reg[TCA9555_REG_CONFIG0] & b) ? 0 : ((T.reg[TCA9555_REG_OUTPUT0] & b) ? 1 : 0);
}
static bool t_read(void *c, uint8_t reg, uint8_t *v)
{
    (void)c;
    T.reads++;
    if (T.fail_reads) { T.fail_reads--; return false; }
    assert(reg < 8);
    *v = T.reg[reg];
    return true;
}
static bool t_write(void *c, uint8_t reg, uint8_t v)
{
    (void)c;
    T.writes++;
    if (T.fail_writes) { T.fail_writes--; return false; }
    assert(reg < 8);
    if (T.n_log < 32) T.log[T.n_log++] = (ctrl_i2c_write_t){reg, v}; /* first 32 since the last clear */
    T.reg[reg] = v;
    if (tca_p03() > T.p03_max_level) T.p03_max_level = tca_p03();
    if (tca_p06() < T.p06_min_level) T.p06_min_level = tca_p06();
    if (tca_p15() > T.p15_max_level) T.p15_max_level = tca_p15();
    return true;
}
static const ctrl_exp_ops_t TOPS = {.read = t_read, .write = t_write, .ctx = NULL};
/* A part that resets just before every read. */
static bool t_read_after_por(void *c, uint8_t reg, uint8_t *v)
{
    tca_por();
    return t_read(c, reg, v);
}

/* F5: a TCA9555 reset mid-run (OUTPUT0 = CONFIG0 = 0xFF) must not leave the food-probe CS# unable to assert:
 * after the keeper's service, a select drives P06 LOW, not high. */
static void test_food_cs_survives_expander_reset(void)
{
    tca_new();
    ctrl_exp_keeper_t k;
    ctrl_exp_keeper_init(&k, true);
    assert(!k.latch_ok);
    /* Before the first service a select is refused and writes nothing. */
    unsigned w0 = T.writes;
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true) && T.writes == w0 && tca_p06() == 1);
    assert(ctrl_exp_keeper_service(&k, &TOPS) && k.latch_ok && k.restores == 1 && k.resets == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false) && tca_p06() == 1);

    /* Mid-run: the blower was switched off, then the part resets. */
    k.fan_off = true;
    assert(t_write(NULL, TCA9555_REG_OUTPUT1, ctrl_exp_output1(true)) && tca_p15() == 1);
    tca_por();
    assert(T.reg[TCA9555_REG_OUTPUT0] == 0xFF && T.reg[TCA9555_REG_CONFIG0] == 0xFF && tca_p15() == 0);

    /* A reset between a service and a select is invisible to the select: P06 drives HIGH (U50 not selected;
     * rtd_food_service drops that reading). This is the bug F5 names, bounded to one hold. */
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 1);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false) && tca_p06() == 1);

    /* The next service sees OUTPUT0 wrong, restores the plan and confirms it. */
    T.n_log = 0;
    T.p06_min_level = 1;
    T.p15_max_level = 0;
    assert(ctrl_exp_keeper_service(&k, &TOPS) && k.latch_ok && k.resets == 1 && k.restores == 2);
    assert(T.reg[TCA9555_REG_OUTPUT0] == ctrl_exp_output0(false));
    assert(T.reg[TCA9555_REG_CONFIG0] == ctrl_exp_config0(false));
    assert(T.reg[TCA9555_REG_POLARITY0] == 0 && T.reg[TCA9555_REG_POLARITY1] == 0);
    assert(tca_p15() == 1); /* FAN_OFF restored as last requested, P15 an output again */
    assert(T.p06_min_level == 1); /* the restore never selects U50 */
    /* Latches before directions. */
    int i_out0 = -1, i_cfg0 = -1, i_out1 = -1, i_cfg1 = -1;
    for (unsigned i = 0; i < T.n_log; i++) {
        if (T.log[i].reg == TCA9555_REG_OUTPUT0) i_out0 = (int)i;
        if (T.log[i].reg == TCA9555_REG_CONFIG0) i_cfg0 = (int)i;
        if (T.log[i].reg == TCA9555_REG_OUTPUT1) i_out1 = (int)i;
        if (T.log[i].reg == TCA9555_REG_CONFIG1) i_cfg1 = (int)i;
    }
    assert(i_out0 >= 0 && i_out0 < i_cfg0 && i_out1 >= 0 && i_out1 < i_cfg1);

    /* After recovery P06 drives low on select. */
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false) && tca_p06() == 1);

    /* A healthy service is one read and no writes. */
    unsigned r0 = T.reads;
    w0 = T.writes;
    assert(ctrl_exp_keeper_service(&k, &TOPS) && T.reads == r0 + 1 && T.writes == w0 && k.restores == 2);

    /* Blower on, reset again: the restore latches FAN_OFF = 0 before P15 becomes an output (never off). */
    k.fan_off = false;
    assert(t_write(NULL, TCA9555_REG_OUTPUT1, ctrl_exp_output1(false)));
    tca_por();
    T.p15_max_level = 0;
    assert(ctrl_exp_keeper_service(&k, &TOPS) && k.resets == 2 && tca_p15() == 0 && T.p15_max_level == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false));
}

/* F5: any expander error makes the latch unconfirmed: selects are refused (deselects still written) until a
 * service re-applies and confirms the plan. */
static void test_food_cs_refused_after_expander_error(void)
{
    tca_new();
    ctrl_exp_keeper_t k;
    ctrl_exp_keeper_init(&k, true);
    assert(ctrl_exp_keeper_service(&k, &TOPS));

    /* A failed select write. */
    T.fail_writes = 1;
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true) && !k.latch_ok && k.errors == 1);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false) && tca_p06() == 1); /* deselect always written */
    unsigned w0 = T.writes;
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true) && T.writes == w0 && tca_p06() == 1);

    /* A failed restore write, then a failed read-back: still refused. */
    T.fail_writes = 1;
    assert(!ctrl_exp_keeper_service(&k, &TOPS) && !k.latch_ok);
    T.fail_reads = 1;
    assert(!ctrl_exp_keeper_service(&k, &TOPS) && !k.latch_ok);
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true));
    /* A read-back that disagrees (the part reset again during the restore) is not a confirmation. */
    const ctrl_exp_ops_t reset_part = {.read = t_read_after_por, .write = t_write, .ctx = NULL};
    assert(!ctrl_exp_keeper_service(&k, &reset_part) && !k.latch_ok);
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true));

    /* A good service restores; selects work again. */
    tca_por(); /* whatever state the failures left */
    assert(ctrl_exp_keeper_service(&k, &TOPS) && k.latch_ok);
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false));

    /* An error reported from elsewhere (a failed poll or FAN_OFF write) forces a full restore even though
     * OUTPUT0 still reads right. */
    ctrl_exp_keeper_error(&k);
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true));
    w0 = T.writes;
    assert(ctrl_exp_keeper_service(&k, &TOPS) && T.writes == w0 + 6 && k.resets == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false));

    /* A failed periodic read-back is an error too. */
    T.fail_reads = 1;
    assert(!ctrl_exp_keeper_service(&k, &TOPS) && !k.latch_ok);
    assert(!ctrl_exp_keeper_select(&k, &TOPS, true));
    assert(ctrl_exp_keeper_service(&k, &TOPS) && ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p06() == 0);
    assert(!ctrl_exp_keeper_service(NULL, &TOPS) && !ctrl_exp_keeper_select(NULL, &TOPS, true));
}

/* The sounder (P03): silent through power-up, a processor restart in the middle of an alarm and an expander reset; it sounds
 * only when asked, a failed write is made good by the next service, and the food probe's select never touches it. */
static void test_sounder(void)
{
    ctrl_i2c_write_t w[6];
    ctrl_exp_keeper_t k;
    /* From power-on. */
    tca_new();
    size_t n = ctrl_exp_init_writes(true, w);
    for (size_t i = 0; i < n; i++) assert(t_write(NULL, w[i].reg, w[i].value));
    assert(tca_p03() == 0 && T.p03_max_level == 0 && !(T.reg[TCA9555_REG_CONFIG0] & 0x08));
    ctrl_exp_keeper_init(&k, true);
    assert(!k.sounder && ctrl_exp_keeper_service(&k, &TOPS) && T.p03_max_level == 0);
    /* Asked for. One write, and none while nothing changes. */
    unsigned w0 = T.writes;
    assert(ctrl_exp_keeper_sounder(&k, &TOPS, true) && tca_p03() == 1 && T.writes == w0 + 1);
    assert(ctrl_exp_keeper_sounder(&k, &TOPS, true) && T.writes == w0 + 1);
    assert(ctrl_exp_keeper_service(&k, &TOPS) && k.resets == 0 && tca_p03() == 1);
    /* The food probe's select leaves it alone. */
    assert(ctrl_exp_keeper_select(&k, &TOPS, true) && tca_p03() == 1 && tca_p06() == 0);
    assert(ctrl_exp_keeper_select(&k, &TOPS, false) && tca_p03() == 1 && tca_p06() == 1);
    /* The processor restarts during the alarm; the expander does not. The boot plan silences it. */
    n = ctrl_exp_init_writes(true, w);
    for (size_t i = 0; i < n; i++) assert(t_write(NULL, w[i].reg, w[i].value));
    assert(tca_p03() == 0);
    /* Off, but the write fails: the next service writes it. */
    ctrl_exp_keeper_init(&k, true);
    assert(ctrl_exp_keeper_service(&k, &TOPS) && ctrl_exp_keeper_sounder(&k, &TOPS, true) && tca_p03() == 1);
    T.fail_writes = 1;
    assert(!ctrl_exp_keeper_sounder(&k, &TOPS, false) && tca_p03() == 1 && !k.latch_ok);
    assert(ctrl_exp_keeper_service(&k, &TOPS) && tca_p03() == 0);
    /* The expander resets in a quiet moment: silent all the way back. */
    tca_por();
    T.p03_max_level = 0;
    assert(ctrl_exp_keeper_service(&k, &TOPS) && k.resets == 1 && T.p03_max_level == 0 && tca_p03() == 0);
    /* And during an alarm: it sounds again. */
    assert(ctrl_exp_keeper_sounder(&k, &TOPS, true));
    tca_por();
    assert(tca_p03() == 0 && ctrl_exp_keeper_service(&k, &TOPS) && tca_p03() == 1);
}

int main(void)
{
    TEST(test_sounder);
    TEST(test_no_duplicate_gpio_or_net);
    TEST(test_expander_bits_unique);
    TEST(test_l2_moves);
    TEST(test_strap_pins_used_only_as_allowed);
    TEST(test_fan_tach_pin);
    TEST(test_en_24v_low_from_the_first_moment);
    TEST(test_run_en_defaults_low);
    TEST(test_boot_outputs_preset_before_enable);
    TEST(test_uart0_console_disabled_when_gpio44_is_spi);
    TEST(test_expander_plan_and_decode);
    TEST(test_blw_pg_stays_input);
    TEST(test_blw_pg_debounce);
    TEST(test_food_cs_on_p06_only);
    TEST(test_food_cs_survives_expander_reset);
    TEST(test_food_cs_refused_after_expander_error);
    printf("controller pin map: %u tests passed\n", tests);
    return 0;
}
