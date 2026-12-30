/* The running bridge's read-back, cut out of n21_hw_esp32.c as it stands (cut_captures.py), on a model of the two capture units with time in it:
 * every register access costs time, and the edges go on meanwhile. Beside it runs the check as it was until 2026-12-30, an interrupt for each edge,
 * with the same judgement. Every faulty bridge that one refuses must be refused by this one. The real chip has the last word on times. */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include "n21_hw.h"
#include "n21_signal.h"
#include "fullbridge_adapter.h"

enum { HA, LA, HB, LB, CT, LINES };

/* ---- the chip ---- */
#define EDGES 64
typedef struct { double t[LINES][EDGES]; bool up[LINES][EDGES]; unsigned n[LINES]; } wave_t;
static wave_t W;
typedef struct { struct { uint32_t val; } int_raw, int_clr, cap_chn[3], cap_status; } unit_t;
static struct {
    double ns, access_ns, clock_ns, stall_at, stall_ns, clear_at[2][3], cleared_at[2], from[2];
    unit_t u[2];
    int line[2][3];
    bool falls[2][3], on[2][3], stalled;
    unsigned critical, made[2], timers, started, forced, reads;
    uint32_t base;           /* the capture timer's value at 0 ns: it runs over during a look */
    bool mutex, mutex_busy;
    unsigned fail_at, calls;
} M;
static bool fails(void) { return M.fail_at && ++M.calls == M.fail_at; }
static void spend(double ns)
{
    M.ns += ns;
    if (!M.stalled && M.stall_ns > 0 && M.ns >= M.stall_at) { M.ns += M.stall_ns; M.stalled = true; }
}
static uint32_t ticks(double ns) { return M.base + (uint32_t)(ns / 12.5); }
static int last_edge(int g, int c, double now)
{
    int best = -1;
    const int l = M.line[g][c];
    for (unsigned k = 0; k < W.n[l] && W.t[l][k] <= now; k++)
        if (W.up[l][k] || M.falls[g][c]) best = (int)k;
    return best;
}
static unit_t *unit(int g)
{
    unit_t *u = &M.u[g];
    assert(M.critical == 1);
    for (int c = 0; c < 3; c++) /* the clear that was written at the call before */
        if (u->int_clr.val & 1u << (27 + c)) { M.clear_at[g][c] = M.cleared_at[g]; if (M.from[g] == 0) M.from[g] = M.cleared_at[g]; }
    assert(!(u->int_clr.val & ~(7u << 27)));
    u->int_clr.val = 0;
    spend(M.access_ns);
    M.reads++;
    M.cleared_at[g] = M.ns;
    u->int_raw.val = 0x07FFFFFFu; /* the timers' and faults' flags are somebody else's */
    u->cap_status.val = 0;
    for (int c = 0; c < 3; c++) {
        const int k = last_edge(g, c, M.ns);
        if (k < 0) continue;
        const int l = M.line[g][c];
        if (M.on[g][c] && W.t[l][k] > M.clear_at[g][c]) u->int_raw.val |= 1u << (27 + c);
        u->cap_chn[c].val = ticks(W.t[l][k]) + (g ? 0x01234567u : 0u); /* the two units' clocks do not run in step */
        if (!W.up[l][k]) u->cap_status.val |= 1u << c;
    }
    return u;
}
#define MCPWM0 (*unit(0))
#define MCPWM1 (*unit(1))
static const int PWM_PIN[4] = {N21_GPIO_PWM_HA, N21_GPIO_PWM_LA, N21_GPIO_PWM_HB, N21_GPIO_PWM_LB};
typedef struct { uint32_t in; } pins_t;
static pins_t *pins(void)
{
    static pins_t p;
    assert(M.critical == 1);
    spend(M.access_ns);
    p.in = ~0u;
    for (int l = 0; l < 4; l++) {
        bool up = W.n[l] && !W.up[l][0]; /* before its first edge */
        for (unsigned k = 0; k < W.n[l] && W.t[l][k] <= M.ns; k++) up = W.up[l][k];
        if (!up) p.in &= ~(1u << PWM_PIN[l]);
    }
    return &p;
}
#define GPIO (*pins())
static uint32_t esp_cpu_get_cycle_count(void) { spend(M.clock_ns); return 0xFFFFF000u + (uint32_t)(M.ns * 0.24); }
static uint32_t esp_rom_get_cpu_ticks_per_us(void) { return 240; }
static int64_t esp_timer_get_time(void) { return (int64_t)(M.ns / 1000.0); }

