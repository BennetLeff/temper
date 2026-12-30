/* The pads of the image "bench-edge" (Kconfig TEMPER_BENCH_EDGE), included by n21_hw_esp32.c in place of its MCPWM bridge and captures:
 * in this image nothing can make the running 50 kHz bridge. EDGE-TEST.md step 2; the pulses are edge_shot.h's.
 *
 * At rest all four pads are plain GPIO outputs, low. For a shot the two that take part are handed to one RMT channel each, which plays its words
 * from its own memory once and then rests low. No loop, no DMA, no interrupt is needed to end a pulse. Both channels start together (RMT sync
 * group). The other two stay GPIO, low.
 * A crash of the processor in the middle of a shot: the pulses end by themselves. If the restart comes before their end it sets the chip's clock
 * back and at most doubles what is left (bounded in hardware/cooker-set/tank/edge_pulse.txt, part 5). Every other reset lets the pads go, and the
 * board pulls them low.
 * Not yet seen on a pin: that the two start in the same tick, that a pad stays low while it changes hands (HIL). */
#if !CONFIG_TEMPER_POWER_MODE_BENCH || CONFIG_TEMPER_POWER_MODE_COMMISSIONED || CONFIG_TEMPER_BENCH_FIRST_PULSE_Q3
#error "TEMPER_BENCH_EDGE is for the bench-edge image only"
#endif
#include "driver/dedic_gpio.h"
#include "driver/rmt_tx.h"
#include "hal/dedic_gpio_cpu_ll.h"
#include "esp_attr.h"
#include "esp_cpu.h"
#include "esp_rom_gpio.h"
#include "soc/gpio_struct.h"

_Static_assert((int)EDGE_HA == HA && (int)EDGE_LA == LA && (int)EDGE_HB == HB && (int)EDGE_LB == LB, "pad order");
_Static_assert(EDGE_PERMIT == EDGE_PADS, "edge_look()");
_Static_assert(sizeof(rmt_symbol_word_t) == sizeof(uint32_t), "edge_words()");

static struct {
    rmt_channel_handle_t ch[EDGE_PADS];
    rmt_encoder_handle_t copy;
    uint32_t signal[EDGE_PADS];
    dedic_gpio_bundle_handle_t in; /* the four pads and PERMIT as inputs of one processor: */
    int core;
    uint32_t in_shift;
} edge_hw;

static bool force_off(void) { return pads_gpio_low(); }

static bool hw_pwm_outputs(void *ctx, bool live)
{
    (void)ctx;
    return pads_gpio_low() && !live; /* nothing here can be released: only edge_fire() makes a pulse */
}
static bool hw_pwm_program(void *ctx, const bridge_cycle_t *c) { (void)ctx; (void)c; return pads_gpio_low(); }
static bool hw_pwm_update(void *ctx, const bridge_cycle_t *c) { (void)ctx; (void)c; return false; }
static bool hw_pwm_capture(void *ctx, n21_pwm_capture_t *cap) { (void)ctx; memset(cap, 0, sizeof *cap); return false; }
static bool hw_read_ct_zc(void *ctx, uint32_t *zc, uint64_t *t) { (void)ctx; (void)zc; (void)t; return false; }
static bool cap_create(void) { return true; }

/* Called with the pads held low (gpio_hold_en) and RUN_EN low. The driver's set-up asks for a pull-up on the pad: pads_gpio_low() takes it back. */
static bool pwm_create(void)
{
    /* gpio_config() writes a line for each pad at INFO: four at every pads_gpio_low(), and a slow terminal would hold up a shot's 50 ms. */
    esp_log_level_set("gpio", ESP_LOG_WARN);
    static const rmt_copy_encoder_config_t none;
    if (rmt_new_copy_encoder(&none, &edge_hw.copy) != ESP_OK) return false;
    for (unsigned i = 0; i < EDGE_PADS; i++) {
        /* APB on purpose: with a clock not in step with APB the unit may misread its memory as empty (Espressif erratum RMT-897, all revisions). */
        const rmt_tx_channel_config_t c = {.gpio_num = PWM_PIN[i], .clk_src = RMT_CLK_SRC_APB, .resolution_hz = EDGE_TICKS_PER_US * 1000000u,
                                           .mem_block_symbols = SOC_RMT_MEM_WORDS_PER_CHANNEL, .trans_queue_depth = 1};
        if (rmt_new_tx_channel(&c, &edge_hw.ch[i]) != ESP_OK) return false;
        edge_hw.signal[i] = GPIO.func_out_sel_cfg[PWM_PIN[i]].func_sel;
    }
    /* A torn lead at J4.16 must not look like a dead line, which is high. */
    return gpio_pulldown_en(N21_GPIO_LINE_ZC) == ESP_OK && pads_gpio_low();
}

static bool hw_line_dark(void *ctx) { (void)ctx; return gpio_get_level(N21_GPIO_LINE_ZC) == 1; }

/* The processor's own input port reads all five lines in one instruction. (GPIO.in and in1 are two reads over the slow bus, too slow for
 * EDGE_SEEN_TOL_NS.) The port belongs to the processor that asks for it, so it is made in the first trial, by the control task. */
