/* ui_esp32.c as it is, on a small fake panel behind SPI3: the expander's registers, the knob's sensor (the part model of test_tmag5170.c), U11 with
 * a food probe, U10. ui_panel.c has its own test; this one is about the task round it: what it hands over in each pass, and when
 * (review of 2026-12-29: knob steps dropped, the probe's time stamped once, "present" always true, none noticed). Nothing here is measured. */
#include <setjmp.h>
#define main tmag_main
#include "test_tmag5170.c"
#undef main
#define dev panel_dev_
#include "../main/platform/ui_esp32.c"
#undef dev

struct spi_dev { int cs, mode; };
static struct spi_dev SPI[4];
static unsigned n_spi;
static struct {
    bool gone;                       /* the panel's plug is out: every read is 0xFF */
    uint8_t reg[16], buttons;        /* MCP23S08; buttons: GP levels, 1 = released */
    uint32_t ms;
    float angle;                     /* of the knob, degrees */
    bool lifted;
    uint8_t u11_cfg, u11_fault;
    uint16_t u11_code;
} F;
const char *state_machine_get_fault_string(fault_code_t f) { (void)f; return "?"; }
int64_t esp_timer_get_time(void) { return (int64_t)m.now_us; }
uint32_t get_time_ms(void) { return F.ms; }
esp_err_t gpio_set_level(gpio_num_t n, uint32_t v) { (void)n; (void)v; return ESP_OK; }
esp_err_t spi_bus_add_device(int h, const spi_device_interface_config_t *c, spi_device_handle_t *d)
{
    assert(h == SPI3_HOST && n_spi < 4);
    SPI[n_spi] = (struct spi_dev){c->spics_io_num, c->mode};
    *d = &SPI[n_spi++];
    return ESP_OK;
}
static void expander(const uint8_t *tx, uint8_t *rx)
{
    assert(tx[1] < 16);
    if (tx[0] == UI_EXP_OPCODE_WRITE) { if (!F.gone) F.reg[tx[1]] = tx[2]; return; }
    assert(tx[0] == UI_EXP_OPCODE_READ && rx);
    rx[2] = F.gone ? 0xFF : tx[1] == MCP23S08_GPIO ? (uint8_t)((F.buttons & F.reg[MCP23S08_IODIR]) | (F.reg[MCP23S08_OLAT] & ~F.reg[MCP23S08_IODIR])) : F.reg[tx[1]];
}
esp_err_t spi_device_polling_transmit(spi_device_handle_t d, spi_transaction_t *t)
{
    if (d->cs == CTRL_GPIO_UI_CS_EXP_N) { expander(t->tx_buffer, t->rx_buffer); return ESP_OK; }
    if (d->cs == CTRL_GPIO_UI_CS_OLED_N) return ESP_OK;
    memset(t->rx_data, 0xFF, 4);
    if (F.gone) return ESP_OK;
    const uint8_t low = (uint8_t)(~F.reg[MCP23S08_OLAT] & UI_EXP_OLAT_IDLE);
    if (low == UI_BIT_TMAG_CS) {
        assert(t->length == 32 && d->mode == 0);
        const uint32_t tx = (uint32_t)t->tx_data[0] << 24 | (uint32_t)t->tx_data[1] << 16 | (uint32_t)t->tx_data[2] << 8 | t->tx_data[3];
        uint32_t rx = 0;
        assert(model_xfer(NULL, tx, &rx));
        for (int k = 0; k < 4; k++) t->rx_data[k] = (uint8_t)(rx >> (24 - 8 * k));
    } else if (low == UI_BIT_TMP_CS) {
        assert(t->length == 16 && d->mode == 0);
        t->rx_data[0] = 0x0C; t->rx_data[1] = 0x87;  /* 25 C */
    } else {
        assert(low == UI_BIT_FOOD_CS && d->mode == 1);
        const uint8_t *tx = t->tx_data;
        if (tx[0] & 0x80u) { if (tx[0] == 0x80u) F.u11_cfg = tx[1] == MAX31865_CONFIG_MANUAL_STEP2 ? MAX31865_CONFIG_BIAS_ON : tx[1]; return ESP_OK; }
        const uint16_t w = (uint16_t)(F.u11_code << 1);
        for (unsigned k = 1; k < t->length / 8; k++) {
            const unsigned reg = tx[0] + k - 1;
            t->rx_data[k] = reg == 0 ? F.u11_cfg : reg == 1 ? (uint8_t)(w >> 8) : reg == 2 ? (uint8_t)w : reg == 7 ? F.u11_fault : 0;
        }
    }
    return ESP_OK;
}