/* ---- the driver ---- */
#define ESP_OK 0
#define IRAM_ATTR
#define NOINLINE_ATTR
#define portMUX_INITIALIZER_UNLOCKED 0
typedef int portMUX_TYPE;
static void portENTER_CRITICAL(portMUX_TYPE *m) { (void)m; assert(!M.critical++); }
static void portEXIT_CRITICAL(portMUX_TYPE *m) { (void)m; assert(!--M.critical); }
enum { pdTRUE = 1, MCPWM_CAPTURE_CLK_SRC_DEFAULT = 0 };
#define pdMS_TO_TICKS(x) (x)
static int xSemaphoreTake(int s, int t) { (void)s; (void)t; if (M.mutex_busy) return 0; assert(!M.mutex); M.mutex = true; return pdTRUE; }
static void xSemaphoreGive(int s) { (void)s; assert(M.mutex); M.mutex = false; }
typedef struct { int group_id, clk_src; } mcpwm_capture_timer_config_t;
typedef struct { int gpio_num, prescale; struct { bool pos_edge, neg_edge, io_loop_back; } flags; } mcpwm_capture_channel_config_t;
typedef struct { int g; } *mcpwm_cap_timer_handle_t;
typedef struct { int g, c; } *mcpwm_cap_channel_handle_t;
static int mcpwm_new_capture_timer(const mcpwm_capture_timer_config_t *c, mcpwm_cap_timer_handle_t *h)
{
    static struct { int g; } t[2];
    if (fails()) return -1;
    t[c->group_id].g = c->group_id;
    *h = (mcpwm_cap_timer_handle_t)&t[c->group_id];
    M.timers++;
    return ESP_OK;
}
static int mcpwm_capture_timer_get_resolution(mcpwm_cap_timer_handle_t h, uint32_t *hz) { (void)h; *hz = 80000000u; return fails() ? -1 : ESP_OK; }
static int mcpwm_capture_timer_enable(mcpwm_cap_timer_handle_t h) { (void)h; return fails() ? -1 : ESP_OK; }
static int mcpwm_capture_timer_start(mcpwm_cap_timer_handle_t h) { (void)h; if (fails()) return -1; M.started++; return ESP_OK; }
static int mcpwm_new_capture_channel(mcpwm_cap_timer_handle_t t, const mcpwm_capture_channel_config_t *c, mcpwm_cap_channel_handle_t *h)
{
    static struct { int g, c; } ch[2][3];
    if (fails()) return -1;
    const int g = t->g, k = (int)M.made[g]++; /* the driver gives the lowest free one */
    assert(k < 3 && c->prescale == 1 && c->flags.pos_edge);
    M.line[g][k] = c->gpio_num == N21_GPIO_PWM_HA ? HA : c->gpio_num == N21_GPIO_PWM_LA ? LA : c->gpio_num == N21_GPIO_PWM_HB ? HB : c->gpio_num == N21_GPIO_PWM_LB ? LB : CT;
    assert(M.line[g][k] != CT || c->gpio_num == N21_GPIO_CT_ZC);
    M.falls[g][k] = c->flags.neg_edge;
    assert(c->flags.io_loop_back == (M.line[g][k] != CT));
    ch[g][k].g = g; ch[g][k].c = k;
    *h = (mcpwm_cap_channel_handle_t)&ch[g][k];
    return ESP_OK;
}
static int mcpwm_capture_channel_enable(mcpwm_cap_channel_handle_t h) { assert(!M.critical && M.mutex && !M.on[h->g][h->c]); M.on[h->g][h->c] = true; spend(400); return ESP_OK; }
static int mcpwm_capture_channel_disable(mcpwm_cap_channel_handle_t h) { assert(!M.critical && M.mutex && M.on[h->g][h->c]); M.on[h->g][h->c] = false; spend(400); return ESP_OK; }
static bool force_off(void) { M.forced++; return true; }

