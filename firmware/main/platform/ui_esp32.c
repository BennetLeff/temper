/*
 * UI board Rev 2 on J7 / SPI3 (zapote/controller DECISIONS C3, C26; zapote/ui-board DECISIONS U19-U25):
 * SSD1322 OLED, MCP23S08 expander (buttons, buzzer, the TMAG5170 and TMP122 select requests), the
 * TMAG5170 magnetic knob on the sensor tab and the TMP122 fascia temperature sensor. ESP-IDF only; the
 * logic is host-tested in components/platform/ui_qual.c, components/sensors/{tmag5170,knob,tmp122}.c;
 * host doubles of this file's API: firmware/test/state_machine_stubs.c.
 *
 * SPI3 bus lock (U21 step 3): every SPI3 transfer below takes s_bus (a mutex; this file is the bus's
 * only user). The qualified sequence holds it from the select write to the release write, so no OLED
 * chunk or expander poll can fall inside a sensor frame. spi_device_acquire_bus() cannot do this job:
 * it blocks every OTHER device on the bus (spi_master.h), and the sequence uses two (the expander's for
 * OLAT, the no-CS device for the frame).
 *
 * Threading: the state machine (control task) only writes small shared fields under s_mux
 * (display lines, buzzer mode, button enables) and reads the debounced inputs. Every SPI
 * transfer happens in the UI I/O task created here (1 ms poll, core 0, low priority), so the
 * control loop never waits on the UI bus. The SPI3 bus itself is created by ctrl_board_init()
 * (controller_board_esp32.c, SCK 40 / MOSI 41 / MISO 44, MISO pulled up).
 *
 * Inhibited diagnostic only. A missing board suppresses Start and requests Stop.
 * Pin levels, pulse widths and worst-case scheduling still require hardware evidence.
 */
#if defined(ESP_PLATFORM) || defined(TEMPER_UI_HOST_TEST)
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#ifndef TEMPER_UI_HOST_TEST
#include "sdkconfig.h"
#if !CONFIG_TEMPER_POWER_HW_BINDING || !CONFIG_TEMPER_POWER_MODE_INHIBITED || CONFIG_TEMPER_POWER_MODE_BENCH || CONFIG_TEMPER_POWER_MODE_COMMISSIONED
#error "RFQ03 UI trial requires INHIBITED hardware binding"
#endif
#include "driver/gpio.h"
#include "driver/spi_master.h"
#include "esp_log.h"
#include "esp_rom_sys.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#endif

#include "controller_pins.h"
#include "platform_esp32.h"
#include "platform_logic.h"
#include "state_machine.h"
#include "ui_board_map.h"
#include "ui_qual.h"
#include "tmag5170.h"
#include "knob.h"
#include "tmp122.h"
#include "diag_cmd.h"

_Static_assert(UI_CS_HOLD_US * 1000u >= 600u, "U21: post-clock hold");
_Static_assert(UI_FRAME_CHUNK <= 128u && UI_FRAME_CHUNK > 0u, "UI per-poll payload");
_Static_assert(UI_QUAL_SPI_CLOCK_HZ <= 2500000, "U22: TMAG5170 frames at <= 2.5 MHz");

extern uint32_t get_time_ms(void); /* platform_esp32.c */

/* Keep the full boot clock for sample ages, even across long UI outages. */
static uint64_t ui_now_ms(void)
{
    return (uint64_t)esp_timer_get_time() / 1000u;
}

static const char *TAG = "ui";

static spi_device_handle_t s_oled, s_exp, s_qual; /* s_qual: no hardware CS, qualified frames only */
static SemaphoreHandle_t s_bus;                      /* the UI bus lock: every SPI3 transfer */
static StaticSemaphore_t s_bus_buf;
static portMUX_TYPE s_mux = portMUX_INITIALIZER_UNLOCKED;
static bool s_init_done;
static bool s_oled_boot_failed; /* written before creating ui_io_task, then read once at task start */
#define UI_BUS_LOCK_TIMEOUT_MS 20u

/* Shared with the control task (s_mux). */
static struct {
    char line1[32];
    char line2[32];
    bool dirty;
    led_pattern_t led;
    platform_buzzer_t buzzer;
    uint8_t inputs;      /* active low. Stop asserts immediately and releases after debounce. */
    bool stop_pending;   /* one observed low survives until sampled by the control task */
    uint64_t set_ms;     /* last accepted Hall set, aged by the reader */
    int16_t enc_steps;   /* knob steps: + = TEMP_UP pending, - = TEMP_DOWN pending */
    uint8_t enabled;     /* bit per button_id_t */
    bool present;
    knob_state_t knob;   /* magnetic knob (U25) */
    bool knob_pushed;
    tmp122_svc_t fascia; /* TMP122 (U10): latest reading, fail-closed */
    platform_ui_diag_t diag;  /* bench console copy (fields the UI task owns), refreshed every pass */
    uint32_t diag_screen_until; /* bench test screen up while now < this (0 = off) */
    bool diag_screen_on;
} s_ui = {.inputs = 0xFFu, .enabled = 0xFFu, .knob = KNOB_ABSENT};

/* UI task only. */
static uint8_t s_fb[PLATFORM_OLED_FB_BYTES];
static platform_debounce_t s_deb;
static bool s_buzz_written, s_buzz_last; /* s_buzz_last: the buzzer bit every OLAT write carries */
static tmag5170_t s_tmag;
static knob_t s_knob;
static ui_exp_watch_t s_watch;
static platform_ui_link_t s_link;    /* UI-lost tracker, under s_mux (UI task polls, control task takes the STOP) */
static knob_gate_t s_gate;           /* knob heating interlock (knob.h), under s_mux: same split as s_link */
static uint32_t s_exp_resets;        /* UI task: MCP23S08 reset verdicts, for the bench console */
#define UI_BUTTONS_MASK (UI_BIT_BTN_START | UI_BIT_BTN_STOP | UI_BIT_BTN_BACK)

