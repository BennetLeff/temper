/* Host only. Exercise the real U51 two-read binding through its fake HAL.
 * "Issued" denotes a request. "Accepted" denotes an edge accepted by the
 * model of the receiving latch. No actuator or hardware driver is linked.
 */
#define main earlier_suite
#include "test_n21_binding.c"
#undef main
#include "qualifier.h"
#include "controller_board.h"

static qualifier_t q;
static ctrl_exp_cache_t cache;
static bool guarded, hidden, tail, no_capture;
static unsigned begin, end, issued, accepted;
static uint64_t start;
static unsigned reads;
static uint16_t normal = 0x1104; /* P14, P10 (already latched) and P02 */

/* Use R8's read_status body with fake GPIO, clock and cache transports. */
static int gpio_get_level(int pin)
{
    if (pin == N21_GPIO_BUS_FAULT_RB) return F.bus_fault;
    assert(pin == N21_GPIO_PERMIT_RB);
    return permit_rb();
}
static bool ctrl_board_expander_fake(ctrl_exp_cache_t *out)
{
    *out = cache;
    reads++;
    return cache.valid;
}
static int64_t esp_timer_get_time(void) { return (int64_t)F.now; }
#define ctrl_board_expander ctrl_board_expander_fake
#include "status.inc"
#undef ctrl_board_expander

static void transition(uint64_t at, bool fault)
{
    F.bus_fault = fault;
    if (!no_capture) assert(!qualify_edge(&q, at, true, !fault, true));
}
static void dwell(void *ctx, uint32_t us)
{
    (void)ctx;
    assert(us == 1000);
    if (hidden) {
        transition(start + begin, true);
        transition(start + end, false);
    }
    F.now = start + us;
}
static bool request(void *ctx)
{
    (void)ctx;
    assert(!F.gate && !F.pads_live && reads == 2);
    issued++;
    if (tail) {
        /* Same clock bin, between the second read and the receiving edge. */
        transition(F.now, true);
        transition(F.now, false);
    }
    bool fresh = qualify_edge(&q, F.now, true, !F.bus_fault, false);
    if (!F.bus_fault && (!guarded || fresh)) {
        F.permit = true; /* Fake HAL's latch Q. RUN_EN stays low. */
        accepted++;
    }
    assert(!permit_rb());
    return true; /* pulse sent, distinct from latch acceptance */
}
static void prepare(void)
{
    fake_reset(true);
    F.permit = false;
    n21_config_t c = commissioned_cfg();
    c.mode = N21_MODE_BENCH;
    n21_hw_ops_t o = ops();
    o.read_status = hw_read_status;
    o.delay_us = dwell;
    o.interlock_reset_pulse = request;
    assert(n21_binding_init(&B, &c, &o, NULL) == N21_INIT_BENCH);
    F.now += 625;
    n21_acquire_step(&B);
    start = F.now;
    q = (qualifier_t){0};
    assert(!qualify_edge(&q, start - 2000, true, true, true));
    cache = (ctrl_exp_cache_t){0};
    ctrl_exp_record_poll(&cache, true, normal, start - 2000);
    reads = 0;
}
static void run(bool expect)
{
    prepare();
    assert(n21_request_interlock_reset(&B, true));
    assert(F.permit == expect && !permit_rb());
    /* The two GPIO reads share one expander snapshot. */
    assert(cache.t_us == start - 2000 && reads == 2);
}
static void schedules(void)
{
    for (int pass = 0; pass < 2; pass++) {
        guarded = pass != 0;
        hidden = false;
        run(true);
        issued = accepted = 0;
        hidden = true;
        for (begin = 1; begin < 999; begin++)
            for (end = begin + 1; end < 1000; end++)
                run(!guarded);
        assert(issued == 498501 && accepted == (guarded ? 0u : issued));
        printf("%s: %u requests, %u latch grants with a recovered fault between reads.\n",
               guarded ? "Qualified model" : "R8 model", issued, accepted);
        begin = 400;
        end = 600;
        run(!guarded);
        hidden = false;
        tail = true;
        run(!guarded);
        tail = false;
    }
    /* Without coverage the identical 200 us pulse is invisible to both. */
    hidden = no_capture = true;
    run(true);
    hidden = no_capture = false;
    puts("Recovered 400..600 us pulse and pulse after final read both blocked with coverage.");
    puts("Negative control: omitted pulse events reproduce the false grant.");
}