static jmp_buf over;
static int step;
static uint32_t since, passes;
static void next(void) { step++; since = F.ms; }
static bool pressed(button_id_t b) { return button_is_pressed(b); }
static int turned(void) /* the steps waiting, as the control task takes them */
{
    int n = 0;
    while (pressed(BUTTON_TEMP_UP)) n++;
    while (pressed(BUTTON_TEMP_DOWN)) n--;
    return n;
}
static void story(void)
{
    const uint32_t ms = F.ms - since;
    float t = 0;
    const bool food = read_food_probe(&t);
    bool pushed;
    if (step >= 1 && step <= 5) { /* a good probe reads all the time, not for a second after its state last changed */
        if (!food) printf("no food reading %u ms into step %d\n", (unsigned)ms, step);
        assert(food && t > 99.9f && t < 100.1f);
        assert(platform_ui_present());
    }
    switch (step) {
    case 0:
        if (ms < 1500) return;
        assert(platform_ui_knob_state(&pushed) == KNOB_PRESENT && !pushed && turned() == 0);
        next(); return;
    case 1: /* three clicks to the right, then five to the left */
        if (ms < 450) { F.angle = 45.0f - 0.1f * (float)ms - 2.0f; return; }
        if (ms < 500) return;
        assert(turned() == 3 && turned() == 0);
        next(); return;
    case 2:
        if (ms < 850) { F.angle = 0.1f * (float)ms; return; }
        if (ms < 900) return;
        assert(turned() == -5);
        next(); return;
    case 3: /* 5 s of nothing, then STOP */
        if (ms < 5000) { if (ms > 100) assert(!pressed(BUTTON_STOP)); return; }
        F.buttons = (uint8_t)~UI_BIT_BTN_STOP;
        next(); return;
    case 4:
        if (ms < 14) assert(!pressed(BUTTON_STOP));
        if (ms < 30) return;
        assert(pressed(BUTTON_STOP));
        F.buttons = 0xFF;
        next(); return;
    case 5:
        if (ms < 1000) return;
        assert(!pressed(BUTTON_STOP));
        F.gone = true;
        next(); return;
    case 6: /* the plug out: a STOP within 0.15 s that stays, no START, no probe, no knob */
        if (ms < 150) return;
        assert(!platform_ui_present() && pressed(BUTTON_STOP) && !pressed(BUTTON_START) && turned() == 0);
        assert(!food && t != t);
        if (ms < 3000) return;
        F.gone = false;
        memset(F.reg, 0, sizeof F.reg);
        F.reg[MCP23S08_IODIR] = 0xFF;
        model_power_up();
        next(); return;
    case 7: /* in again: well without help; the probe pulled out is no reading, and no fault */
        if (ms < 3000) { (void)pressed(BUTTON_STOP); return; } /* the control task takes the STOP that was kept for it */
        assert(platform_ui_present() && platform_ui_knob_state(&pushed) == KNOB_PRESENT && !pressed(BUTTON_STOP) && food && turned() == 0);
        F.u11_fault = MAX31865_FAULT_REFIN_HIGH; F.u11_code = 0x7FFF;
        next(); return;
    case 8:
        if (ms < 3000) return;
        assert(!food && food_probe_fault() == NULL);
        longjmp(over, 1);
    }
}
void vTaskDelay(TickType_t t)
{
    F.ms += t;
    m.now_us = F.ms * 1000u + 1000000u;
    const float r = F.lifted ? 0.0f : 25.0f * 32768.0f / 50.0f;
    m.x = (int16_t)(r * cosf(F.angle * 0.01745329f)); m.y = (int16_t)(r * sinf(F.angle * 0.01745329f)); m.z = m.x == 0 && m.y == 0 ? 0 : 0x3000;
    if (++passes > 1) story();
}
int main(void)
{
    model_reset();
    F.ms = 100;
    F.angle = 45.0f;
    F.buttons = 0xFF;
    F.reg[MCP23S08_IODIR] = 0xFF;                                  /* at power-up */
    F.u11_code = (uint16_t)((1385.055 + 0.16) * (1.0 / 4300.0 + 1.0 / 1.0e6) * 32768.0 + 0.5); /* 100 C at the tip, and the cable */
    assert(platform_ui_init());
    since = F.ms;
    if (!setjmp(over)) ui_io_task(NULL);
    assert(step == 8);
    printf("the panel's task: ok, %.0f s\n", F.ms * 1e-3);
    return 0;
}