/* ---------------------------------------------------------------- UI bus lock */
static ui_qual_guard_t s_qual_guard;
static const ui_qual_ops_t s_qops;
static bool s_cs_fault; /* Stop all SPI clocks on a reported GPIO failure. */

/* RFQ03 U9/U10: either low CS masks both sensor requests. Park with OLED
 * low, SCLK idle and EXP high. Change ownership with an overlap at zero
 * clocks. The OLED sees no expander clocks and the expander sees a fresh
 * falling edge even on retries. The two existing pins are software CS. */
static bool cs_level(gpio_num_t pin, unsigned level)
{
    if (s_cs_fault) return false;
    if (gpio_set_level(pin, level) == ESP_OK) {
        esp_rom_delay_us(UI_CS_HOLD_US);
        return true;
    }
    s_cs_fault = true;
    (void)gpio_set_level(CTRL_GPIO_UI_CS_OLED_N, 0);
    (void)gpio_set_level(CTRL_GPIO_UI_CS_EXP_N, 0);
    return false;
}

static bool init_selects(void)
{
    /* Set the output latches before enabling each GPIO driver. Mask first. */
    const gpio_config_t oled = {.mode = GPIO_MODE_OUTPUT, .pin_bit_mask = 1ULL << CTRL_GPIO_UI_CS_OLED_N};
    const gpio_config_t exp = {.mode = GPIO_MODE_OUTPUT, .pin_bit_mask = 1ULL << CTRL_GPIO_UI_CS_EXP_N};
    return cs_level(CTRL_GPIO_UI_CS_OLED_N, 0) && gpio_config(&oled) == ESP_OK &&
           cs_level(CTRL_GPIO_UI_CS_EXP_N, 1) && gpio_config(&exp) == ESP_OK;
}

static bool exp_transaction(spi_transaction_t *t)
{
    if (!s_exp || !cs_level(CTRL_GPIO_UI_CS_EXP_N, 0) || !cs_level(CTRL_GPIO_UI_CS_OLED_N, 1)) return false;
    bool ok = spi_device_polling_transmit(s_exp, t) == ESP_OK;
    /* Assert the other mask before lifting EXP even on a transport error. */
    esp_rom_delay_us(UI_CS_HOLD_US);
    return cs_level(CTRL_GPIO_UI_CS_OLED_N, 0) && cs_level(CTRL_GPIO_UI_CS_EXP_N, 1) && ok;
}

static bool bus_lock(void *ctx)
{
    (void)ctx;
    if (s_cs_fault || !s_bus || xSemaphoreTake(s_bus, pdMS_TO_TICKS(UI_BUS_LOCK_TIMEOUT_MS)) != pdTRUE) return false;
    if (ui_qual_recover_locked(&s_qops)) return true;
    xSemaphoreGive(s_bus);
    return false;
}

static void bus_unlock(void *ctx)
{
    (void)ctx;
    xSemaphoreGive(s_bus);
}

/* ---------------------------------------------------------------- MCP23S08 (caller holds the lock) */
static bool exp_write_raw(void *ctx, uint8_t reg, uint8_t v)
{
    (void)ctx;
    /* Configuration has just verified IOCON.SEQOP = 0. The MCP23S08
     * increments OLAT (0x0A) to IODIR (0x00), DS20001919F section 1.3.1.
     * Reassert idle inside the same CS window as output enable. A reset
     * between transactions then cannot enable a zeroed latch. */
    uint8_t tx[4] = {UI_EXP_OPCODE_WRITE, reg, v, 0};
    spi_transaction_t t = {.length = 24, .tx_buffer = tx};
    if (reg == MCP23S08_IODIR) {
        if (v != UI_EXP_IODIR) return false;
        tx[1] = MCP23S08_OLAT;
        tx[2] = UI_EXP_OLAT_IDLE;
        tx[3] = v;
        t.length = 32;
    }
    return exp_transaction(&t);
}

static bool exp_read_raw(void *ctx, uint8_t reg, uint8_t *v)
{
    (void)ctx;
    uint8_t tx[3] = {UI_EXP_OPCODE_READ, reg, 0x00u}, rx[3] = {0};
    spi_transaction_t t = {.length = 24, .tx_buffer = tx, .rx_buffer = rx};
    if (!exp_transaction(&t)) return false;
    *v = rx[2];
    return true;
}

/* Exactly `bits` clocks with no chip select (U21 step 5): the qualification gate holds the selection. */
static bool xfer_nocs(void *ctx, const uint8_t *tx, uint8_t *rx, unsigned bits)
{
    (void)ctx;
    if (!s_qual || bits == 0u || bits > 32u) return false;
    spi_transaction_t t = {.flags = SPI_TRANS_USE_TXDATA | SPI_TRANS_USE_RXDATA, .length = bits};
    memcpy(t.tx_data, tx, bits / 8u);
    /* Only this window admits a sensor. OLAT and IODIR have been checked. */
    if (!cs_level(CTRL_GPIO_UI_CS_OLED_N, 1)) return false;
    esp_rom_delay_us(UI_QUAL_SETTLE_US);
    bool ok = spi_device_polling_transmit(s_qual, &t) == ESP_OK;
    esp_rom_delay_us(UI_QUAL_SETTLE_US);
    if (!cs_level(CTRL_GPIO_UI_CS_OLED_N, 0) || !ok) return false;
    memcpy(rx, t.rx_data, bits / 8u);
    return true;
}

static void delay_us(void *ctx, uint32_t us)
{
    (void)ctx;
    esp_rom_delay_us(us);
}

static const ui_qual_ops_t s_qops = {.bus_lock = bus_lock, .bus_unlock = bus_unlock, .exp_write = exp_write_raw,
                                     .exp_read = exp_read_raw, .xfer_nocs = xfer_nocs, .delay_us = delay_us,
                                     .ctx = NULL, .guard = &s_qual_guard};