#include "regs.inc"
static struct {
    bridge_cycle_t cycle;
    mcpwm_cap_timer_handle_t cap_timer[2];
    mcpwm_cap_channel_handle_t cap[CAP_COUNT];
    cap_log_t log[CAP_COUNT];
    pad_start_t look;
    uint32_t cap_hz;
    int cap_mutex;
    n21_hw_looks_t looks;
} hw;
#include "captures.inc"

/* ---- the bridge ---- */
static double T0;
static void edge(int l, double t, bool up)
{
    if (t < 0 || W.n[l] >= EDGES) return;
    W.t[l][W.n[l]] = t; W.up[l][W.n[l]] = up; W.n[l]++;
}
/* early[], late[]: how much each pad's rises and falls are off, ns */
typedef struct { double rise[4], fall[4], period; bool in_phase; int stuck, skip; } bend_t;
static const bend_t SOUND = {.period = 1, .stuck = -1, .skip = -1};
static void bridge(uint32_t period_ticks, const bend_t *b)
{
    const double P = period_ticks * 12.5 * b->period, dead = 200;
    memset(W.n, 0, sizeof W.n);
    for (int k = -3; k < 16; k++) {
        const double z = T0 + k * P, h = z + P / 2;
        const double up[4] = {z + dead, h + dead, b->in_phase ? z + dead : h + dead, b->in_phase ? h + dead : z + dead};
        const double dn[4] = {h, z + P, b->in_phase ? h : z + P, b->in_phase ? z + P : h};
        for (int l = 0; l < 4; l++) {
            if (b->stuck == l || b->skip == 8 * (k + 1) + l) continue;
            edge(l, up[l] + b->rise[l], true);
            edge(l, dn[l] + b->fall[l], false);
        }
    }
}
static void ct(uint32_t period_ticks, double lag_ns)
{
    W.n[CT] = 0;
    for (int k = -3; k < 16; k++) edge(CT, T0 + k * (period_ticks * 12.5) + lag_ns, true);
}
/* a short change of level in the middle of whatever the pad does */
static bool glitch(int l, double at, double width)
{
    unsigned k = 0;
    while (k < W.n[l] && W.t[l][k] <= at) k++;
    if (k == 0 || k + 2 >= EDGES || k >= W.n[l] || at + width >= W.t[l][k] || at <= W.t[l][k - 1]) return false;
    const bool level = W.up[l][k - 1];
    if (W.n[l] + 2 > EDGES) W.n[l] -= 2;
    memmove(&W.t[l][k + 2], &W.t[l][k], (W.n[l] - k) * sizeof W.t[l][0]);
    memmove(&W.up[l][k + 2], &W.up[l][k], (W.n[l] - k) * sizeof W.up[l][0]);
    W.t[l][k] = at; W.up[l][k] = !level; W.t[l][k + 1] = at + width; W.up[l][k + 1] = level;
    W.n[l] += 2;
    return true;
}

