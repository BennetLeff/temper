/* edge_hw_esp32.inc, the pads of the image "bench-edge", on a model of the chip: who is connected to what, and when. The model takes the two
 * channels to start together and the pads to change hands without a glitch, as the maker's documents have it. A real pin has the last word. */
#include "edge_play.h"
#include <math.h>
#include <stdio.h>
#include "driver/rmt_tx.h"
#include "fullbridge_adapter.h"
#include "n21_signal.h"

#define CONFIG_TEMPER_POWER_MODE_BENCH 1
#define IRAM_ATTR
#define NOINLINE_ATTR
#define portMUX_INITIALIZER_UNLOCKED 0
typedef int portMUX_TYPE;
enum { HA, LA, HB, LB };
enum { N21_GPIO_PWM_HA = 4, N21_GPIO_PWM_LA = 5, N21_GPIO_PWM_HB = 15, N21_GPIO_PWM_LB = 16, N21_GPIO_PERMIT_RB = 36, N21_GPIO_LINE_ZC = 39 };
static const int PWM_PIN[4] = {4, 5, 15, 16};
enum { GPIO_MODE_INPUT_OUTPUT = 3 };

struct chan { int pin; uint32_t w[64]; size_t n; bool enabled, armed, loop; double t0; };
static struct chan CH[8];
static struct {
    double ns;
    unsigned chans, enables, disables, syncs, critical, fail_at, calls, sync_mask, sent, kills;
    bool run_en, permit, latch, line_high, pulldown, guard_active, guard_fires_early;
    uint32_t route[54];          /* 0: GPIO, 100 + n: channel n */
    bool latch_level[54], input[54];
    double permit_falls;         /* 0: never */
    unsigned masks;              /* pads ever connected during the last shot */
    unsigned low_fails_at, lows;
    int core, port_core, port_line[8];   /* the input port: whose, and what is on it */
    unsigned port_n, port_shift, stall_at, looks;
    double cycle_ns;                     /* one read of the clock */
    int gpio_log;
} M;
static bool flicker;                     /* a pad changes at every look */
static struct { void *bench_timer; } hw = {&M};
static bool bench_armed;
static portMUX_TYPE bench_mux;
static bool fails(void) { return M.fail_at && ++M.calls == M.fail_at; }