/* Locked single transfers for the poll and the buzzer. */
static bool exp_write(uint8_t reg, uint8_t v)
{
    if (!bus_lock(NULL)) return false;
    bool ok = exp_write_raw(NULL, reg, v);
    bus_unlock(NULL);
    return ok;
}

static bool exp_read(uint8_t reg, uint8_t *v)
{
    if (!bus_lock(NULL)) return false;
    bool ok = exp_read_raw(NULL, reg, v);
    bus_unlock(NULL);
    return ok;
}

/* U21 item 1 (ui_qual.c): OLAT (GP3, GP7 high, buzzer off) before IODIR, then read-back. An absent
 * board reads 0xFF on every register (MISO pull-up), which never matches UI_EXP_IODIR. */
static bool exp_configure(void)
{
    bool present = ui_qual_exp_configure(&s_qops);
    s_buzz_written = present;
    s_buzz_last = false;
    return present;
}

/* ---------------------------------------------------------------- TMAG5170 and TMP122 (qualified) */
static bool tmag_xfer32(void *ctx, uint32_t tx, uint32_t *rx)
{
    (void)ctx;
    uint8_t t[4] = {(uint8_t)(tx >> 24), (uint8_t)(tx >> 16), (uint8_t)(tx >> 8), (uint8_t)tx}, r[4] = {0};
    if (!ui_qual_transfer(&s_qops, UI_QUAL_TMAG5170, s_buzz_last, t, r)) return false;
    *rx = ((uint32_t)r[0] << 24) | ((uint32_t)r[1] << 16) | ((uint32_t)r[2] << 8) | r[3];
    return true;
}

static uint32_t tmag_now_us(void *ctx)
{
    (void)ctx;
    return (uint32_t)esp_timer_get_time();
}

static bool tmp122_read(uint16_t *word)
{
    uint8_t t[2] = {0x00u, 0x00u}, r[2] = {0}; /* no MOSI on the TMP122 (U10): tx is don't-care */
    if (!ui_qual_transfer(&s_qops, UI_QUAL_TMP122, s_buzz_last, t, r)) return false;
    *word = (uint16_t)(((uint16_t)r[0] << 8) | r[1]);
    return true;
}


/* ---------------------------------------------------------------- SSD1322 */
static bool oled_tx(bool data, const uint8_t *p, size_t n)
{
    if (n == 0) return true;
    if (!bus_lock(NULL)) return false;
    /* Normal traffic is admitted only after idle recovery. Give each
     * OLED transaction its own CS edge and settle D/C before clocks. */
    bool ok = cs_level(CTRL_GPIO_UI_CS_OLED_N, 1) &&
              gpio_set_level((gpio_num_t)CTRL_GPIO_UI_DC, data ? 1u : 0u) == ESP_OK;
    ok = cs_level(CTRL_GPIO_UI_CS_OLED_N, 0) && ok;
    spi_transaction_t t = {.length = 8u * n, .tx_buffer = p};
    ok = ok && s_oled && spi_device_polling_transmit(s_oled, &t) == ESP_OK;
    esp_rom_delay_us(UI_CS_HOLD_US);
    bus_unlock(NULL);
    return ok;
}

/* SSD1322: the command byte with D/C low, its parameters with D/C high. */
static bool oled_cmd(uint8_t c, const uint8_t *param, size_t n)
{
    return oled_tx(false, &c, 1) && oled_tx(true, param, n);
}

#define CMD(c, ...)                                                    \
    do {                                                               \
        static const uint8_t p_[] = {__VA_ARGS__};                     \
        ok = ok && oled_cmd((c), p_, sizeof p_);                       \
    } while (0)
#define CMD0(c) do { ok = ok && oled_cmd((c), NULL, 0); } while (0)

/* Initialisation for the NHD-3.12-25664UCW2 (SSD1322, 3.3 V jumper option, C3), after the
 * Newhaven example sequence. RES# is not driven by firmware (C26: an RC power-on reset on the UI
 * board, or the expander's spare bit, which is left an input with its pull-up = not in reset). */
static bool oled_init(void)
{
    bool ok = true;
    CMD(0xFD, 0x12);       /* command unlock */
    CMD0(0xAE);            /* display off */
    CMD(0xB3, 0x91);       /* clock divider / oscillator */
    CMD(0xCA, 0x3F);       /* multiplex ratio 64 */
    CMD(0xA2, 0x00);       /* display offset */
    CMD(0xA1, 0x00);       /* start line */
    CMD(0xA0, 0x14, 0x11); /* remap: horizontal increment, nibble remap, dual COM */
    CMD(0xB5, 0x00);       /* GPIO disabled */
    CMD(0xAB, 0x01);       /* internal VDD regulator */
    CMD(0xB4, 0xA0, 0xFD); /* display enhancement A: external VSL */
    CMD(0xC1, 0x9F);       /* contrast current */
    CMD(0xC7, 0x0F);       /* master contrast */
    CMD0(0xB9);            /* default linear grey scale */
    CMD(0xB1, 0xE2);       /* phase lengths */
    CMD(0xD1, 0x82, 0x20); /* display enhancement B */
    CMD(0xBB, 0x1F);       /* pre-charge voltage */
    CMD(0xB6, 0x08);       /* second pre-charge period */
    CMD(0xBE, 0x07);       /* VCOMH */
    CMD0(0xA6);            /* normal display */
    CMD0(0xA9);            /* exit partial display */
    CMD0(0xAF);            /* display on */
    return ok;
}

static bool oled_window(void)
{
    bool ok = true;
    CMD(0x15, SSD1322_COL_START, SSD1322_COL_END);
    CMD(0x75, SSD1322_ROW_START, SSD1322_ROW_END);
    CMD0(0x5C); /* write RAM; the frame follows with D/C high */
    return ok;
}

