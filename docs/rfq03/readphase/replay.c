/* Exercise the actual sensor producer and consumer. As in U255, the fake
 * clock brackets the API before or after publication, outside the UI mux. */
#include <stdbool.h>
static void window(bool after, bool hall, bool temp);
static void consume(unsigned addr);
#include "timed.inc"
#include "period.h"
_Static_assert(UI_EXP_SPI_CLOCK_HZ == 5000000 && UI_QUAL_SPI_CLOCK_HZ == 1000000 &&
               UI_POLL_PERIOD_MS == 1 && TMAG5170_POLL_MS == 5 && CONTROL_LOOP_PERIOD_MS == 10 &&
               CTRL_I2C_HZ == 400000, "review timing assumptions");

enum { END = 1190, PERIOD = CONTROL_LOOP_PERIOD_MS };
enum action { START, BACK, TURN, STOP, CANCEL, MISS, BAD_DIR, INVERT, STOP_START };
static enum action action;
static unsigned begin, time_us, first, hits, reads, challenge, hall_count, short_count;
static bool measuring, stagger, scheduled[END];
static unsigned duration[END], previous;
static bool hall_at[END];
static void consume(unsigned addr) { (void)addr; }

static void window(bool after, bool hall, bool temp)
{
    unsigned t = bus.tick;
    if (t < 320) return;
    assert(!critical && !mutex && s_ui.sampling == !after && t < END);
    if (measuring) {
        if (after) return;
        duration[t] = micros;
        assert(micros < 1000 && (hall || temp || micros == 30));
        if (hall) {
            if (previous) {
                assert(t - previous == 5 || (stagger && t - previous == 4));
                short_count += t - previous == 4;
            }
            previous = t;
            ++hall_count;
            hall_at[t] = true;
        }
        return;
    }
    if (action < CANCEL) assert(duration[t] == micros && hall == hall_at[t]);
    if (!scheduled[t] || after != (time_us > micros)) return;
    ++reads;
    button_id_t b = action == BACK ? BUTTON_BACK : action == TURN ? BUTTON_TEMP_UP :
                    action == STOP ? BUTTON_STOP : BUTTON_START;
    if (button_is_pressed(b) && !hits++) first = t;
}

static void inject(unsigned t)
{
    if (t == begin) {
        assert(s_gate.seated && s_gate.armed);
        if (action == TURN) {
            m.x = 10700;
            m.y = 4300;
        } else bus.buttons = action == BACK ? 0xfb : action == STOP ? 0xfd : 0xfe;
    }
    if (action < CANCEL) {
        if (t == begin + (action == STOP ? 1u : 100u)) bus.buttons = 0xff;
        return;
    }
    if (t + 1 == challenge) {
        assert(s_gate.armed && !(s_ui.inputs & UI_BIT_BTN_START));
        if (action == CANCEL) bus.buttons = 0xfa;
        if (action == MISS) bus.fail_input = true;
        if (action == BAD_DIR) bus.reg[0] = 0xff;
        if (action == INVERT) { bus.buttons = 0xfc; bus.reg[1] = 2; }
        if (action == STOP_START) bus.buttons = 0xfc;
    }
    if (t == challenge) {
        if (action == INVERT || action == STOP_START) assert(button_is_pressed(BUTTON_STOP));
        bus.fail_input = false;
        bus.reg[0] = UI_EXP_IODIR;
        bus.buttons = 0xfe;
    }
}

static void probe(unsigned offset, unsigned jitter)
{
    setup(0);
    first = hits = reads = 0;
    memset(scheduled, 0, sizeof scheduled);
    /* For each nominal clean read independently, pick the earliest collision
     * within the allowed jitter. If none exists, keep the nominal time. */
    challenge = 1010 + offset;
    unsigned expected = 0;
    for (unsigned t = action < CANCEL ? 920 + offset : challenge; t < END - jitter; t += PERIOD) {
        unsigned at = t;
        for (unsigned i = t - jitter; i <= t + jitter; ++i)
            if (duration[i] >= time_us) { at = i; break; }
        assert(!scheduled[at]);
        scheduled[at] = true;
        ++expected;
    }
    run_task(END, inject);
    assert(reads == expected);
    if (action >= CANCEL) assert(!hits && scheduled[challenge]);
    if (hits) assert(first > begin);
    if (action == START || action == TURN) assert(hits <= 1);
    if (action == STOP) assert(hits && first - begin <= PERIOD + 2 * jitter);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    stagger = !strcmp(argv[1], "stagger");
    assert(stagger || !strcmp(argv[1], "compact"));
    measuring = true;
    setup(0);
    run_task(END, NULL);
    measuring = false;
    printf("%s ticks 320..1189 Hall %u short intervals %u\n", argv[1], hall_count, short_count);
    const unsigned wire = (45u * 1000000u + CTRL_I2C_HZ - 1u) / CTRL_I2C_HZ;
    const unsigned cuts[] = {30,31,wire,478,479,911};
    const char *names[] = {"Start","Back","Turn","Stop"};
    unsigned faults = 0;
    puts("us\tjitter\tkey\tseen\tcases\tlatest_first_ticks");
    for (unsigned k = 0; k < sizeof cuts / sizeof *cuts; ++k) {
        time_us = cuts[k];
        begin = 980;
        for (action = CANCEL; action <= STOP_START; ++action)
            for (unsigned offset = 0; offset < PERIOD; ++offset) {
                probe(offset, 0);
                ++faults;
            }
        for (unsigned j = 0; j <= (time_us == wire ? 2u : 0u); ++j)
            for (action = START; action <= STOP; ++action) {
                unsigned count = 0, seen = 0, worst = 0;
                for (begin = 940; begin < (time_us == wire ? 959u : 941u); ++begin)
                    for (unsigned offset = 0; offset < PERIOD; ++offset) {
                        probe(offset, j);
                        ++count;
                        if (!hits) continue;
                        ++seen;
                        if (first - begin > worst) worst = first - begin;
                    }
                if (time_us == wire && !j && action != STOP)
                    assert(seen == (stagger ? count : count * 8 / 10));
                if (time_us == 30 && action != STOP) assert(!seen);
                printf("%u\t%u\t%s\t%u\t%u\t%u\n",time_us,j,names[action],seen,count,worst);
            }
    }
    printf("Rejected all %u challenged Starts\n",faults);
    return 0;
}
