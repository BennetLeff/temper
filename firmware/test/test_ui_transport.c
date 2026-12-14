/* Exercise the full UI task and ESP32 transport on the host. Mock only GPIO,
 * SPI and scheduler primitives. The TMAG model has independent register and
 * CRC tests. Simulated ticks are scenarios, never physical timing evidence. */
#include <assert.h>
#include <setjmp.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#define main tmag_unit_tests
#include "test_tmag5170.c"
#undef main

typedef const int *spi_device_handle_t;
typedef int gpio_num_t, portMUX_TYPE, SemaphoreHandle_t, StaticSemaphore_t;
typedef struct { int mode; uint64_t pin_bit_mask; } gpio_config_t;
typedef struct { int mode, clock_speed_hz, spics_io_num, queue_size; } spi_device_interface_config_t;
typedef struct {
    unsigned flags, length;
    const void *tx_buffer;
    void *rx_buffer;
    uint8_t tx_data[4], rx_data[4];
} spi_transaction_t;
enum { ESP_OK = 0, GPIO_MODE_OUTPUT = 1, SPI_TRANS_USE_TXDATA = 1, SPI_TRANS_USE_RXDATA = 2,
       SPI3_HOST = 3, pdTRUE = 1, pdPASS = 1, portMUX_INITIALIZER_UNLOCKED = 0 };
static unsigned mutex, critical, devices;
static uint64_t clock_ms;
static uint32_t micros;
static int64_t esp_timer_get_time(void) { return (int64_t)(clock_ms * 1000u + micros); }
static void esp_rom_delay_us(unsigned us) { micros += us; }
uint32_t get_time_ms(void) { return (uint32_t)clock_ms; }
#define pdMS_TO_TICKS(ms) (ms)
#define xSemaphoreCreateMutexStatic(p) (*(p) = 1)
#define xSemaphoreTake(b,t) (assert((b) && !mutex && (t) > 0), ++mutex)
#define xSemaphoreGive(b) do { assert((b) && mutex == 1); --mutex; } while (0)
#define portENTER_CRITICAL(p) do { assert(*(p) == 0 && !critical); ++critical; } while (0)
#define portEXIT_CRITICAL(p) do { assert(*(p) == 0 && critical == 1); --critical; } while (0)
#define ESP_LOGE(tag,...) do { (void)(tag); if (0) printf(__VA_ARGS__); } while (0)
#define ESP_LOGW ESP_LOGE
#define ESP_LOGI ESP_LOGE
#define xTaskCreatePinnedToCore(fn,...) ((void)(fn), pdPASS)
static void vTaskDelay(unsigned ticks);
static int gpio_set_level(int pin, unsigned value);
static int gpio_config(const gpio_config_t *cfg)
{
    assert(cfg->mode == GPIO_MODE_OUTPUT && (cfg->pin_bit_mask == (1ULL << 47) || cfg->pin_bit_mask == (1ULL << 48)));
    return 0;
}
static int spi_bus_add_device(int host, const spi_device_interface_config_t *cfg, spi_device_handle_t *handle)
{
    assert(host == 3 && cfg->spics_io_num == -1 && !cfg->mode);
    static int ids[3];
    assert(devices < 3);
    *handle = &ids[devices++];
    return 0;
}
static int spi_device_polling_transmit(spi_device_handle_t handle, spi_transaction_t *t);

#define TEMPER_UI_HOST_TEST 1
#include "../main/platform/ui_esp32.c"

const char *state_machine_get_fault_string(fault_code_t c) { (void)c; return "test"; }

/* J7.9 and J7.12, then NAND U9 and OR U10. Track real select transitions,
 * not just the request bits. No 0-clock pulses or expander/OLED overlap
 * during clocks. Read/write opcodes and pin assignments are literals. */
static struct {
    uint8_t reg[11], buttons;
    unsigned oled, exp, dc, sensor, clocks, starts, ends, transfers, gpio_calls, gpio_fail;
    unsigned drop_idle, lost, display_calls, fail_display, pixels, frames, gpio_reads;
    bool drop_select, report_loss, fail_sensor, fail_read, on_tick, display_tick, sensor_tick;
    bool fail_input, corrupt_olat, reset_enabled, stop_seen;
    unsigned startup_bits;
    bool report_cut;
    unsigned enter_us, tick, until;
} bus;
static jmp_buf done;

static void check_gate(void)
{
    unsigned low = (~bus.reg[10] & ~bus.reg[0]) & 0x88u;
    unsigned selected = bus.oled && bus.exp ? low : 0;
    assert(selected != 0x88u);
    if (selected == bus.sensor) return;
    if (selected) {
        assert(!bus.sensor && mutex);
        ++bus.starts;
        bus.enter_us = micros;
        bus.clocks = 0;
    } else {
        assert(bus.clocks == (bus.sensor == 8u ? 32u : 16u));
        ++bus.ends;
    }
    bus.sensor = selected;
}