/* ---- the two checks ---- */
/* as it was */
static bool old_edges(const cap_log_t *l, uint32_t *r0, uint32_t *high, uint32_t *period)
{
    unsigned n = l->n, i = 0;
    while (i < n && !l->pos[i]) i++;
    if (i + 2 >= n || l->pos[i + 1] || !l->pos[i + 2]) return false;
    *r0 = l->value[i];
    *high = l->value[i + 1] - l->value[i];
    *period = l->value[i + 2] - l->value[i];
    return true;
}
static bool judge(const n21_pwm_capture_t *cap)
{
    const n21_status_rb_t s = {.rail_ok = true, .sup_run_ok = true, .latch_ok = true};
    bridge_feedback_t f;
    n21_feedback_from_capture(cap, &s, 1, &f);
    return n21_capture_matches(&hw.cycle, &f);
}
static void at_rest(void)
{
    assert(!M.critical && !M.mutex);
    for (int g = 0; g < 2; g++) for (int c = 0; c < 3; c++) assert(!M.on[g][c]);
}
static void again(void)
{
    M.ns = 0; M.stalled = false;
    memset(M.clear_at, 0, sizeof M.clear_at); memset(M.cleared_at, 0, sizeof M.cleared_at); memset(M.u, 0, sizeof M.u);
    M.from[0] = M.from[1] = 0;
}
static bool now(void) /* n21_hw_esp32.c as it stands */
{
    n21_pwm_capture_t cap;
    again();
    const bool ok = hw_pwm_capture(NULL, &cap);
    at_rest();
    if (!ok) return false;
    return judge(&cap);
}
/* An interrupt for each edge, serve_ns apiece, one after another; 0: a watcher that misses nothing. From the moment on at which the new check began
 * with the same bridge, so now() first. */
static bool before(double serve_ns)
{
    static const int chain[5] = {C1_LB, C1_HB, C1_HA, C0_LA, C0_HA};
    cap_log_t log[CAP_COUNT];
    memset(log, 0, sizeof log);
    assert(M.from[0] > 2000 && M.from[1] >= M.from[0]);
    const double end = 5 * 400 + n21_capture_window_us(hw.cycle.period, 3) * 1000.0;
    double taken[CAP_COUNT], t = 5 * 400;
    for (int i = 0; i < CAP_COUNT; i++) taken[i] = M.from[i / 3];
    while (t < end) {
        bool any = false;
        for (int k = 0; k < 5; k++) {
            const int i = chain[k], g = i / 3, c = i % 3, l = M.line[g][c];
            int e = -1;
            if (serve_ns > 0) { const int x = last_edge(g, c, t); if (x >= 0 && W.t[l][x] > taken[i]) { t += serve_ns / 2; e = last_edge(g, c, t); } }
            else for (unsigned x = 0; x < W.n[l] && e < 0; x++) if (W.t[l][x] > taken[i] && W.t[l][x] <= t) e = (int)x;
            if (e < 0) continue;
            any = true;
            taken[i] = serve_ns > 0 ? t : W.t[l][e];
            t += serve_ns / 2;
            if (log[i].n < CAP_EDGES) { log[i].value[log[i].n] = ticks(W.t[l][e]); log[i].pos[log[i].n++] = W.up[l][e]; }
        }
        if (!any) t += 10;
    }
    n21_pwm_capture_t cap;
    uint32_t r[CAP_COUNT], h[CAP_COUNT], p[CAP_COUNT];
    for (int k = 0; k < 5; k++) if (!old_edges(&log[chain[k]], &r[chain[k]], &h[chain[k]], &p[chain[k]])) return false;
    const uint32_t P = hw.cycle.period, dead = hw.cycle.dead_ticks;
    cap.t_us = 0;
    cap.out[HA] = (n21_edge_t){dead, h[C1_HA], p[C1_HA], true};
    cap.out[HB] = (n21_edge_t){phase_from(r[C1_HB], r[C1_HA], dead, P), h[C1_HB], p[C1_HB], true};
    cap.out[LB] = (n21_edge_t){phase_from(r[C1_LB], r[C1_HA], dead, P), h[C1_LB], p[C1_LB], true};
    cap.out[LA] = (n21_edge_t){phase_from(r[C0_LA], r[C0_HA], dead, P), h[C0_LA], p[C0_LA], true};
    return judge(&cap);
}