/* ---------------------------------------------------------------- UI I/O task */
/* A board that answered again (presence retry or expander-reset recovery): every device on it may have
 * just powered up. */
static void ui_reacquired(uint32_t now, bool *oled_pending, uint32_t *oled_ready_at)
{
    platform_debounce_init(&s_deb);
    knob_init(&s_knob, now);
    memset(&s_watch, 0, sizeof s_watch);
    tmag5170_invalidate(&s_tmag); /* U21 item 8: configure the sensor again */
    portENTER_CRITICAL(&s_mux);
    platform_ui_link_reacquired(&s_link, ui_now_ms()); /* keeps a latched STOP until it is taken */
    tmp122_svc_init(&s_ui.fascia, ui_now_ms()); /* TMP122 reads 0 C until its first conversion */
    portEXIT_CRITICAL(&s_mux);
    *oled_pending = true; /* U12/U14.3: the OLED RC reset may be fresh */
    *oled_ready_at = now + UI_OLED_POWERUP_WAIT_MS;
}

static void ui_io_task(void *arg)
{
    (void)arg;
    uint32_t last_presence = 0, last_frame = 0, last_tmag = 0, last_tmp = 0;
    size_t frame_off = 0;
    bool frame_busy = false;
    bool present = false;
    bool oled_pending = s_oled_boot_failed;
    uint32_t oled_ready_at = get_time_ms() + UI_PRESENCE_MS;
    uint32_t tmag_rejects = 0, last_reject_log = 0;
    tmag5170_err_t tmag_last_reject = TMAG5170_OK;
    tmag5170_set_t diag_set = {0}; /* bench console: last accepted set */
    uint64_t diag_set_ms = 0;
    bool diag_have_set = false;
    char diag_l1[32] = "", diag_l2[32] = ""; /* test screen text last rendered */

    portENTER_CRITICAL(&s_mux);
    present = s_ui.present;
    portEXIT_CRITICAL(&s_mux);
    knob_init(&s_knob, get_time_ms());

    for (;;) {
        uint32_t now = get_time_ms();

        /* Lost board: try to re-acquire once per UI_PRESENCE_MS. Loss itself is detected per poll below. */
        if (!present && now - last_presence >= UI_PRESENCE_MS) {
            last_presence = now;
            present = exp_configure();
            if (present) {
                ui_reacquired(now, &oled_pending, &oled_ready_at);
                diag_have_set = false;
                frame_busy = false;
                last_tmag = last_tmp = now;
                ESP_LOGI(TAG, "UI board present");
            }
        }
        uint8_t stable = 0xFFu;
        int steps = 0;
        bool buzz = false;
        uint8_t diag_raw = 0xFFu;
        bool diag_raw_ok = false, controls_ok = false;
        if (present) {
            /* A valid poll = the GPIO read worked AND the IODIR read-back is the configured value (a
             * power loss resets it to 0xFF; a stuck MISO reads 0x00 / 0xFF). One bad poll only skips
             * the sample; UI_LOST_STOP_MS without a good one is "UI lost". */
            uint8_t raw = 0xFFu, iodir = 0xFFu;
            bool gpio_ok = exp_read(MCP23S08_GPIO, &raw);
            /* An observed Stop must not wait for a
             * debounce run, the next sensor pass or the display. Release
             * still requires 15 trusted high samples. Err toward a stop if
             * the configuration checks that follow also fail. */
            if (gpio_ok && !(raw & UI_BIT_BTN_STOP)) {
                s_deb.stable &= (uint8_t)~UI_BIT_BTN_STOP;
                portENTER_CRITICAL(&s_mux);
                s_gate.armed = false;
                s_ui.stop_pending = true;
                portEXIT_CRITICAL(&s_mux);
            }
            bool iodir_ok = exp_read(MCP23S08_IODIR, &iodir);
            uint8_t polarity = 0xFFu;
            bool ipol_ok = exp_read(MCP23S08_IPOL, &polarity);
            bool ok = gpio_ok && iodir_ok && iodir == UI_EXP_IODIR && ipol_ok && polarity == 0;
            /* A live inverted input could hide Stop. Treat it as a loss immediately. */
            /* U21 item 8: IODIR back at a value other than 0x37 on two polls in a row = the expander
             * reset. Both selects float high through their pull-ups; restore the configuration now and
             * count the outage as a UI loss (U14 item 2: a press in it was not seen). */
            diag_raw = raw;
            diag_raw_ok = ok;
            if (ui_exp_watch_step(&s_watch, iodir_ok, iodir) == UI_EXP_RESET || (ipol_ok && polarity != 0)) {
                s_exp_resets++;
                ESP_LOGE(TAG, "MCP23S08 config (IODIR 0x%02X IPOL 0x%02X): STOP requested, re-configuring", iodir, polarity);
                portENTER_CRITICAL(&s_mux);
                platform_ui_link_reset_seen(&s_link);
                portEXIT_CRITICAL(&s_mux);
                if (exp_configure()) {
                    ui_reacquired(now, &oled_pending, &oled_ready_at);
                    frame_busy = false;
                    diag_have_set = false;
                    last_tmag = last_tmp = now;
                    ok = false; /* this poll's inputs are from before the reset */
                } else {
                    present = false;
                    last_presence = now;
                }
            }
            portENTER_CRITICAL(&s_mux);
            uint64_t polled_ms = ui_now_ms();
            bool gap = polled_ms - s_link.last_good_ms > UI_LOST_STOP_MS;
            bool lost = platform_ui_link_poll(&s_link, polled_ms, ok, UI_LOST_STOP_MS);
            if (gap || !ok) {
                s_gate.armed = false;
                platform_debounce_gap(&s_deb);
            }
            portEXIT_CRITICAL(&s_mux);
            if (gap) {
                /* Do not carry a seating window across a scheduler stall,
                 * including a delay invisible to the short knob clock. */
                knob_init(&s_knob, now);
                diag_have_set = false;
            }
            if (!present) {
                ESP_LOGE(TAG, "UI board does not re-configure: STOP requested");
            } else if (ok) {
                controls_ok = true;
                stable = platform_debounce_step(&s_deb, raw, UI_DEBOUNCE_POLLS);
            } else if (lost) {
                present = false; /* lost: buttons read released, STOP request latched */
                ESP_LOGE(TAG, "UI board lost > %u ms: STOP requested", (unsigned)UI_LOST_STOP_MS);
                last_presence = now;
            } else {
                stable = s_deb.stable; /* Keep confirmed Stop. Never arm on an invalid poll. */
            }
        }

        /* Knob: one TMAG5170 set every 5 ms (U23), interpreted by knob.c (U24, U25). */
        knob_out_t ko;
        bool knob_polled = false, temp_polled = false;
        if (present && now - last_tmag >= TMAG5170_POLL_MS) {
            last_tmag = now;
            knob_polled = true;
            tmag5170_set_t set;
            bool was_ready = s_tmag.ready;
            tmag5170_err_t e = tmag5170_poll(&s_tmag, now, &set);
            if (set.valid) {
                diag_set = set;
                diag_set_ms = ui_now_ms();
                diag_have_set = true;
            }
            knob_update(&s_knob, now, set.valid, set.x_mt, set.y_mt, set.z_mt, &ko);
            steps = ko.steps;
            if (s_tmag.ready && !was_ready) {
                ESP_LOGI(TAG, "TMAG5170 configured (init %u)", (unsigned)s_tmag.n_init);
            } else if (!s_tmag.ready && was_ready) {
                ESP_LOGW(TAG, "TMAG5170 out of service: %s", tmag5170_err_name(e));
            } else if (e != TMAG5170_OK && e != TMAG5170_ERR_NOT_READY) { /* a rejected set or a failed init */
                tmag_rejects++;
                tmag_last_reject = e;
            }
            /* Rejected sets and failed inits: at most one summary line a second. */
            if (tmag_rejects && now - last_reject_log >= 1000u) {
                ESP_LOGW(TAG, "TMAG5170 %s: %u failure(s) in the last second (last: %s)",
                         s_tmag.ready ? "running" : "not configured", (unsigned)tmag_rejects,
                         tmag5170_err_name(tmag_last_reject));
                tmag_rejects = 0;
                last_reject_log = now;
            }
            if (ko.state_changed)
                ESP_LOGI(TAG, "knob %s (|B| %.1f mT, angle %.1f deg)", knob_state_name(ko.state), (double)ko.b_mt,
                         (double)ko.angle_deg);
            if (ko.push_edge) ESP_LOGI(TAG, "knob pushed (|B| %.1f mT)", (double)ko.b_mt);
        }

        /* Fascia temperature: one TMP122 word a second (U10, U21). */
        if (present && now - last_tmp >= TMP122_POLL_MS) {
            temp_polled = true;
            last_tmp = now;
            uint16_t word = 0;
            const uint64_t sampled_ms = ui_now_ms();
            bool xok = tmp122_read(&word);
            portENTER_CRITICAL(&s_mux);
            tmp122_svc_update(&s_ui.fascia, sampled_ms, xok, word);
            portEXIT_CRITICAL(&s_mux);
        }

        /* Heating interlock: one sample per knob update, and "not seated" on every pass without a board
         * (a missing knob poll is caught by the gate's own 100 ms). */
        bool seated = present && s_knob.state == KNOB_PRESENT;
        bool released = controls_ok && !s_knob.pushed &&
                        platform_debounce_released(&s_deb, UI_BUTTONS_MASK, UI_DEBOUNCE_POLLS);

        portENTER_CRITICAL(&s_mux);
        bool was_seated = s_gate.seated;
        if (knob_polled || !present) knob_gate_sample(&s_gate, now, seated, released);
        /* Stop or Back wins even during debounce. A held Start cannot be
         * admitted later just because the other control was released. */
        const uint8_t inhibit = UI_BIT_BTN_STOP | UI_BIT_BTN_BACK;
        if (!controls_ok || (stable & diag_raw & inhibit) != inhibit || s_knob.pushed)
            s_gate.armed = false;
        bool now_seated = s_gate.seated;
        s_ui.present = present;
        s_ui.inputs = present ? stable : 0xFFu;
        s_ui.knob = present ? s_knob.state : KNOB_ABSENT;
        s_ui.knob_pushed = present && s_knob.pushed;
        if (!present || s_knob.state != KNOB_PRESENT) {
            s_ui.enc_steps = 0; /* no knob, no pending turns */
        } else {
            int v = s_ui.enc_steps + steps;
            s_ui.enc_steps = (int16_t)(v > 100 ? 100 : v < -100 ? -100 : v);
        }
        buzz = platform_buzzer_output(&s_ui.buzzer, now);
        /* Bench console copy (platform_ui_diag): plain fields the UI task owns. */
        platform_ui_diag_t *d = &s_ui.diag;
        d->raw_ok = present && diag_raw_ok;
        if (d->raw_ok) d->raw_inputs = diag_raw;
        d->tmag_ready = s_tmag.ready;
        d->tmag_have_set = diag_have_set;
        d->x_mt = diag_set.x_mt;
        d->y_mt = diag_set.y_mt;
        d->z_mt = diag_set.z_mt;
        d->set_count = diag_set.set_count;
        s_ui.set_ms = diag_set_ms;
        d->tmag_n_init = s_tmag.n_init;
        d->tmag_n_sets = s_tmag.n_sets;
        d->tmag_n_bad = s_tmag.n_bad;
        d->tmag_n_retry = s_tmag.n_retry;
        d->tmag_last_err = (int)s_tmag.last_err;
        d->exp_resets = s_exp_resets;
        /* Bench test screen: up until its deadline (or taken down by the console), then the normal lines. */
        bool screen = s_ui.diag_screen_on && (int32_t)(s_ui.diag_screen_until - now) > 0;
        if (s_ui.diag_screen_on && !screen) {
            s_ui.diag_screen_on = false;
            s_ui.dirty = true;
        }
        knob_state_t screen_knob = s_ui.knob;
        bool screen_pushed = s_ui.knob_pushed;
        portEXIT_CRITICAL(&s_mux);
        if (!screen) {
            diag_l1[0] = diag_l2[0] = '\0';
        } else {
            /* 5 x 7 font: upper case only (platform_oled_render). 1 = pressed. */
            char l1[32], l2[32];
            snprintf(l1, sizeof l1, "DIAG UI OK KNOB %s%s",
                     screen_knob == KNOB_PRESENT ? "PRESENT" : screen_knob == KNOB_ACQUIRING ? "ACQ" : "ABSENT",
                     screen_pushed ? " PUSH" : "");
            snprintf(l2, sizeof l2, "%s START %d STOP %d BACK %d", DIAG_BOARD_REV, (stable & UI_BIT_BTN_START) == 0,
                     (stable & UI_BIT_BTN_STOP) == 0, (stable & UI_BIT_BTN_BACK) == 0);
            if (strcmp(l1, diag_l1) != 0 || strcmp(l2, diag_l2) != 0) {
                memcpy(diag_l1, l1, sizeof diag_l1);
                memcpy(diag_l2, l2, sizeof diag_l2);
                portENTER_CRITICAL(&s_mux);
                s_ui.dirty = true;
                portEXIT_CRITICAL(&s_mux);
            }
        }
        if (was_seated && !now_seated) ESP_LOGW(TAG, "knob not seated: STOP requested, Start needs the knob back");

        if (present && (!s_buzz_written || buzz != s_buzz_last)) {
            s_buzz_written = exp_write(MCP23S08_OLAT, ui_qual_olat_idle(buzz));
            s_buzz_last = buzz;
        }

        /* Poll controls first. Never add display initialization, window or
         * payload work to a sensor pass. Retry deadlines survive wrapping. */
        bool display_slot = present && controls_ok && !knob_polled && !temp_polled;
        if (display_slot && oled_pending && (int32_t)(now - oled_ready_at) >= 0) {
            display_slot = false;
            if (oled_init()) {
                oled_pending = false;
                portENTER_CRITICAL(&s_mux);
                s_ui.dirty = true;
                portEXIT_CRITICAL(&s_mux);
            } else {
                /* Keep polling controls. Inhibit frame traffic until the whole init sequence succeeds. */
                oled_ready_at = now + UI_PRESENCE_MS;
            }
        }

        /* Screen: render when dirty, then one chunk per permitted poll. */
        if (display_slot && !oled_pending && !frame_busy && now - last_frame >= UI_FRAME_MIN_MS) {
            char l1[32], l2[32];
            bool dirty;
            portENTER_CRITICAL(&s_mux);
            dirty = s_ui.dirty;
            s_ui.dirty = false;
            memcpy(l1, s_ui.line1, sizeof l1);
            memcpy(l2, s_ui.line2, sizeof l2);
            portEXIT_CRITICAL(&s_mux);
            if (diag_l1[0] != '\0') { /* bench test screen in place of the state text */
                memcpy(l1, diag_l1, sizeof l1);
                memcpy(l2, diag_l2, sizeof l2);
            }
            if (dirty) {
                platform_oled_render(s_fb, l1, l2);
                frame_busy = oled_window();
                if (!frame_busy) {
                    portENTER_CRITICAL(&s_mux);
                    s_ui.dirty = true; /* retry from the first column command at the next frame slot */
                    portEXIT_CRITICAL(&s_mux);
                }
                frame_off = 0;
                last_frame = now;
            }
        } else if (display_slot && !oled_pending && frame_busy) {
            size_t n = sizeof s_fb - frame_off;
            if (n > UI_FRAME_CHUNK) n = UI_FRAME_CHUNK;
            if (!oled_tx(true, &s_fb[frame_off], n)) {
                frame_busy = false;
                portENTER_CRITICAL(&s_mux);
                s_ui.dirty = true; /* retry the whole frame */
                portEXIT_CRITICAL(&s_mux);
            } else {
                frame_off += n;
                if (frame_off >= sizeof s_fb) frame_busy = false;
            }
        }

        vTaskDelay(pdMS_TO_TICKS(UI_POLL_PERIOD_MS));
    }
}

