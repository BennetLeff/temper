/*
 * Integrated SELV controller board layer: pin table, boot sequence, RUN_EN and TCA9555 plan.
 * Pure C, no ESP-IDF: host-tested by firmware/test/test_controller_pins.c and cross-checked
 * against the controller ato by firmware/tools/check_controller_pinmap.py.
 */
#include "controller_board.h"
#include <string.h>

#define ROW(g, net, fn, owner, ipull, epull, lvl, apply) \
    {(g), (net), (fn), (owner), (ipull), (epull), (lvl), (apply)}

/* external_pull: a resistor to v3v3 / selv_gnd on the MCU net, or behind one series resistor
 * <= 1 kOhm (the checker derives it from the ato the same way). */
const ctrl_pin_t ctrl_pins[] = {
    /* J4 bridge drive: the n21 binding forces the pads low (D-25) and owns them. */
    ROW(CTRL_GPIO_PWM_HA_MCU, "pwm_ha_mcu", CTRL_FN_MCPWM, CTRL_OWNER_N21, CTRL_PULL_DOWN, CTRL_PULL_DOWN, 0, false),
    ROW(CTRL_GPIO_PWM_LA_MCU, "pwm_la_mcu", CTRL_FN_MCPWM, CTRL_OWNER_N21, CTRL_PULL_DOWN, CTRL_PULL_DOWN, 0, false),
    ROW(CTRL_GPIO_PWM_HB_MCU, "pwm_hb_mcu", CTRL_FN_MCPWM, CTRL_OWNER_N21, CTRL_PULL_DOWN, CTRL_PULL_DOWN, 0, false),
    ROW(CTRL_GPIO_PWM_LB_MCU, "pwm_lb_mcu", CTRL_FN_MCPWM, CTRL_OWNER_N21, CTRL_PULL_DOWN, CTRL_PULL_DOWN, 0, false),
    /* Interlock */
    ROW(CTRL_GPIO_IL_RESET_N, "il_reset_n", CTRL_FN_GPIO_OUT, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, 1, false),
    ROW(CTRL_GPIO_IL_WDI, "il_wdi", CTRL_FN_GPIO_OUT, CTRL_OWNER_SAFETY, CTRL_PULL_NONE, CTRL_PULL_NONE, 0, true),
    ROW(CTRL_GPIO_RUN_EN, "run_en", CTRL_FN_GPIO_OUT, CTRL_OWNER_BOARD, CTRL_PULL_NONE, CTRL_PULL_DOWN, 0, true),
    ROW(CTRL_GPIO_BUS_FAULT_RB, "bus_fault_rb", CTRL_FN_GPIO_IN, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_BIAS_GOOD_RB, "bias_good_rb", CTRL_FN_GPIO_IN, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_DOWN, -1, false),
    ROW(CTRL_GPIO_PERMIT_RB, "permit_rb", CTRL_FN_GPIO_IN, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    /* RTD / MCP3208 bus (SPI2) */
    ROW(CTRL_GPIO_RTD_CS_N, "rtd_cs_n", CTRL_FN_SPI, CTRL_OWNER_RTD, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_RTD_SCK, "rtd_sck", CTRL_FN_SPI, CTRL_OWNER_RTD, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_RTD_SDO, "rtd_sdo", CTRL_FN_SPI, CTRL_OWNER_RTD, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_RTD_SDI, "rtd_sdi", CTRL_FN_SPI, CTRL_OWNER_RTD, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_EXT_ADC_CS_N, "ext_adc_cs_n", CTRL_FN_SPI, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_UP, -1, false),
    /* Zero-cross captures */
    ROW(CTRL_GPIO_CT_ZC_MCU, "ct_zc_mcu", CTRL_FN_CAPTURE, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_LINE_ZC_MCU, "line_zc_mcu", CTRL_FN_GPIO_IN, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    /* ADC1 */
    ROW(CTRL_GPIO_CT_MON_ADC, "ct_mon_adc", CTRL_FN_ADC, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_VBUS_ADC, "vbus_adc", CTRL_FN_ADC, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_HS_ADC, "hs_adc", CTRL_FN_ADC, CTRL_OWNER_THERMAL, CTRL_PULL_NONE, CTRL_PULL_DOWN, -1, false),
    ROW(CTRL_GPIO_COIL_ADC, "coil_adc", CTRL_FN_ADC, CTRL_OWNER_THERMAL, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_BAY_ADC, "bay_adc", CTRL_FN_ADC, CTRL_OWNER_THERMAL, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_RIM_ADC, "rim_adc", CTRL_FN_ADC, CTRL_OWNER_THERMAL, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    /* I2C to the TCA9555: external 4.7 k pull-ups only. GPIO0 is the SPI-boot strap. */
    ROW(CTRL_GPIO_I2C_SDA, "i2c_sda", CTRL_FN_I2C, CTRL_OWNER_I2C, CTRL_PULL_NONE, CTRL_PULL_UP, -1, false),
    ROW(CTRL_GPIO_BOOT_IO0, "boot_io0", CTRL_FN_I2C, CTRL_OWNER_I2C, CTRL_PULL_NONE, CTRL_PULL_UP, -1, false),
    /* UI bus J7 (SPI3). MISO gets the weak pull-up so an unplugged UI board reads 1s, not noise.
     * D/C is a strap (GPIO45): output preset low, no internal pull of any kind. */
    ROW(CTRL_GPIO_UI_SCK, "ui_sck", CTRL_FN_SPI, CTRL_OWNER_UI, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_UI_MOSI, "ui_mosi", CTRL_FN_SPI, CTRL_OWNER_UI, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_UI_MISO, "ui_miso", CTRL_FN_SPI, CTRL_OWNER_UI, CTRL_PULL_UP, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_UI_CS_OLED_N, "ui_cs_oled_n", CTRL_FN_SPI, CTRL_OWNER_UI, CTRL_PULL_NONE, CTRL_PULL_UP, -1, false),
    ROW(CTRL_GPIO_UI_CS_EXP_N, "ui_cs_exp_n", CTRL_FN_SPI, CTRL_OWNER_UI, CTRL_PULL_NONE, CTRL_PULL_UP, -1, false),
    ROW(CTRL_GPIO_UI_DC, "ui_dc", CTRL_FN_GPIO_OUT, CTRL_OWNER_UI, CTRL_PULL_NONE, CTRL_PULL_DOWN, 0, true),
    /* EN_24V (R2): relay K2 in the power board's 24 V. Low from the first moment, a plain output, never LEDC and never an internal
     * pull-up (strap). Only the binding's start order may raise it (ctrl_board_set_en_24v()). */
    ROW(CTRL_GPIO_EN_24V, "en_24v", CTRL_FN_GPIO_OUT, CTRL_OWNER_N21, CTRL_PULL_NONE, CTRL_PULL_DOWN, 0, true),
    /* Left fan J10, speed reading: FG via 10 k pull-up, ESD5Z3.3 and 1 k / 1 nF; input only. */
    ROW(CTRL_GPIO_FAN_TACH, "fan_tach", CTRL_FN_PCNT, CTRL_OWNER_BLOWER, CTRL_PULL_NONE, CTRL_PULL_UP, -1, false),
    /* Console and ROM log: USB-Serial-JTAG; UART0 TX only for the ROM log. */
    ROW(CTRL_GPIO_USB_DN, "usb_dn", CTRL_FN_USB, CTRL_OWNER_ROM, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_USB_DP, "usb_dp", CTRL_FN_USB, CTRL_OWNER_ROM, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
    ROW(CTRL_GPIO_UART_TX, "uart_tx", CTRL_FN_UART_TX, CTRL_OWNER_ROM, CTRL_PULL_NONE, CTRL_PULL_NONE, -1, false),
};
const size_t ctrl_pins_count = sizeof ctrl_pins / sizeof ctrl_pins[0];

const ctrl_pin_t *ctrl_pin_find(int gpio)
{
    for (size_t i = 0; i < ctrl_pins_count; i++)
        if (ctrl_pins[i].gpio == gpio) return &ctrl_pins[i];
    return NULL;
}

const ctrl_pin_t *ctrl_pin_by_net(const char *net)
{
    for (size_t i = 0; net && i < ctrl_pins_count; i++)
        if (strcmp(ctrl_pins[i].net, net) == 0) return &ctrl_pins[i];
    return NULL;
}

bool ctrl_board_apply_pins(const ctrl_gpio_ops_t *ops)
{
    if (!ops || !ops->set_level || !ops->config) return false;
    bool ok = true;
    for (size_t i = 0; i < ctrl_pins_count; i++) {
        const ctrl_pin_t *p = &ctrl_pins[i];
        if (!p->boot_apply) continue;
        if (p->fn == CTRL_FN_GPIO_OUT) {
            /* Level first: the output latch holds it before the driver is enabled. */
            if (!ops->set_level(ops->ctx, p->gpio, p->init_level)) ok = false;
            if (!ops->config(ops->ctx, p->gpio, true, p->internal_pull)) ok = false;
            if (!ops->set_level(ops->ctx, p->gpio, p->init_level)) ok = false;
        } else if (p->fn == CTRL_FN_GPIO_IN) {
            if (!ops->config(ops->ctx, p->gpio, false, p->internal_pull)) ok = false;
        }
    }
    return ok;
}

bool ctrl_run_en_request(ctrl_run_en_t *st, const ctrl_gpio_ops_t *ops, bool on)
{
    if (!st || !ops || !ops->set_level) return false;
    bool refused = on && st->killed;
    if (refused) on = false;
    bool ok = ops->set_level(ops->ctx, CTRL_GPIO_RUN_EN, on ? 1 : 0);
    if (!ok && on) (void)ops->set_level(ops->ctx, CTRL_GPIO_RUN_EN, 0);
    st->on = ok && on;
    /* A refused "on" (after a kill) is a failure the caller must see. */
    return ok && !refused;
}

bool ctrl_run_en_kill(ctrl_run_en_t *st, const ctrl_gpio_ops_t *ops)
{
    if (!st) return false;
    st->killed = true;
    st->on = false;
    return ops && ops->set_level && ops->set_level(ops->ctx, CTRL_GPIO_RUN_EN, 0);
}

uint8_t ctrl_exp_output1(bool fan_off)
{
    uint8_t bit = (uint8_t)(1u << (CTRL_EXP_FAN_OFF - 8));
    return fan_off ? (uint8_t)0xFFu : (uint8_t)(0xFFu & ~bit);
}

uint8_t ctrl_exp_config0(bool food_cs_selected)
{
    const uint8_t base = (uint8_t)(0xFFu & ~(1u << CTRL_EXP_SOUNDER)); /* P03 always an output */
    return food_cs_selected ? (uint8_t)(base & ~(1u << CTRL_EXP_RTD_FOOD_CS_N)) : base;
}

uint8_t ctrl_exp_output0(bool sounder)
{
    const uint8_t quiet = (uint8_t)(0xFFu & ~((1u << CTRL_EXP_RTD_FOOD_CS_N) | (1u << CTRL_EXP_SOUNDER)));
    return sounder ? (uint8_t)(quiet | (1u << CTRL_EXP_SOUNDER)) : quiet;
}

size_t ctrl_exp_init_writes(bool fan_off_output, ctrl_i2c_write_t out[6])
{
    size_t n = 0;
    /* No polarity inversion anywhere: the read-backs are decoded in ctrl_exp_decode(). */
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_POLARITY0, 0x00};
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_POLARITY1, 0x00};
    /* The sounder's latch (P03) powers up as 1, and after a processor restart may still be 1: quiet before it is an output. */
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_OUTPUT0, ctrl_exp_output0(false)};
    if (fan_off_output) {
        /* FAN_OFF = 0 (blower on) latched before P15 becomes an output; others stay 1. */
        out[n++] = (ctrl_i2c_write_t){TCA9555_REG_OUTPUT1, ctrl_exp_output1(false)};
        out[n++] = (ctrl_i2c_write_t){TCA9555_REG_CONFIG0, ctrl_exp_config0(false)};
        out[n++] = (ctrl_i2c_write_t){TCA9555_REG_CONFIG1,
                                      (uint8_t)(0xFFu & ~(1u << (CTRL_EXP_FAN_OFF - 8)))};
    } else {
        out[n++] = (ctrl_i2c_write_t){TCA9555_REG_CONFIG0, ctrl_exp_config0(false)};
        out[n++] = (ctrl_i2c_write_t){TCA9555_REG_CONFIG1, 0xFF};
    }
    return n;
}

/* ---- Expander latch keeper (F5, see controller_board.h) ---- */
void ctrl_exp_keeper_init(ctrl_exp_keeper_t *k, bool fan_off_output)
{
    if (!k) return;
    memset(k, 0, sizeof *k);
    k->fan_off_output = fan_off_output;
}

void ctrl_exp_keeper_error(ctrl_exp_keeper_t *k)
{
    if (!k) return;
    k->latch_ok = false;
    k->errors++;
}

size_t ctrl_exp_restore_writes(bool fan_off_output, bool fan_off, bool sounder, ctrl_i2c_write_t out[6])
{
    size_t n = 0;
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_POLARITY0, 0x00};
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_POLARITY1, 0x00};
    /* Latches first: a reset left both ports inputs, so these drive nothing yet. */
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_OUTPUT0, ctrl_exp_output0(sounder)};
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_OUTPUT1, ctrl_exp_output1(fan_off)};
    /* CONFIG0 P06 an input: U50 deselected. Safe here because the service never runs inside a hold. */
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_CONFIG0, ctrl_exp_config0(false)};
    out[n++] = (ctrl_i2c_write_t){TCA9555_REG_CONFIG1,
                                  fan_off_output ? (uint8_t)(0xFFu & ~(1u << (CTRL_EXP_FAN_OFF - 8))) : (uint8_t)0xFFu};
    return n;
}