static int gpio_set_level(int pin, unsigned value)
{
    assert(!critical && value < 2);
    if (++bus.gpio_calls == bus.gpio_fail) return -1;
    if (pin == 47) bus.oled = value;
    else if (pin == 48) bus.exp = value;
    else { assert(pin == 45); bus.dc = value; }
    check_gate();
    return 0;
}

static int spi_device_polling_transmit(spi_device_handle_t handle, spi_transaction_t *t)
{
    assert(mutex && !critical && !s_cs_fault);
    ++bus.transfers;
    if (handle == s_exp) {
        assert(bus.oled && !bus.exp && !bus.sensor);
        const uint8_t *p = t->tx_buffer;
        uint8_t addr = p[1];
        assert(addr <= 10);
        micros += (t->length + 4u) / 5u;
        if (p[0] == 0x41) {
            assert(t->length == 24 && t->rx_buffer);
            uint8_t v = bus.reg[addr];
            if (addr == 9) {
                ++bus.gpio_reads;
                if (bus.fail_input) return -1;
                v = bus.buttons ^ bus.reg[1];
            }
            if (addr == 10 && bus.fail_read) return -1;
            ((uint8_t *)t->rx_buffer)[2] = v ^ (addr == 10 && bus.corrupt_olat ? 1 : 0);
        } else {
            assert(p[0] == 0x40 && !t->rx_buffer && addr != 0);
            if (t->length == 32) {
                assert(addr == 10 && p[2] == 0x88 && p[3] == 0x37 && bus.reg[5] == 0);
                /* Only complete bytes take effect. In-frame reset discards
                 * remaining bits, as in the archived startup model. */
                if (bus.startup_bits >= 24) bus.reg[10] = p[2];
                if (bus.startup_bits >= 32) bus.reg[0] = p[3];
                if (bus.reset_enabled) {
                    memset(bus.reg, 0, sizeof bus.reg);
                    bus.reg[0] = 0xff;
                }
                check_gate();
                if (bus.report_cut) return -1;
            } else {
                assert(t->length == 24);
                if (addr == 10 && (p[2] & 0x88) == 0x88 && bus.drop_idle) {
                    --bus.drop_idle;
                    ++bus.lost;
                    return bus.report_loss ? -1 : 0;
                }
                if (addr == 10 && (p[2] & 0x88) != 0x88 && bus.drop_select) return 0;
                bus.reg[addr] = p[2];
            }
        }
        check_gate();
        return 0;
    }
    if (handle == s_oled) {
        assert(!bus.oled && bus.exp && !bus.sensor && !bus.sensor_tick);
        assert(t->length && t->length <= 128u * 8u);
        bus.display_tick = true;
        micros += t->length / 8u;
        ++bus.display_calls;
        if (bus.fail_display == bus.display_calls || bus.fail_display == UINT32_MAX) return -1;
        if (!bus.dc && *(const uint8_t *)t->tx_buffer == 0x5c) bus.pixels = 0;
        if (t->length == 1024u) {
            assert(bus.dc && t->tx_buffer == s_fb + bus.pixels);
            bus.pixels += 128;
            if (bus.pixels == 8192) ++bus.frames;
        }
        return 0;
    }
    assert(handle == s_qual && bus.sensor && !bus.display_tick && !bus.clocks);
    assert(micros - bus.enter_us >= 1);
    bus.sensor_tick = true;
    bus.clocks = t->length;
    micros += t->length; /* model 1 MHz */
    if (bus.fail_sensor) return -1;
    if (bus.sensor == 8) {
        assert(t->length == 32);
        uint32_t v = 0, rx = 0;
        for (unsigned i = 0; i < 4; ++i) v = v * 256 + t->tx_data[i];
        assert(model_xfer(NULL, v, &rx));
        for (unsigned i = 0; i < 4; ++i) t->rx_data[i] = (uint8_t)(rx >> (24u - 8u*i));
    } else {
        assert(t->length == 16 && bus.sensor == 128);
        t->rx_data[0] = 0x0c;
        t->rx_data[1] = 0x87;
    }
    return 0;
}

static void setup(unsigned failure)
{
    assert(!mutex && !critical);
    memset(&bus, 0, sizeof bus);
    bus.oled = bus.exp = 1;
    bus.reg[0] = bus.buttons = 0xff;
    bus.fail_display = failure;
    bus.startup_bits = 32;
    model_reset();
    devices = micros = 0;
    clock_ms = UINT32_MAX - 80u;
    s_init_done = s_cs_fault = s_buzz_written = s_buzz_last = false;
    s_exp_resets = 0;
    memset(&s_qual_guard, 0, sizeof s_qual_guard);
    memset(&s_ui, 0, sizeof s_ui);
    memset(&s_watch, 0, sizeof s_watch);
    s_ui.inputs = s_ui.enabled = 0xff;
    assert(platform_ui_init() && devices == 3);
    bus.display_tick = false;
}