bool platform_ui_init(void)
{
    if (s_init_done) return platform_ui_present();
    s_init_done = true;
    ESP_LOGI(TAG, "RFQ03 UI v2 INHIBITED");

    s_bus = xSemaphoreCreateMutexStatic(&s_bus_buf);
    if (!init_selects()) return false;
    spi_device_interface_config_t oled = {.mode = UI_SPI_MODE, .clock_speed_hz = UI_OLED_SPI_CLOCK_HZ,
                                          .spics_io_num = -1, .queue_size = 1};
    /* exp_transaction handles CS setup, overlap and hold. */
    spi_device_interface_config_t exp = {.mode = UI_SPI_MODE, .clock_speed_hz = UI_EXP_SPI_CLOCK_HZ,
                                         .spics_io_num = -1, .queue_size = 1};
    /* Qualified TMAG5170 / TMP122 frames: no hardware chip select (U21 step 5), <= 2.5 MHz (U22). */
    spi_device_interface_config_t qual = {.mode = UI_SPI_MODE, .clock_speed_hz = UI_QUAL_SPI_CLOCK_HZ,
                                          .spics_io_num = -1, .queue_size = 1};
    if (spi_bus_add_device(SPI3_HOST, &oled, &s_oled) != ESP_OK) s_oled = NULL;
    if (spi_bus_add_device(SPI3_HOST, &exp, &s_exp) != ESP_OK) s_exp = NULL;
    if (spi_bus_add_device(SPI3_HOST, &qual, &s_qual) != ESP_OK) s_qual = NULL;
    if (!s_bus || !s_oled || !s_exp || !s_qual) {
        ESP_LOGE(TAG, "UI SPI3 devices not added (bus missing?): no UI");
        return false;
    }
    tmag5170_ops_t tops = {.xfer32 = tmag_xfer32, .now_us = tmag_now_us, .ctx = NULL};
    tmag5170_attach(&s_tmag, &tops);
    tmp122_svc_init(&s_ui.fascia, ui_now_ms());

    bool present = exp_configure();
    if (present) {
        platform_debounce_init(&s_deb);
        /* U12/U14.3: first OLED write no earlier than 30 ms after UI power-up; the UI rail is on from
         * controller power-up, so time since boot is a lower bound. */
        uint32_t wait = platform_ui_powerup_wait_remaining_ms(get_time_ms(), 0u, UI_OLED_POWERUP_WAIT_MS);
        if (wait > 0u) vTaskDelay(pdMS_TO_TICKS(wait) + 1u);
        s_oled_boot_failed = !oled_init();
        if (s_oled_boot_failed) ESP_LOGE(TAG, "SSD1322 init transfer failed, retry scheduled");
    } else {
        ESP_LOGE(TAG, "MCP23S08 not answering on CS_EXP# (GPIO%d): UI board absent", CTRL_GPIO_UI_CS_EXP_N);
    }
    portENTER_CRITICAL(&s_mux);
    platform_ui_link_init(&s_link, ui_now_ms());
    knob_gate_init(&s_gate, get_time_ms()); /* boot: no Start until the knob is seated and the controls released */
    s_ui.present = present;
    s_ui.dirty = true;
    portEXIT_CRITICAL(&s_mux);

    if (xTaskCreatePinnedToCore(ui_io_task, "ui_io", 4096, NULL, 2, NULL, 0) != pdPASS) {
        ESP_LOGE(TAG, "UI I/O task not created");
        portENTER_CRITICAL(&s_mux);
        s_ui.present = false;
        portEXIT_CRITICAL(&s_mux);
        return false;
    }
    return present;
}