bool ctrl_exp_keeper_service(ctrl_exp_keeper_t *k, const ctrl_exp_ops_t *ops)
{
    if (!k || !ops || !ops->read || !ops->write) return false;
    uint8_t v = 0;
    if (k->latch_ok) {
        if (!ops->read(ops->ctx, TCA9555_REG_OUTPUT0, &v)) {
            ctrl_exp_keeper_error(k);
            return false;
        }
        if (v == ctrl_exp_output0(k->sounder)) return true;
        k->resets++; /* the P06 latch is not ours any more: the part reset */
        k->latch_ok = false;
    }
    ctrl_i2c_write_t w[6];
    size_t n = ctrl_exp_restore_writes(k->fan_off_output, k->fan_off, k->sounder, w);
    for (size_t i = 0; i < n; i++) {
        if (!ops->write(ops->ctx, w[i].reg, w[i].value)) {
            ctrl_exp_keeper_error(k);
            return false;
        }
    }
    if (!ops->read(ops->ctx, TCA9555_REG_OUTPUT0, &v) || v != ctrl_exp_output0(k->sounder)) {
        ctrl_exp_keeper_error(k);
        return false;
    }
    k->latch_ok = true;
    k->restores++;
    return true;
}

bool ctrl_exp_keeper_select(ctrl_exp_keeper_t *k, const ctrl_exp_ops_t *ops, bool selected)
{
    if (!k || !ops || !ops->write) return false;
    /* Never assert into an unconfirmed latch: it may be 1, and P06 would drive high, not low. */
    if (selected && !k->latch_ok) return false;
    bool ok = ops->write(ops->ctx, TCA9555_REG_CONFIG0, ctrl_exp_config0(selected));
    if (!ok) ctrl_exp_keeper_error(k);
    return ok;
}

