/* Host doubles for the ESP32 readback adapter. The shell harness extracts
 * the actual adapter unchanged and compiles it with real platform_logic.c. */
#include "platform_logic.h"
#include "controller_pins.h"
#include "config.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

_Static_assert(CTRL_GPIO_BIAS_GOOD_RB == 35 && CTRL_GPIO_PERMIT_RB == 36 &&
               CTRL_GPIO_RUN_EN == 14, "Unexpected R8 readback map");
_Static_assert(BIAS_GOOD_IDLE_TRIP_SAMPLES == 3 && BIAS_GOOD_IDLE_WINDOW_SAMPLES == 8 &&
               BIAS_GOOD_PERMIT_FALL_MS == 2 && BIAS_GOOD_PERMIT_RISE_MS == 2 &&
               BIAS_GOOD_DROP_DEBOUNCE_MS == 20, "Review the timing cases");
#define CONFIG_TEMPER_POWER_HW_BINDING 1
enum { GPIO_MODE_INPUT=1, GPIO_PULLUP_DISABLE=0, GPIO_PULLDOWN_DISABLE=0,
       GPIO_INTR_DISABLE=0, ESP_OK=0 };
typedef int gpio_num_t;
typedef struct { uint64_t pin_bit_mask; int mode, pull_up_en, pull_down_en, intr_type; } gpio_config_t;
typedef int n21_binding_t;
typedef struct { uint64_t gate_edge_us; } n21_telemetry_t;
static uint64_t now_us, edge_us;
static bool permit_rb, bias_rb;
static n21_binding_t binding;
static n21_binding_t *n21_hw_binding(void) { return &binding; }
static void n21_telemetry(n21_binding_t *b, n21_telemetry_t *t)
{
    assert(b == &binding);
    t->gate_edge_us = edge_us;
}
static int gpio_config(const gpio_config_t *in)
{
    assert(in->pin_bit_mask == ((1ULL << 35) | (1ULL << 36)));
    assert(in->mode == GPIO_MODE_INPUT && !in->pull_down_en && !in->pull_up_en);
    return ESP_OK;
}
static int gpio_get_level(gpio_num_t pin)
{
    assert(pin == 35 || pin == 36);
    return pin == 35 ? bias_rb : permit_rb;
}
static int64_t esp_timer_get_time(void) { return (int64_t)now_us; }
#include "adapter.inc"

static unsigned sample(uint64_t t, uint64_t edge, bool permit, bool bias)
{
    now_us = t;
    edge_us = edge;
    permit_rb = permit;
    bias_rb = bias;
    bool stuck, lost;
    power_bias_step(&stuck, &lost);
    return (unsigned)stuck | ((unsigned)lost << 1);
}

static void reset(bool permit, uint64_t start)
{
    memset(&s_permit, 0, sizeof s_permit);
    platform_bias_idle_reset(&s_bias_idle);
    platform_bias_run_reset(&s_bias_run);
    assert(!sample(start, 0, permit, permit));
}

int main(void)
{
    unsigned idle = 0, run = 0, early = 0, gap = 0, wrap = 0;
    /* A complete pulse sits between two 10 ms samples. Even a pulse
     * ending 2 ms or more before the next poll starts a new period. */
    for (unsigned level = 0; level < 2; ++level) {
        for (unsigned us = 0; us < 8000; ++us) {
            reset(level, 0);
            assert(!sample(10000, 0, level, !level));
            assert(!sample(20000, 0, level, !level));
            uint64_t edge = 30000 - us;
            unsigned seen = sample(30000, edge, level, !level);
            if (level) run += seen == 2;
            else idle += seen == 1;
            /* A persistent fault after the edge must still be detected. */
            if (!seen) {
                assert(!sample(40000, edge, level, !level));
                unsigned at50 = sample(50000, edge, level, !level);
                assert(at50 == (us < 2000 ? 0u : 1u + level));
                assert(sample(60000, edge, level, !level) == 1u + level);
                if (!level) assert(sample(70000, 66000, true, true) == 1);
            }
        }
    }
    for (unsigned phase = 0; phase < 1000; ++phase) {
        uint64_t t = 10000 + phase;
        reset(true, 0);
        assert(!sample(t, 0, true, false));
        assert(!sample(t + 10000, 0, true, false));
        early += sample(t + 19999, 0, true, false) == 2;
        assert(sample(t + 20000, 0, true, false) == 2);
        reset(true, 0);
        assert(!sample(t, 0, true, false));
        gap += sample(t + 20001, 0, true, false) == 2;
    }
    for (unsigned bits = 0; bits < 2; ++bits) {
        uint64_t period = (1ULL << 32) * (bits ? 1000 : 1);
        reset(true, 0);
        assert(!sample(10000, 0, true, false));
        assert(!sample(20000, 0, true, false));
        wrap += sample(period + 30000, 0, true, false) == 2;
        reset(true, period - 20000);
        assert(!sample(period - 10000, 0, true, false));
        assert(!sample(period, 0, true, false));
        assert(sample(period + 10000, 0, true, false) == 2);
    }
    printf("False trips: idle %u/8000, run %u/8000, early %u/1000, gap %u/1000, stale %u/2.\n",
           idle, run, early, gap, wrap);
    return idle || run || early || gap || wrap ? 3 : 0;
}