/* Caller holds s_mux. A stalled writer cannot refresh its own status. */
static bool ui_present_locked(uint64_t now)
{
    return s_ui.present && now - s_link.last_good_ms <= UI_LOST_STOP_MS;
}

static bool knob_fresh_locked(uint64_t now)
{
    return ui_present_locked(now) && s_ui.diag.tmag_have_set && now - s_ui.set_ms < KNOB_LOST_MS;
}

bool platform_ui_present(void)
{
    portENTER_CRITICAL(&s_mux);
    bool p = ui_present_locked(ui_now_ms());
    portEXIT_CRITICAL(&s_mux);
    return p;
}

bool platform_ui_fascia_temperature(float *temp_c)
{
    portENTER_CRITICAL(&s_mux);
    bool ok = tmp122_svc_get(&s_ui.fascia, ui_now_ms(), temp_c);
    portEXIT_CRITICAL(&s_mux);
    return ok;
}

float platform_ui_fascia_derate_temp_c(void)
{
    portENTER_CRITICAL(&s_mux);
    float t = tmp122_svc_derate_temp_c(&s_ui.fascia, ui_now_ms());
    portEXIT_CRITICAL(&s_mux);
    return t;
}

knob_state_t platform_ui_knob_state(bool *pushed)
{
    portENTER_CRITICAL(&s_mux);
    bool fresh = knob_fresh_locked(ui_now_ms());
    knob_state_t k = fresh ? s_ui.knob : KNOB_ABSENT;
    if (pushed) *pushed = fresh && s_ui.knob_pushed;
    portEXIT_CRITICAL(&s_mux);
    return k;
}

