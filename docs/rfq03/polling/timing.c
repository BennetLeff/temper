/* Classify one actual API call per control period using the U246 poller's
 * SPI and delay clock. No task, interlock, GPIO or button logic changes. */
#include <stdbool.h>
static void window(bool after, bool hall, bool temp);
static void consume(unsigned addr);
#include "timed.inc"
#include "period.h"
_Static_assert(UI_EXP_SPI_CLOCK_HZ == 5000000 && UI_QUAL_SPI_CLOCK_HZ == 1000000 &&
               UI_OLED_SPI_CLOCK_HZ == 8000000 && UI_POLL_PERIOD_MS == 1 &&
               TMAG5170_POLL_MS == 5 && CONTROL_LOOP_PERIOD_MS == 10 &&
               CTRL_I2C_HZ == 400000, "review timing assumptions");

enum { BEGIN = 980, RELEASE = 1080, END = 1180, CHALLENGE = 1010 };
enum action { START, BACK, TURN, STOP, CANCEL, MISS, BAD_DIR, INVERT, STOP_START };
static enum action action;
static unsigned offset, time_us, first, hits, reads, pending, start_at, challenge_reads;
static bool measuring;
static unsigned counts[3], costs[3], transfers[3], first_spi;

/* At the start of the expander GPIO operation all three checks remain. */
static void consume(unsigned addr)
{
    if (addr == MCP23S08_GPIO) first_spi = bus.transfers;
}

static void window(bool after, bool hall, bool temp)
{
    if (bus.tick < (measuring ? 320u : BEGIN)) return;
    assert(!critical && !mutex && s_ui.sampling == !after);
    if (measuring) {
        if (after) return;
        unsigned kind = temp ? 2 : hall ? 1 : 0;
        assert(!temp || hall);
        unsigned n = bus.transfers - first_spi + 1;
        if (counts[kind]++) assert(costs[kind] == micros && transfers[kind] == n);
        costs[kind] = micros;
        transfers[kind] = n;
        return;
    }
    if (bus.tick < start_at || bus.tick % CONTROL_LOOP_PERIOD_MS != offset) return;
    /* Both hooks have the same time in this mock. Give a tie to the
     * unfinished acquisition. No wait, duplicate or remembered Start. */
    if (after != (time_us > micros)) return;
    reads++;
    if (!after) ++pending;
    if (action >= CANCEL && bus.tick == start_at) challenge_reads++;
    button_id_t b = action == BACK ? BUTTON_BACK : action == TURN ? BUTTON_TEMP_UP :
                    action == STOP ? BUTTON_STOP : BUTTON_START;
    if (button_is_pressed(b) && !hits++) first = bus.tick;
}

static void inject(unsigned t)
{
    if (t == BEGIN) {
        assert(s_gate.seated && s_gate.armed);
        if (action == TURN) {
            m.x = 10700;
            m.y = 4300;
        } else bus.buttons = action == BACK ? 0xfb : action == STOP ? 0xfd : 0xfe;
    }
    if (t == (action == STOP ? BEGIN + 1 : RELEASE)) bus.buttons = 0xff;
    if (action < CANCEL) return;
    if (t + 1 == start_at) {
        assert(s_gate.armed && !(s_ui.inputs & UI_BIT_BTN_START));
        if (action == CANCEL) bus.buttons = 0xfa;
        if (action == MISS) bus.fail_input = true;
        if (action == BAD_DIR) bus.reg[0] = 0xff;
        if (action == INVERT) { bus.buttons = 0xfc; bus.reg[1] = 2; }
        if (action == STOP_START) bus.buttons = 0xfc;
    }
    if (t == start_at) {
        if (action == INVERT || action == STOP_START) assert(button_is_pressed(BUTTON_STOP));
        bus.fail_input = false;
        bus.reg[0] = UI_EXP_IODIR;
        bus.buttons = 0xfe;
    }
}

static void probe(void)
{
    setup(0);
    first = hits = reads = pending = challenge_reads = 0;
    start_at = action < CANCEL ? BEGIN : CHALLENGE + offset;
    run_task(END, inject);
    assert(reads == (END - start_at + 9u) / 10u);
    if (action >= CANCEL) assert(!hits && challenge_reads == 1);
    if (action == START || action == TURN) assert(hits <= 1);
    if (action == STOP) assert(first > BEGIN && first <= BEGIN + 10);
}

int main(void)
{
    measuring = true;
    setup(0);
    run_task(1320, NULL);
    measuring = false;
    for (unsigned i = 0; i < 3; ++i) {
        assert(counts[i] && costs[i] < 1000);
        printf("kind %u polls %u SPI %u time_us %u\n", i, counts[i], transfers[i], costs[i]);
    }
    assert(costs[0] < costs[1] && costs[1] < costs[2]);
    const unsigned wire_us = (45u * 1000000u + CTRL_I2C_HZ - 1u) / CTRL_I2C_HZ;
    const unsigned cuts[] = {costs[0], costs[0] + 1, wire_us, costs[1], costs[1] + 1, costs[2] + 1};
    puts("phase_us\taction\tseen\tmax_ms\tcolliding_calls\tmissed_offset_mask");
    const char *names[] = {"Start", "Back", "Turn", "Stop"};
    unsigned controls = 0, miss_union = 0;
    for (unsigned i = 0; i < sizeof cuts / sizeof *cuts; ++i) {
        time_us = cuts[i];
        for (action = START; action <= STOP_START; ++action) {
            unsigned seen = 0, worst = 0, mid = 0, misses = 0;
            for (offset = 0; offset < CONTROL_LOOP_PERIOD_MS; ++offset) {
                probe();
                if (action >= CANCEL) { controls++; continue; }
                mid += pending;
                if (hits) {
                    ++seen;
                    if (first - BEGIN > worst) worst = first - BEGIN;
                } else misses |= 1u << offset;
            }
            if (action >= CANCEL) continue;
            if (time_us == wire_us) miss_union |= misses;
            assert(misses == (action == STOP ? 0u : time_us <= costs[0] ? 0x3ffu :
                              time_us <= costs[1] ? 0x21u : 0u));
            printf("%u\t%s\t%u\t%u\t%u\t0x%03x\n",time_us,names[action],seen,worst,mid,misses);
        }
    }
    printf("Fault schedules %u. Challenged Starts accepted 0.\n", controls);
    /* A one-tick uncertainty in the relative launch phase applies to
     * each run. Circular distance handles the period boundary. */
    for (int uncertainty = 0; uncertainty <= 2; ++uncertainty) {
        unsigned safe = 0;
        for (int r = 0; r < CONTROL_LOOP_PERIOD_MS; ++r) {
            unsigned covered = 0;
            for (int shift = -uncertainty; shift <= uncertainty; ++shift)
                covered |= 1u << ((r + shift + 10) % 10);
            if (!(covered & miss_union)) safe |= 1u << r;
        }
        assert(safe == (uncertainty == 0 ? 0x3deu : uncertainty == 1 ? 0x18cu : 0u));
        printf("Fixed launch uncertainty +/- %d ticks, passing offset mask 0x%03x\n", uncertainty, safe);
    }
    return 0;
}