static bool transfer(unsigned dev, bool buzz)
{
    uint8_t a[4] = {0}, b[4] = {0};
    bool ok = ui_qual_transfer(&s_qops, dev, buzz, a, b);
    assert(!mutex && !critical && !bus.sensor && bus.starts == bus.ends);
    return ok;
}

static void test_release(void)
{
    unsigned lost = 0;
    for (unsigned dev = 0; dev < 2; ++dev) for (unsigned buzz = 0; buzz < 2; ++buzz)
        for (unsigned reported = 0; reported < 2; ++reported) {
            setup(0);
            bus.report_loss = reported;
            bus.drop_idle = 300;
            assert(!transfer(dev, buzz) && s_qual_guard.pending);
            unsigned calls = bus.display_calls;
            for (unsigned i = 0; i < 99; ++i) {
                assert(!oled_tx(false, (const uint8_t *)"x", 1));
                assert(!bus.sensor && !mutex && bus.starts == 1 && bus.ends == 1);
            }
            assert(bus.lost == 300 && bus.display_calls == calls);
            lost += bus.lost;
            bus.corrupt_olat = true;
            assert(!transfer(dev, buzz) && bus.starts == 1);
            bus.corrupt_olat = false;
            bus.fail_read = true;
            assert(!transfer(dev, buzz) && bus.starts == 1);
            bus.fail_read = false;
            assert(transfer(dev, buzz) && !s_qual_guard.pending && bus.starts == 2);
            assert(bus.reg[10] == (buzz ? 0xc8 : 0x88));
            bus.drop_select = true;
            assert(!transfer(dev, buzz) && bus.starts == 2);
            bus.drop_select = false;
            bus.fail_sensor = true;
            assert(!transfer(dev, buzz) && bus.starts == 3);
        }
    printf("%u release losses across both sensors, both buzzer states and both error modes. Recovery verified.\n", lost);
    for (unsigned bits = 0; bits <= 32; ++bits) for (unsigned flag = 0; flag < 4; ++flag) {
        setup(0);
        memset(bus.reg, 0, sizeof bus.reg);
        bus.reg[0] = 0xff;
        bus.reset_enabled = (flag & 1u) != 0;
        bus.report_cut = (flag & 2u) != 0;
        bus.startup_bits = bits;
        assert(exp_configure() == (bits == 32 && flag == 0));
        assert(!bus.starts && !bus.sensor);
    }
    puts("132 startup frame cuts, reset and error combinations checked on the masked driver.");
}

static void test_gpio_error(void)
{
    setup(0);
    unsigned at = bus.gpio_calls;
    assert(transfer(0, false));
    unsigned n = bus.gpio_calls - at;
    for (unsigned i = 1; i <= n; ++i) {
        setup(0);
        bus.gpio_fail = bus.gpio_calls + i;
        assert(!transfer(0, false) && s_cs_fault);
        unsigned count = bus.transfers;
        assert(!transfer(1, false) && !exp_configure() && count == bus.transfers);
    }
    printf("%u single reported CS errors latched the bus off.\n", n);
}

static void (*scenario)(unsigned);
static void vTaskDelay(unsigned ticks)
{
    assert(!mutex && !critical && !bus.sensor);
    if (!bus.on_tick) { clock_ms += ticks; return; }
    assert(ticks == 1);
    if (scenario) scenario(bus.tick);
    bus.display_tick = bus.sensor_tick = false;
    assert(bus.starts == bus.ends);
    ++clock_ms;
    /* Fixed conversion phase for this register test. Real phase and jitter
     * need measurement. The separate TMAG suite covers split sets. */
    m.now_us = 1000000 + 1000u * (bus.tick + 1);
    micros = 0;
    if (++bus.tick == bus.until) longjmp(done, 1);
}

static void run_task(unsigned ticks, void (*hook)(unsigned))
{
    scenario = hook;
    bus.on_tick = true;
    bus.until = ticks;
    if (!setjmp(done)) ui_io_task(NULL);
    assert(!critical && !mutex && !bus.sensor);
}