bool platform_ui_diag(platform_ui_diag_t *out)
{
    portENTER_CRITICAL(&s_mux);
    uint64_t stamp = ui_now_ms();
    uint32_t now = (uint32_t)stamp;
    bool fresh = knob_fresh_locked(stamp);
    *out = s_ui.diag;
    out->present = ui_present_locked(stamp);
    out->raw_ok &= out->present;
    out->tmag_ready &= out->present;
    uint64_t age = out->tmag_have_set ? stamp - s_ui.set_ms : 0u;
    out->set_age_ms = age > UINT32_MAX ? UINT32_MAX : (uint32_t)age;
    out->inputs = out->present ? s_ui.inputs : 0xffu;
    out->knob = fresh ? s_ui.knob : KNOB_ABSENT;
    out->pushed = fresh && s_ui.knob_pushed;
    out->enc_steps = fresh ? s_ui.enc_steps : 0;
    out->fascia_have = s_ui.fascia.have;
    out->fascia_n_ok = s_ui.fascia.n_ok;
    out->fascia_n_fail = s_ui.fascia.n_fail;
    out->fascia_valid = tmp122_svc_get(&s_ui.fascia, stamp, &out->fascia_c);
    out->test_screen = s_ui.diag_screen_on && (int32_t)(s_ui.diag_screen_until - now) > 0;
    portEXIT_CRITICAL(&s_mux);
    return out->present;
}

void platform_ui_diag_screen(uint32_t duration_ms)
{
    uint32_t now = get_time_ms();
    portENTER_CRITICAL(&s_mux);
    if (duration_ms == 0u) {
        if (s_ui.diag_screen_on) s_ui.dirty = true; /* the UI task drops it at its next pass */
        s_ui.diag_screen_until = now;
    } else {
        s_ui.diag_screen_on = true;
        s_ui.diag_screen_until = now + duration_ms;
    }
    portEXIT_CRITICAL(&s_mux);
}

/* ---------------------------------------------------------------- state machine API */
static void set_line(char *dst, size_t n, const char *s)
{
    size_t i = 0;
    for (; s && s[i] && i + 1 < n; i++) dst[i] = s[i];
    dst[i] = '\0';
}