bool ctrl_exp_keeper_sounder(ctrl_exp_keeper_t *k, const ctrl_exp_ops_t *ops, bool on)
{
    if (!k || !ops || !ops->write) return false;
    if (on == k->sounder) return k->latch_ok;
    k->sounder = on; /* from here the service expects it, and writes it if this write fails */
    if (!k->latch_ok) return false;
    bool ok = ops->write(ops->ctx, TCA9555_REG_OUTPUT0, ctrl_exp_output0(on));
    if (!ok) ctrl_exp_keeper_error(k);
    return ok;
}

ctrl_exp_inputs_t ctrl_exp_decode(uint16_t raw)
{
    return (ctrl_exp_inputs_t){
        .rtd_drdy = (raw & CTRL_EXP_BIT(CTRL_EXP_RTD_DRDY)) == 0,
        .latched_fault = (raw & CTRL_EXP_BIT(CTRL_EXP_LATCHED_FAULT_RB)) != 0,
        .rtd_fault = (raw & CTRL_EXP_BIT(CTRL_EXP_RTD_FAULT_RB)) != 0,
        .hs_fault = (raw & CTRL_EXP_BIT(CTRL_EXP_HS_FAULT_RB)) != 0,
        .coil_fault = (raw & CTRL_EXP_BIT(CTRL_EXP_COIL_FAULT_RB)) != 0,
        .sup_run_ok = (raw & CTRL_EXP_BIT(CTRL_EXP_SUP_RUN_OK_RB)) != 0,
        .rail_ok = (raw & CTRL_EXP_BIT(CTRL_EXP_RAIL_OK_RB)) != 0,
        .blw_pg = (raw & CTRL_EXP_BIT(CTRL_EXP_BLW_PG)) != 0,
    };
}