static bool edge_port(void)
{
    if (!edge_hw.in) {
        const int line[] = {[EDGE_HA] = N21_GPIO_PWM_HA, [EDGE_LA] = N21_GPIO_PWM_LA, [EDGE_HB] = N21_GPIO_PWM_HB, [EDGE_LB] = N21_GPIO_PWM_LB,
                            [EDGE_PERMIT] = N21_GPIO_PERMIT_RB};
        const dedic_gpio_bundle_config_t c = {.gpio_array = line, .array_size = sizeof line / sizeof line[0], .flags = {.in_en = 1}};
        if (dedic_gpio_new_bundle(&c, &edge_hw.in) != ESP_OK) { edge_hw.in = NULL; return false; }
        edge_hw.core = -1;
        if (dedic_gpio_get_in_offset(edge_hw.in, &edge_hw.in_shift) != ESP_OK) return false;
        edge_hw.core = (int)esp_cpu_get_core_id();
    }
    return edge_hw.core == (int)esp_cpu_get_core_id();
}
/* Watches the five lines, interrupts off, from internal memory. The loop is kept to one port read and one clock read; it measures its own
 * slowest pass, because only the real chip can show the pace (HIL). By count of its
 * instructions 0.07 us at 240 MHz, 0.10 us when something is written down. */
typedef struct { uint32_t n, full, slowest, at[EDGE_SEEN_MAX], in[EDGE_SEEN_MAX]; } edge_raw_t;
static void IRAM_ATTR NOINLINE_ATTR edge_look(uint32_t cycles, uint32_t mask, edge_raw_t *r)
{
    const uint32_t t0 = esp_cpu_get_cycle_count();
    uint32_t was = ~0u, before = 0, t, n = 0, full = 0, slowest = 0;
    do {
        const uint32_t now = dedic_gpio_cpu_ll_read_in() & mask;
        t = esp_cpu_get_cycle_count() - t0;
        if (t - before > slowest) slowest = t - before;
        before = t;
        if (now != was) {
            was = now;
            if (n < EDGE_SEEN_MAX) { r->at[n] = t; r->in[n++] = now; } else full = 1;
        }
    } while (t < cycles);
    r->n = n; r->full = full; r->slowest = slowest;
}
static void edge_read(const edge_raw_t *r, uint32_t mhz, edge_seen_t *s)
{
    s->n = (uint16_t)r->n;
    s->full = r->full;
    s->slowest_ns = r->slowest * 1000u / mhz;
    for (unsigned k = 0; k < r->n; k++) {
        s->ns[k] = (uint32_t)((uint64_t)r->at[k] * 1000u / mhz);
        s->lines[k] = (uint8_t)(r->in[k] >> edge_hw.in_shift); /* EDGE_HA..EDGE_PERMIT, in edge_port()'s order */
    }
}

static bool hw_edge_fire(void *ctx, const edge_plan_t *p, bool live, edge_seen_t *seen)
{
    (void)ctx;
    memset(seen, 0, sizeof *seen);
    static uint32_t words[2][EDGE_WORDS_MAX];
    const uint8_t pad[2] = {p->on, p->pad};
    size_t n[2];
    if (!edge_plan_ok(p) || !pads_gpio_low()) return false;
    for (unsigned k = 0; k < 2; k++)
        if (!(n[k] = edge_words(p, pad[k], words[k]))) return false;
    if (!live && (!ctrl_board_run_en_low() || gpio_get_level(N21_GPIO_PERMIT_RB))) return false;
    if ((live && !edge_hw.in) || !edge_port()) return false; /* never set up with the drivers on */
    const rmt_channel_handle_t pair[2] = {edge_hw.ch[pad[0]], edge_hw.ch[pad[1]]};
    const rmt_sync_manager_config_t sc = {.tx_channel_array = pair, .array_size = 2};
    rmt_sync_manager_handle_t sync = NULL;
    const bool on0 = rmt_enable(pair[0]) == ESP_OK, on1 = rmt_enable(pair[1]) == ESP_OK;
    bool ok = on0 && on1 && rmt_new_sync_manager(&sc, &sync) == ESP_OK;
    /* The four read back through their own input path; still GPIO, low. */
    for (unsigned i = 0; ok && i < EDGE_PADS; i++) ok = gpio_set_direction(PWM_PIN[i], GPIO_MODE_INPUT_OUTPUT) == ESP_OK;
    /* The timer task takes RUN_EN and the pads away under this mux: after that nothing connects them again. */
    portENTER_CRITICAL(&bench_mux);
    if (live) ok = ok && bench_armed && esp_timer_is_active(hw.bench_timer);
    if (ok)
        for (unsigned k = 0; k < 2; k++) esp_rom_gpio_connect_out_signal(PWM_PIN[pad[k]], edge_hw.signal[pad[k]], false, false);
    portEXIT_CRITICAL(&bench_mux);
    const rmt_transmit_config_t once = {.loop_count = 0, .flags = {.eot_level = 0, .queue_nonblocking = 1}};
    /* The first waits for the second; both begin with idle_ns of low. */
    ok = ok && rmt_transmit(pair[0], edge_hw.copy, words[0], n[0] * sizeof words[0][0], &once) == ESP_OK;
    const bool fired = ok && rmt_transmit(pair[1], edge_hw.copy, words[1], n[1] * sizeof words[1][0], &once) == ESP_OK;
    if (fired) {
        static portMUX_TYPE look_mux = portMUX_INITIALIZER_UNLOCKED;
        static edge_raw_t raw;
        const uint32_t mhz = esp_rom_get_cpu_ticks_per_us(), cycles = (p->idle_ns + edge_on_ns(p) + 5000u) / 1000u * mhz;
        const uint32_t mask = ((1u << (EDGE_PADS + 1u)) - 1u) << edge_hw.in_shift;
        portENTER_CRITICAL(&look_mux);
        edge_look(cycles, mask, &raw);
        portEXIT_CRITICAL(&look_mux);
        edge_read(&raw, mhz, seen);
    }
    const bool low = pads_gpio_low();
    if (on0) (void)rmt_disable(pair[0]);
    if (on1) (void)rmt_disable(pair[1]);
    if (sync) (void)rmt_del_sync_manager(sync);
    if (!low) (void)ctrl_board_run_en_kill();
    return fired;
}