void display_show_message(const char *msg)
{
    portENTER_CRITICAL(&s_mux);
    set_line(s_ui.line1, sizeof s_ui.line1, msg);
    s_ui.dirty = true;
    portEXIT_CRITICAL(&s_mux);
}

void display_update_temperature(float temp)
{
    char b[16];
    platform_fmt_temperature(b, sizeof b, temp);
    portENTER_CRITICAL(&s_mux);
    if (strcmp(b, s_ui.line2) != 0) {
        set_line(s_ui.line2, sizeof s_ui.line2, b);
        s_ui.dirty = true;
    }
    portEXIT_CRITICAL(&s_mux);
}

void display_update_countdown(uint16_t seconds)
{
    char b[16];
    platform_fmt_countdown(b, sizeof b, seconds);
    portENTER_CRITICAL(&s_mux);
    if (strcmp(b, s_ui.line2) != 0) {
        set_line(s_ui.line2, sizeof s_ui.line2, b);
        s_ui.dirty = true;
    }
    portEXIT_CRITICAL(&s_mux);
}

void display_show_fault(fault_code_t code)
{
    const char *name = state_machine_get_fault_string(code);
    portENTER_CRITICAL(&s_mux);
    set_line(s_ui.line1, sizeof s_ui.line1, "FAULT");
    set_line(s_ui.line2, sizeof s_ui.line2, name);
    s_ui.dirty = true;
    portEXIT_CRITICAL(&s_mux);
}

void buzzer_beep(uint32_t duration_ms)
{
    uint32_t now = get_time_ms();
    portENTER_CRITICAL(&s_mux);
    platform_buzzer_beep(&s_ui.buzzer, now, duration_ms);
    portEXIT_CRITICAL(&s_mux);
}

void buzzer_beep_continuous(void)
{
    portENTER_CRITICAL(&s_mux);
    platform_buzzer_continuous(&s_ui.buzzer);
    portEXIT_CRITICAL(&s_mux);
}

void buzzer_stop(void)
{
    portENTER_CRITICAL(&s_mux);
    platform_buzzer_stop(&s_ui.buzzer);
    portEXIT_CRITICAL(&s_mux);
}

bool button_is_pressed(button_id_t button)
{
    bool pressed = false;
    portENTER_CRITICAL(&s_mux);
    uint64_t full_now = ui_now_ms();
    uint32_t now = (uint32_t)full_now;
    uint8_t in = s_ui.inputs;
    bool enabled = (s_ui.enabled & (1u << (unsigned)button)) != 0;
    /* UI lost for > UI_LOST_STOP_MS: STOP reads pressed (even if disabled) until the loss has been
     * reported once after recovery; the state machine's existing stop path ends heating and START
     * still needs a deliberate press (never an auto-restart). */
    if (button == BUTTON_STOP && (full_now - s_link.last_good_ms) > UI_LOST_STOP_MS) {
        platform_ui_link_reset_seen(&s_link);
        s_gate.armed = false;
    }
    if (button == BUTTON_STOP && s_ui.stop_pending) {
        s_ui.stop_pending = false;
        pressed = true;
    } else if (button == BUTTON_STOP && platform_ui_link_take_stop(&s_link)) {
        pressed = true;
    } else if (button == BUTTON_STOP && knob_gate_take_stop(&s_gate, now)) {
        /* Knob not seated (lifted, invalid set, stale) or an inhibit not yet taken (SPEC lines 50-51):
         * the same stop path, regardless of the enabled mask. */
        pressed = true;
    } else if (ui_present_locked(full_now) && enabled) {
        switch (button) {
        /* Never a restart by itself: only with the knob seated and every control seen released since
         * (knob_gate). */
        case BUTTON_START:
            pressed = s_link.ok && (full_now - s_link.last_good_ms) <= UI_LOST_STOP_MS &&
                      knob_gate_take_start(&s_gate, now, (in & UI_BIT_BTN_START) == 0);
            /* IDLE polls Start alone. Only an accepted new press after a
             * verified release can retire a Stop seen while idle. */
            if (pressed) s_ui.stop_pending = false;
            break;
        case BUTTON_STOP: pressed = (in & UI_BIT_BTN_STOP) == 0; break;
        case BUTTON_BACK: pressed = (in & UI_BIT_BTN_BACK) == 0; break;
        /* One knob step (15 degrees, knob.h) = one TEMP_UP / TEMP_DOWN press, consumed by the read. */
        case BUTTON_TEMP_UP:
            if (s_ui.enc_steps > 0) { s_ui.enc_steps--; pressed = true; }
            break;
        case BUTTON_TEMP_DOWN:
            if (s_ui.enc_steps < 0) { s_ui.enc_steps++; pressed = true; }
            break;
        default: break;
        }
    }
    portEXIT_CRITICAL(&s_mux);
    return pressed;
}

void button_set_enabled(button_id_t button, bool enabled)
{
    if ((unsigned)button >= 8u) return;
    portENTER_CRITICAL(&s_mux);
    /* IDLE entry must see a fresh release even if Start was held across cooldown. */
    if (button == BUTTON_START) s_gate.armed = false;
    if (enabled) s_ui.enabled |= (uint8_t)(1u << (unsigned)button);
    else s_ui.enabled &= (uint8_t)~(1u << (unsigned)button);
    portEXIT_CRITICAL(&s_mux);
}

/* No indicator LED exists on this hardware: C26 deleted J5/J6/J8 and the UI board's MCP23S08 bits
 * are allocated to buttons, the buzzer and the two qualified selects (U20). The pattern is kept for
 * diagnostics only; the OLED carries the state text. */
void led_set_pattern(led_pattern_t pattern)
{
    portENTER_CRITICAL(&s_mux);
    s_ui.led = pattern;
    portEXIT_CRITICAL(&s_mux);
}

#endif /* ESP_PLATFORM */