void ctrl_blw_pg_init(ctrl_blw_pg_debounce_t *d)
{
    memset(d, 0, sizeof *d);
    d->state = CTRL_BLW_PG_UNKNOWN;
}

ctrl_blw_pg_t ctrl_blw_pg_update(ctrl_blw_pg_debounce_t *d, bool read_ok, uint16_t raw)
{
    if (!d) return CTRL_BLW_PG_UNKNOWN;
    if (!read_ok) {
        ctrl_blw_pg_init(d); /* never "present" (nor "absent") on a bus we cannot read */
        return d->state;
    }
    bool level = (raw & CTRL_EXP_BIT(CTRL_EXP_BLW_PG)) != 0;
    if (d->run == 0u || level != d->last_level) {
        d->last_level = level;
        d->run = 1u;
    } else if (d->run < 0xFFu) {
        d->run++;
    }
    if (d->run >= CTRL_BLW_PG_DEBOUNCE_POLLS)
        d->state = level ? CTRL_BLW_PG_PRESENT : CTRL_BLW_PG_ABSENT;
    return d->state;
}

ctrl_blw_pg_t ctrl_exp_blw_pg(const ctrl_exp_cache_t *c, uint64_t now_us, uint64_t max_age_us)
{
    return ctrl_exp_fresh(c, now_us, max_age_us) ? c->blw_pg : CTRL_BLW_PG_UNKNOWN;
}

bool ctrl_exp_fresh(const ctrl_exp_cache_t *c, uint64_t now_us, uint64_t max_age_us)
{
    return c && c->valid && now_us >= c->t_us && now_us - c->t_us <= max_age_us;
}