static void cycle(uint32_t hz) { assert(bridge_plan_cycle(80000000u, hz, 200, 1.0f, &hw.cycle)); }
static void chip(double access, double clock) { M.access_ns = access; M.clock_ns = clock; M.stall_ns = 0; }

/* refused by the new check at every start; the old one agrees */
static void refused(const bend_t *b, const char *what)
{
    for (T0 = 0; T0 < hw.cycle.period * 12.5; T0 += 1013) {
        bridge(hw.cycle.period, b);
        const bool taken = now();
        assert(!before(0));
        if (taken) { printf("taken: %s at %.0f\n", what, T0); assert(0); }
    }
}

int main(void)
{
    /* set-up: channel numbers as pad_watch.h takes them; every failure is told */
    chip(100, 150);
    assert(cap_create() && M.timers == 2 && M.started == 2 && M.forced == 1 && M.made[0] == 3 && M.made[1] == 3);
    static const int LINE[CAP_COUNT] = {HA, LA, CT, HA, HB, LB};
    for (int i = 0; i < CAP_COUNT; i++) assert(M.line[i / 3][i % 3] == LINE[i] && M.falls[i / 3][i % 3] == (LINE[i] != CT));
    for (unsigned n = 1; n <= 13; n++) {
        M.fail_at = n; M.calls = 0; M.made[0] = M.made[1] = 0;
        assert(!cap_create());
    }
    M.fail_at = 0; M.made[0] = M.made[1] = 0;
    assert(cap_create());
    M.base = 0xFFFFFFFFu - 900u;

    /* a sound bridge: read as ordered at every frequency and every start, at prices of a register from none to twice the assumed one */
    for (double a = 50; a <= 200; a *= 2) {
        chip(a, 150);
        for (uint32_t hz = 35000; hz <= 60000; hz += 2500) {
            cycle(hz);
            const double P = hw.cycle.period * 12.5;
            for (T0 = 0; T0 < P; T0 += 293) {
                bridge(hw.cycle.period, &SOUND);
                assert(now() && M.ns < 2.5 * P + 10 * 400 + 6000); /* over once all is seen */
                assert(before(0));
            }
        }
    }
    chip(100, 150);
    hw.looks = (n21_hw_looks_t){0};
    cycle(60000);
    T0 = 100; bridge(hw.cycle.period, &SOUND);
    assert(now() && hw.looks.pads == 1 && !hw.looks.pads_lost && hw.looks.slowest_ns > 1000 && hw.looks.slowest_ns < 4000);
    M.mutex_busy = true; assert(!now() && hw.looks.pads == 1); M.mutex_busy = false; /* somebody else is at it */
    hw.cycle.period = 0; assert(!now()); cycle(60000);

    {
        n21_pwm_capture_t cap; /* one dead pad: no look at all, whatever the others show */
        for (int l = 0; l < 4; l++) {
            bend_t b = SOUND;
            b.stuck = l;
            again(); bridge(hw.cycle.period, &b);
            assert(!hw_pwm_capture(NULL, &cap));
        }
    }
    /* the record alone: up and down in turn from the start on. H, L: the pin at the start; ?: not known */
    static const struct { const char *start, *seen; bool good; } REC[] = {
        {"L", "/\\/\\", true}, {"H", "\\/\\/\\", true}, {"?", "/\\/\\", true}, {"?", "\\/\\/\\", true}, {"L", "/\\/\\/", true},
        {"H", "/\\/\\", false}, {"L", "\\/\\/\\", false}, {"H", "\\\\/\\/\\", false}, {"?", "\\\\/\\/\\", false}, {"L", "//\\/\\", false}, {"L", "////", false}, {"L", "///\\", false},
        {"L", "/\\/", false}, {"H", "\\/\\/", false}, {"L", "/\\//", false}, {"L", "/\\\\\\", false}, {"L", "/\\\\/\\", false}, {"L", "/\\\\", false}, {"L", "/\\", false}, {"H", "\\/\\", false}, {"L", "", false}, {"H", "\\", false},
    };
    for (unsigned k = 0; k < sizeof REC / sizeof REC[0]; k++) {
        cap_log_t l = {.n = (uint8_t)strlen(REC[k].seen)};
        for (unsigned i = 0; i < l.n; i++) { l.pos[i] = REC[k].seen[i] == '/'; l.value[i] = 1000u * i - 3000u; }
        const pad_start_t s = {.levels = REC[k].start[0] == 'H' ? 1u << 5 : ~(1u << 5), .known = REC[k].start[0] == '?' ? ~(1u << 3) : 1u << 3};
        uint32_t r0 = 0, h = 0, p = 0;
        assert(pad_watch_edges(&l, 3, 5, &s, &r0, &h, &p) == REC[k].good);
        if (REC[k].good) assert(r0 == l.value[l.pos[0] ? 0 : 1] && h == 1000 && p == 2000);
    }

    for (int k = -4; k <= 4; k++) { /* the second pulse as long as the first, two ticks more or less */
        const cap_log_t l = {.n = 4, .value = {0, 1000, 2000, (uint32_t)(3000 + k)}, .pos = {1, 0, 1, 0}};
        const pad_start_t s = {.levels = 0, .known = 7};
        uint32_t r0, h, p;
        assert(pad_watch_edges(&l, 0, 5, &s, &r0, &h, &p) == (k >= -2 && k <= 2));
        /* and the low time before the first pulse as long as the one after it */
        const cap_log_t m = {.n = 5, .value = {(uint32_t)(0 - k), 1000, 2000, 3000, 4000}, .pos = {0, 1, 0, 1, 0}};
        const pad_start_t high = {.levels = 1u << 5, .known = 7};
        assert(pad_watch_edges(&m, 0, 5, &high, &r0, &h, &p) == (k >= -2 && k <= 2));
    }

    /* faults that stay */
    for (uint32_t hz = 35000; hz <= 60000; hz += 12500) {
        cycle(hz);
        bend_t b;
        for (int l = 0; l < 4; l++) {
            b = SOUND; b.stuck = l; refused(&b, "a pad stands still");
            for (int s = -1; s <= 1; s += 2) {
                b = SOUND; b.rise[l] = s * 40; refused(&b, "a rise 40 ns off");
                b = SOUND; b.fall[l] = s * 40; refused(&b, "a fall 40 ns off");
                b = SOUND; b.rise[l] = b.fall[l] = s * 40; refused(&b, "a pulse 40 ns off");
                b = SOUND; b.fall[l] = s * 1000; refused(&b, "a pulse 1 us off");
            }
        }
        b = SOUND; b.period = 1.012; refused(&b, "slow"); b.period = 0.988; refused(&b, "fast");
        b.period = 2; refused(&b, "half the frequency"); b.period = 0.5; refused(&b, "twice");
        b = SOUND; b.in_phase = true; refused(&b, "both legs alike");
        b = SOUND; for (int l = 0; l < 4; l++) b.rise[l] = -200; refused(&b, "no dead time");
        b = SOUND; for (int l = 0; l < 4; l++) b.rise[l] = 100; refused(&b, "half as much dead time again");
    }
    /* all four dead: over after the window, interrupts on again */
    cycle(35000); memset(W.n, 0, sizeof W.n);
    assert(!now() && M.ns < 3 * hw.cycle.period * 12.5 + 10 * 400 + 4000 && hw.looks.pads_lost);

    /* faults of a moment, against the check as it was: 1.6 us an interrupt */
    unsigned planted = 0, seen_now = 0, seen_before = 0, only_before = 0, later = 0, later_now = 0, later_before = 0;
    unsigned left_out = 0;
    for (uint32_t hz = 35000; hz <= 60000; hz += 25000) {
        cycle(hz);
        const double P = hw.cycle.period * 12.5;
        bend_t b = SOUND;
        for (int l = 0; l < 4; l++)
            for (b.skip = l; b.skip < 40; b.skip += 8)
                for (T0 = 0; T0 < P; T0 += 1009) {
                    bridge(hw.cycle.period, &b);
                    const bool a = now(), was = before(0);
                    assert(!a || was); /* a pulse left out */
                    left_out += !was;
                }
        for (int l = 0; l < 4; l++)
            for (double w = 50; w <= 1600; w *= 2)
                for (T0 = 0; T0 < P; T0 += 2503)
                    for (double at = 2100; at < 2 * P; at += 541) {
                        bridge(hw.cycle.period, &SOUND);
                        if (!glitch(l, at, w)) continue;
                        const bool n = !now(), o = !before(1600), all = !before(0);
                        planted += all; seen_now += n && all; seen_before += o && all;
                        later += !all; later_now += !all && n; later_before += !all && o; /* the old one: by a late interrupt that finds the next edge in the register */
                        only_before += o && !n;
                    }
    }
    printf("short glitches that touch the edges looked at: %u; seen now %u, before %u; seen before and not now %u\n", planted, seen_now, seen_before, only_before);
    printf("those that touch none of them: %u; seen now %u, before %u\n", later, later_now, later_before);
    assert(left_out > 100 && planted > 20000 && only_before == 0 && seen_now > seen_before);

    /* held up: a sound bridge is refused or taken, a faulty one never taken */
    unsigned took = 0, no = 0;
    cycle(60000);
    for (double d = 1000; d <= 40000; d += 2600)
        for (double at = 2100; at < 30000; at += 1466)
            for (T0 = 0; T0 < 16000; T0 += 4001) {
                M.stall_at = at; M.stall_ns = d;
                bridge(hw.cycle.period, &SOUND);
                if (now()) took++; else { no++; assert(d > 4000); }
                bend_t b = SOUND; b.fall[LB] = 40; bridge(hw.cycle.period, &b); assert(!now());
                b = SOUND; b.stuck = HB; bridge(hw.cycle.period, &b); assert(!now());
                b = SOUND; b.period = 0.5; bridge(hw.cycle.period, &b); assert(!now());
            }
    assert(took && no);
    M.stall_ns = 0;

    /* the tank current's zero against the bridge */
    for (uint32_t hz = 35000; hz <= 60000; hz += 5000) {
        cycle(hz);
        const double P = hw.cycle.period * 12.5;
        for (T0 = 0; T0 < P; T0 += 613)
            for (double lag = 100; lag < P; lag += P / 17) {
                uint32_t zc = 0;
                uint64_t t = 0;
                again(); bridge(hw.cycle.period, &SOUND); ct(hw.cycle.period, lag);
                assert(hw_read_ct_zc(NULL, &zc, &t));
                at_rest();
                const double off = (double)zc - lag / 12.5;
                assert((off > -2 && off < 2) || off > hw.cycle.period - 2.0 || off < 2.0 - hw.cycle.period);
                assert(t > 0 && M.ns < 2 * P + 4000);
            }
    }
    uint32_t zc = 0; uint64_t t = 0;
    const unsigned lost = hw.looks.ct_lost;
    again(); W.n[CT] = 0; assert(!hw_read_ct_zc(NULL, &zc, &t) && M.ns < 2 * hw.cycle.period * 12.5 + 6500 && hw.looks.ct_lost == lost + 1); at_rest();
    ct(hw.cycle.period, 500); W.n[HA] = 0; again(); assert(!hw_read_ct_zc(NULL, &zc, &t)); at_rest();
    puts("pad watch: all tests passed");
    return 0;
}