static void controls(unsigned t)
{
    if (t == 320) {
        assert(s_gate.seated && s_gate.armed);
        bus.buttons &= ~1u;
    }
    if (t == 340) {
        assert(button_is_pressed(BUTTON_START));
        assert(!button_is_pressed(BUTTON_START));
    }
    if (t == 350) bus.buttons = 0xff;
    if (t == 380) { assert(s_gate.armed); bus.buttons = 0xfc; }
    if (t >= 380 && t < 420) bus.buttons ^= 0x10;
    if (t == 410) {
        assert(!button_is_pressed(BUTTON_START));
        assert(button_is_pressed(BUTTON_STOP));
        bus.stop_seen = true;
        bus.buttons = 0xfe;
    }
    if (t == 455) {
        assert(!button_is_pressed(BUTTON_START));
        bus.buttons = 0xff;
    }
    if (t == 490) { assert(s_gate.armed); bus.fail_input = true; }
    if (t == 595) {
        assert(!platform_ui_present() && button_is_pressed(BUTTON_STOP));
        bus.fail_input = false;
        bus.buttons = 0xfe;
    }
    if (t == 1850) {
        assert(s_gate.seated && !button_is_pressed(BUTTON_START));
        bus.buttons = 0xff;
    }
    if (t == 1880) { assert(s_gate.armed); bus.reg[1] = 2; }
    if (t == 1881) {
        assert(s_exp_resets == 1 && !s_gate.armed && button_is_pressed(BUTTON_STOP));
        assert(bus.reg[1] == 0);
    }
}

/* Place one observed low sample at every phase of the knob poll. Read it
 * immediately or only after the release is already debounced. */
static unsigned pulse_at, consume_after;
static bool pulse_seen, held, released_ok;
static void stop_pulse(unsigned t)
{
    if (t + 1 == pulse_at) {
        assert(s_gate.armed);
        bus.buttons = 0xfdu;
    }
    if (t == pulse_at) bus.buttons = 0xffu;
    if (t == pulse_at + consume_after) pulse_seen = button_is_pressed(BUTTON_STOP);
    if (t == pulse_at + 14 && !consume_after) held = button_is_pressed(BUTTON_STOP);
    if (t == pulse_at + 25) released_ok = !button_is_pressed(BUTTON_STOP);
}

static void test_stop_pulses(void)
{
    unsigned missed = 0;
    for (unsigned phase = 0; phase < 5; ++phase) {
        for (unsigned delay = 0; delay <= 20; ++delay) {
            setup(0);
            pulse_at = 330 + phase;
            consume_after = delay;
            pulse_seen = held = released_ok = false;
            run_task(380, stop_pulse);
            if (!pulse_seen) ++missed;
            if (pulse_seen && !delay) assert(held);
            assert(released_ok);
        }
    }
    printf("Missed %u of 105 observed Stop pulses across five polling phases and 21 read delays.\n", missed);
    assert(!missed);
}

static void test_stalled_task(void)
{
    setup(0);
    run_task(330, NULL);
    platform_ui_diag_t before, after;
    assert(platform_ui_diag(&before) && before.tmag_have_set && before.raw_ok && before.knob == KNOB_PRESENT);
    clock_ms += 101;
    bool linked = platform_ui_diag(&after);
    printf("Paused 101 ms, reported Hall age %u -> %u ms, link %d, raw %d, seated %d.\n",
           before.set_age_ms, after.set_age_ms, linked, after.raw_ok, after.knob == KNOB_PRESENT);
    assert(after.set_age_ms == before.set_age_ms + 101);
    assert(!linked && !after.raw_ok && !after.tmag_ready && after.knob == KNOB_ABSENT);
    assert(!platform_ui_present() && platform_ui_knob_state(NULL) == KNOB_ABSENT);
    assert(button_is_pressed(BUTTON_STOP) && !button_is_pressed(BUTTON_START));
    clock_ms += (1ULL << 32) - 101;
    assert(!platform_ui_diag(&after) && after.set_age_ms == UINT32_MAX);
    assert(!after.pushed && !after.enc_steps);
}

int main(void)
{
    test_stalled_task();
    test_stop_pulses();
    test_release();
    test_gpio_error();
    setup(0);
    unsigned init = bus.display_calls;
    assert(init == 37);
    for (unsigned i = 1; i <= init + 5 + 64; ++i) {
        setup(i);
        run_task(1300, NULL);
        assert(bus.frames == 1 && bus.gpio_reads == 1300 && bus.starts > 0);
    }
    printf("Recovered all %u injected OLED transfer failures across wrap. No display clocks on sensor passes.\n", init + 69);
    setup(0);
    run_task(330, NULL);
    assert(s_gate.armed && s_link.ok);
    clock_ms += 1ULL << 32;
    s_ui.inputs = 0xfe;
    assert(!button_is_pressed(BUTTON_START));
    assert(button_is_pressed(BUTTON_STOP));
    setup(UINT32_MAX);
    run_task(1900, controls);
    assert(!bus.frames && bus.stop_seen);
    puts("Persistent OLED failure, independent Stop, held Start, link outage, re-seat and polarity recovery passed.");
    return 0;
}