static bool pin_level(int pin)
{
    if (M.route[pin] < 100) return M.latch_level[pin];
    const struct chan *c = &CH[M.route[pin] - 100];
    return c->armed && c->t0 >= 0 && M.ns >= c->t0 && play_level(c->w, c->n, M.ns - c->t0);
}
gpio_dev_t *chip(void)
{
    static gpio_dev_t g;
    memset(&g, 0, sizeof g);
    for (int i = 0; i < 4; i++) {
        if (M.route[PWM_PIN[i]] >= 100) M.masks |= 1u << i;
    }
    for (int p = 0; p < 54; p++) g.func_out_sel_cfg[p].func_sel = M.route[p];
    return &g;
}
esp_err_t dedic_gpio_new_bundle(const dedic_gpio_bundle_config_t *c, dedic_gpio_bundle_handle_t *h)
{
    static int x;
    if (fails()) return ESP_FAIL;
    assert(!M.run_en && !M.port_n && c->flags.in_en && !c->flags.out_en && !c->flags.in_invert && !c->flags.out_invert && c->array_size <= 8);
    for (unsigned k = 0; k < c->array_size; k++) M.port_line[k] = c->gpio_array[k];
    M.port_n = (unsigned)c->array_size;
    M.port_core = M.core;
    *h = &x;
    return ESP_OK;
}
esp_err_t dedic_gpio_get_in_offset(dedic_gpio_bundle_handle_t h, uint32_t *o) { (void)h; *o = M.port_shift; return ESP_OK; }
int esp_cpu_get_core_id(void) { return M.core; }
void esp_log_level_set(const char *tag, esp_log_level_t l) { if (!strcmp(tag, "gpio")) M.gpio_log = l; }
uint32_t dedic_gpio_cpu_ll_read_in(void)
{
    assert(M.critical && M.core == M.port_core && M.port_n == 5);
    (void)chip();
    uint32_t v = M.looks & 1u ? ~0u << (M.port_shift + 5) | ((1u << M.port_shift) - 1u) : 0; /* somebody else's lines, never still */
    for (unsigned k = 0; k < 5; k++) {
        const int p = M.port_line[k];
        const bool up = p == N21_GPIO_PERMIT_RB ? M.permit && !(M.permit_falls > 0 && M.ns >= M.permit_falls) : M.input[p] && pin_level(p);
        v |= (uint32_t)up << (M.port_shift + k);
    }
    if (flicker && (M.looks & 1u)) v ^= 1u << (M.port_shift + EDGE_LA);
    if (++M.looks == M.stall_at) M.ns += 400;
    return v;
}
static bool pads_gpio_low(void)
{
    for (int i = 0; i < 4; i++) { M.route[PWM_PIN[i]] = 0; M.latch_level[PWM_PIN[i]] = false; M.input[PWM_PIN[i]] = false; }
    return ++M.lows != M.low_fails_at;
}
static int gpio_get_level(int p) { return p == N21_GPIO_PERMIT_RB ? M.permit : p == N21_GPIO_LINE_ZC ? M.line_high : pin_level(p); }
static esp_err_t gpio_pulldown_en(int p) { M.pulldown = p == N21_GPIO_LINE_ZC; return ESP_OK; }
static esp_err_t gpio_set_direction(int p, int mode) { M.route[p] = 0; M.input[p] = mode == GPIO_MODE_INPUT_OUTPUT; return fails() ? ESP_FAIL : ESP_OK; }
static bool esp_timer_is_active(void *t) { assert(t == hw.bench_timer); return M.guard_active; }
static bool ctrl_board_run_en_low(void) { return !M.run_en; }
static bool ctrl_board_run_en_kill(void) { M.kills++; M.run_en = false; return true; }
static void portENTER_CRITICAL(portMUX_TYPE *m) { (void)m; M.critical++; }
static void portEXIT_CRITICAL(portMUX_TYPE *m)
{
    (void)m;
    M.critical--;
    if (M.guard_fires_early) { M.guard_fires_early = false; bench_armed = M.guard_active = false; M.run_en = M.permit = false; (void)pads_gpio_low(); } /* bench_expire() */
}
esp_err_t rmt_new_copy_encoder(const rmt_copy_encoder_config_t *c, rmt_encoder_handle_t *e) { static int x; (void)c; *e = &x; return fails() ? ESP_FAIL : ESP_OK; }
esp_err_t rmt_new_tx_channel(const rmt_tx_channel_config_t *c, rmt_channel_handle_t *h)
{
    if (fails()) return ESP_FAIL;
    assert(M.chans < 4 && c->resolution_hz == 80000000 && c->clk_src == RMT_CLK_SRC_APB && !c->flags.invert_out && !c->flags.init_level && !c->flags.with_dma && !c->flags.io_od_mode);
    *h = &CH[M.chans];
    CH[M.chans] = (struct chan){.pin = c->gpio_num, .t0 = -1};
    M.route[c->gpio_num] = 100 + M.chans++;
    return ESP_OK;
}
esp_err_t rmt_enable(rmt_channel_handle_t c) { if (fails()) return ESP_FAIL; assert(!c->enabled); c->enabled = true; M.enables++; return ESP_OK; }
esp_err_t rmt_disable(rmt_channel_handle_t c) { assert(c->enabled && !M.critical); c->enabled = c->armed = false; c->t0 = -1; M.disables++; return ESP_OK; }
esp_err_t rmt_new_sync_manager(const rmt_sync_manager_config_t *c, rmt_sync_manager_handle_t *s)
{
    static int x;
    if (fails()) return ESP_FAIL;
    assert(c->array_size == 2 && !M.syncs && c->tx_channel_array[0] != c->tx_channel_array[1]);
    for (int k = 0; k < 2; k++) { assert(c->tx_channel_array[k]->enabled); M.sync_mask |= 1u << (c->tx_channel_array[k] - CH); }
    M.syncs = 1;
    *s = &x;
    return ESP_OK;
}
esp_err_t rmt_del_sync_manager(rmt_sync_manager_handle_t s) { (void)s; assert(M.syncs && !M.critical); M.syncs = M.sync_mask = 0; return ESP_OK; }
esp_err_t rmt_transmit(rmt_channel_handle_t c, rmt_encoder_handle_t e, const void *w, size_t bytes, const rmt_transmit_config_t *t)
{
    (void)e;
    if (fails()) return ESP_FAIL;
    assert(!M.critical && c->enabled && !c->armed && t->loop_count == 0 && !t->flags.eot_level && bytes % 4 == 0 && bytes / 4 < 48 && M.syncs && (M.sync_mask >> (c - CH) & 1u));
    memset(c->w, 0, sizeof c->w);
    memcpy(c->w, w, bytes);
    c->n = bytes / 4;
    c->armed = true;
    M.sent++;
    unsigned armed = 0;
    for (int k = 0; k < 4; k++) armed |= (unsigned)CH[k].armed << k;
    if (armed == M.sync_mask) for (int k = 0; k < 4; k++) if (armed >> k & 1u) CH[k].t0 = M.ns;
    M.ns += 3000;
    return ESP_OK;
}
void esp_rom_gpio_connect_out_signal(uint32_t pin, uint32_t signal, bool inv, bool oen) { assert(!inv && !oen && M.critical); M.route[pin] = signal; }
uint32_t esp_rom_get_cpu_ticks_per_us(void) { return 240; }
uint32_t esp_cpu_get_cycle_count(void) { M.ns += M.cycle_ns; return (uint32_t)(int64_t)(M.ns * 0.24); }