/* Exhaust 12-step fault histories at 250 us per step with a falling
 * request at every possible boundary. Count consecutive healthy samples
 * independently of the time-based implementation. */
static void sequences(void)
{
    unsigned checked = 0;
    for (unsigned faults = 0; faults < (1u << 12); ++faults) {
        for (unsigned phase = 0; phase <= 12; ++phase) {
            qualifier_t state = {0};
            unsigned consecutive = 0;
            for (unsigned i = 0; i < 12; i++) {
                bool good = !(faults & (1u << i));
                consecutive = good ? consecutive + 1 : 0;
                bool ok = qualify_edge(&state, i * 250u, true, good, i < phase);
                assert(ok == (i == phase && consecutive >= 6));
                checked++;
            }
        }
    }
    printf("%u trace transitions agree with independent run-length check.\n",checked);
}
/* Half-open pulses strictly inside 0..1000 us. Assume punctual reads
 * directly at the line, with neither jitter nor an expander cache. */
static void polling(void)
{
    const unsigned steps[] = {1000, 250, 200, 100};
    for (unsigned k = 0; k < sizeof steps / sizeof *steps; k++) {
        unsigned spacing = steps[k], missed = 0, missed200 = 0;
        for (unsigned a = 1; a < 999; a++)
            for (unsigned b = a + 1; b < 1000; b++) {
                bool seen = false;
                for (unsigned t = spacing; t < 1000; t += spacing)
                    if (a <= t && t < b) seen = true;
                if (!seen) {
                    missed++;
                    if (b - a == 200) missed200++;
                }
            }
        /* A pulse evades observation iff its end is at or before the
         * next poll. Each gap except the last allows the end on the poll. */
        unsigned gaps = 1000 / spacing;
        assert(missed == (gaps - 1) * (spacing - 1) * spacing / 2
                         + (spacing - 2) * (spacing - 1) / 2);
        unsigned expected200 = spacing > 200 ? gaps * (spacing - 200) - 1 : 0;
        assert(missed200 == expected200);
        printf("Ideal %u us reads miss %u/498501 intervals and %u/799 at 200 us.\n",
               spacing, missed, missed200);
    }
}

static void quantization(void)
{
    /* Enumerate all ns offsets within the two 1 us clock bins. */
    unsigned premature = 0;
    for (unsigned a = 0; a < 1000; a++) {
        for (unsigned b = 0; b < 1000; b++) {
            if (1000000 + b - a < 1000000) premature++;
            assert(1001000 + b - a >= 1000000);
        }
    }
    assert(premature == 499500);
    printf("1000 tick rule admits %u/1000000 early offset pairs. 1001 ticks admits zero.\n",premature);
}

static void boundaries(void)
{
    for (unsigned delta = 999; delta <= 1002; ++delta) {
        qualifier_t s = {0};
        assert(!qualify_edge(&s, 0, true, true, true));
        assert(qualify_edge(&s, delta, true, true, false) == (delta >= 1001));
        assert(!qualify_edge(&s, 9999, true, true, false)); /* held low */
        assert(!qualify_edge(&s, 10000, true, true, true));
        assert(qualify_edge(&s, 10001, true, true, false)); /* new edge */
    }
    qualifier_t s = {0};
    assert(!qualify_edge(&s, 0, true, true, true));
    assert(!qualify_edge(&s, 4000, false, true, true));
    assert(!qualify_edge(&s, 6000, true, true, false)); /* first sighting low */
    assert(!qualify_edge(&s, 6001, true, true, true));
    assert(!qualify_edge(&s, 8000, true, false, false)); /* asynchronous fault wins */
    assert(!qualify_edge(&s, 8100, true, true, false));
    assert(!qualify_edge(&s, 9600, true, true, false)); /* no delayed grant */
    assert(!qualify_edge(&s, 9601, true, true, true));
    assert(!qualify_edge(&s, 9000, true, true, false)); /* clock reversed */
    assert(!qualify_edge(&s, 10000, true, true, true));
    assert(!qualify_edge(&s, 12000, true, true, false));
    s = (qualifier_t){0};
    assert(!qualify_edge(&s, UINT64_MAX - 1, true, true, true));
    assert(!qualify_edge(&s, 2000, true, true, false));
    puts("Clock, validity, fresh-edge and fault-priority boundaries passed.");
}
int main(void)
{
    schedules();
    sequences();
    polling();
    quantization();
    boundaries();
    return 0;
}