#include "../components/power/edge_hw_esp32.inc"

static void fresh(bool live)
{
    memset(&M, 0, sizeof M);
    memset(CH, 0, sizeof CH);
    memset(&edge_hw, 0, sizeof edge_hw);
    M.ns = 1e6;
    M.cycle_ns = 90;
    M.core = 1;
    M.port_shift = 2;
    M.line_high = true;
    assert(pwm_create() && cap_create());
    M.masks = 0; /* the set-up reads the matrix while the pads are held */
    assert(M.gpio_log == ESP_LOG_WARN); /* no lines on the console at every pads_gpio_low() */
    if (live) assert(edge_port());      /* a trial came before */
    M.run_en = M.permit = M.guard_active = bench_armed = live;
}
static bool rest(void)
{
    for (int i = 0; i < 4; i++) if (M.route[PWM_PIN[i]] || pin_level(PWM_PIN[i]) || CH[i].enabled) return false;
    return !M.syncs && !M.critical && M.enables == M.disables;
}
int main(void)
{
    edge_seen_t s;
    uint32_t cut;
    for (int live = 0; live < 2; live++)
        for (int k = 0; k < PLAY_ALL; k++) {
            const edge_order_t o = play_nth(k);
            edge_plan_t p;
            assert(edge_plan(&o, &p));
            fresh(live);
            assert(M.pulldown && rest());
            for (int twice = 0; twice < 2; twice++) {
                M.masks = 0;
                assert(hw_edge_fire(NULL, &p, live, &s) && rest() && M.masks == (1u << p.pad | 1u << p.on));
                assert(edge_judge(&p, live, &s, &cut) == EDGE_AS_ORDERED);
            }
            assert(M.sent == 4);
            M.ns += 1e6;
            assert(rest());
            /* every call that can fail: nothing is left connected or armed, and "fired" is only said when both were sent */
            for (unsigned at = 1; at < 12; at++) {
                fresh(live);
                M.fail_at = at;
                M.masks = 0;
                const bool fired = hw_edge_fire(NULL, &p, live, &s);
                assert(rest() && fired == (M.calls < at) && fired == (M.sent == 2));
            }
        }
    const edge_order_t o = {EDGE_LA, 0, 2};
    edge_plan_t p;
    assert(edge_plan(&o, &p));
    /* the timer has already taken everything away, or does so in between: the pads stay low */
    fresh(true); bench_armed = false; assert(!hw_edge_fire(NULL, &p, true, &s) && !M.sent && !M.masks && rest());
    fresh(true); M.guard_active = false; assert(!hw_edge_fire(NULL, &p, true, &s) && !M.sent && !M.masks && rest());
    fresh(true); M.guard_fires_early = true;
    assert(hw_edge_fire(NULL, &p, true, &s) && rest() && !M.masks && edge_judge(&p, true, &s, &cut) != EDGE_AS_ORDERED);
    /* a trip that comes just after the last fall is still seen */
    fresh(true); M.permit_falls = M.ns + 3000 + p.idle_ns + edge_on_ns(&p) + 1500;
    assert(hw_edge_fire(NULL, &p, true, &s) && edge_judge(&p, true, &s, &cut) == EDGE_CUT);
    /* one look too slow, or all of them: the record says so and nothing counts */
    fresh(true); M.stall_at = 200;
    assert(hw_edge_fire(NULL, &p, true, &s) && s.slowest_ns > 400 && edge_judge(&p, true, &s, &cut) == EDGE_NOT_SEEN);
    fresh(true); M.cycle_ns = 380;      /* the pace of a loop with two reads of the pins' registers over the slow bus */
    assert(hw_edge_fire(NULL, &p, true, &s) && edge_judge(&p, true, &s, &cut) == EDGE_NOT_SEEN);
    for (int ns = 60; ns <= 180; ns += 20) { fresh(true); M.cycle_ns = ns; assert(hw_edge_fire(NULL, &p, true, &s) && edge_judge(&p, true, &s, &cut) == EDGE_AS_ORDERED); }
    /* the port is one processor's: the other one gets nothing, and a shot never sets it up */
    fresh(true); M.core = 0; assert(!hw_edge_fire(NULL, &p, true, &s) && !M.sent && rest());
    fresh(true); edge_hw.in = NULL; M.port_n = 0; assert(!hw_edge_fire(NULL, &p, true, &s) && !M.sent && !M.port_n);
    /* more changes than fit: marked */
    fresh(false);
    edge_raw_t raw;
    M.stall_at = 0; assert(edge_port()); M.critical = 1; flicker = true;
    edge_look(200000, 0x1Fu << 2, &raw);
    flicker = false; M.critical = 0;
    edge_read(&raw, 240, &s);
    assert(s.full && s.n == EDGE_SEEN_MAX && edge_judge(&p, false, &s, &cut) == EDGE_NOT_SEEN);
    /* a trial with the drivers on is refused */
    fresh(false); M.run_en = true; assert(!hw_edge_fire(NULL, &p, false, &s) && !M.sent);
    fresh(false); M.permit = true; assert(!hw_edge_fire(NULL, &p, false, &s) && !M.sent);
    /* a plan past the limits */
    fresh(true); p.first_ns = 9100; assert(!hw_edge_fire(NULL, &p, true, &s) && !M.sent && rest());
    assert(edge_plan(&o, &p));
    /* pads that cannot be taken back low: RUN_EN is killed */
    fresh(true); M.low_fails_at = M.lows + 1; assert(!hw_edge_fire(NULL, &p, true, &s) && !M.sent);
    fresh(true); M.low_fails_at = M.lows + 2; assert(hw_edge_fire(NULL, &p, true, &s) && M.kills == 1 && !M.run_en);
    /* nothing else ever lets a pad go */
    fresh(true);
    n21_pwm_capture_t c;
    uint32_t zc; uint64_t t;
    assert(hw_pwm_outputs(NULL, false) && !hw_pwm_outputs(NULL, true) && hw_pwm_program(NULL, NULL) && !hw_pwm_update(NULL, NULL) && !hw_pwm_capture(NULL, &c) &&
           !hw_read_ct_zc(NULL, &zc, &t) && force_off() && rest() && !M.sent);
    assert(hw_line_dark(NULL)); M.line_high = false; assert(!hw_line_dark(NULL));
    puts("edge pads: all passed");
    return 0;
}
