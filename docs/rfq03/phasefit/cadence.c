static void consume(unsigned addr);
#include "transport.inc"
#include "period.h"
_Static_assert(CONTROL_LOOP_PERIOD_MS == 10 && UI_POLL_PERIOD_MS == 1 && UI_DEBOUNCE_POLLS == 15,
               "Repeat the schedule design on changed parameters");
enum { BEGIN = 320, RELEASE = 420, END = 1350 };
enum action { START, BACK, TEMP, STOP };
static enum action action;
static unsigned offset, until, reads, hits, first, during, after, late;

static void read_once(unsigned t)
{
    ++reads;
    if (!button_is_pressed(action == START ? BUTTON_START : action == BACK ? BUTTON_BACK :
                          action == TEMP ? BUTTON_TEMP_UP : BUTTON_STOP)) return;
    if (!hits++) first = t;
}

static bool due(unsigned t)
{
    return t >= BEGIN && t % CONTROL_LOOP_PERIOD_MS == offset;
}
// Diagnostic for clean inputs only. Retain a single call on the same tick.
// Every stride-th read is at the end of the UI iteration instead of mid-SPI.
static unsigned stride, slot;
static bool published(unsigned t)
{
    if (!stride) return t >= until;
    assert((action == BACK || action == TEMP) && due(t));
    return ((t - BEGIN) / CONTROL_LOOP_PERIOD_MS) % stride == slot;
}

static void consume(unsigned addr)
{
    if (addr != 0 || !due(bus.tick) || published(bus.tick)) return;
    /* Exactly one expander direction read per tick here, even when a
     * qualified Hall frame also uses the bus later on the same tick. */
    static unsigned last;
    if (last == bus.tick) return;
    last = bus.tick;
    assert(mutex && !critical);
    read_once(bus.tick);
}

static void simulate(unsigned t)
{
    if (t == BEGIN) {
        assert(s_gate.seated && s_gate.armed);
        if (action == TEMP) {
            m.x = 10700;
            m.y = 4300;
        } else bus.buttons = action == START ? 0xfe : action == STOP ? 0xfd : 0xfb;
    }
    if (t == (action == STOP ? BEGIN + 1 : RELEASE)) bus.buttons = 0xff;
    if (due(t) && published(t)) read_once(t);
}

static void run_case(void)
{
    setup(0);
    reads = hits = first = 0;
    run_task(END, simulate);
    assert(reads == (END - BEGIN) / CONTROL_LOOP_PERIOD_MS);
    if (action == STOP) assert(first > BEGIN && first <= BEGIN + 10);
    if (action == TEMP || action == START) assert(hits <= 1);
    if (!hits) return;
    if (first <= RELEASE) ++during;
    else if (first < RELEASE + UI_DEBOUNCE_POLLS) ++after;
    else ++late;
}

int main(void)
{
    const unsigned cuts[] = {BEGIN, 385, 421, 425, 430, 435, 1320, END};
    const char *names[] = {"Start", "Back", "Turn", "Stop"};
    printf("action\tfirst_outside\tby_420\t421_to_434\tlater\tmissed\n");
    for (action = START; action <= STOP; ++action) {
        for (unsigned i = 0; i < sizeof cuts / sizeof *cuts; ++i) {
            until = cuts[i];
            during = after = late = 0;
            for (offset = 0; offset < CONTROL_LOOP_PERIOD_MS; ++offset)
                run_case();
            printf("%s\t%u\t%u\t%u\t%u\t%u\n", names[action], until, during, after, late,
                   CONTROL_LOOP_PERIOD_MS - during - after - late);
        }
    }
    /* Separate queue residence from the age of the latest Hall sample.
     * Begin a producer stall after a second of uninterrupted valid samples. */
    action = TEMP;
    until = END;
    for (unsigned age = 99; age <= 100; ++age) {
        unsigned queued = 0, accepted = 0, stopped = 0;
        for (offset = 0; offset < CONTROL_LOOP_PERIOD_MS; ++offset) {
            setup(0);
            reads = hits = first = 0;
            run_task(1320, simulate);
            assert(reads == 100);
            platform_ui_diag_t d;
            assert(platform_ui_diag(&d) && d.knob == KNOB_PRESENT && d.set_age_ms <= 5);
            assert(hits + d.enc_steps == 1 && (d.enc_steps == 0 || d.enc_steps == 1));
            queued += d.enc_steps;
            clock_ms += age - d.set_age_ms;
            bool step = button_is_pressed(BUTTON_TEMP_UP);
            assert(step == (age < 100 && d.enc_steps));
            accepted += step;
            stopped += button_is_pressed(BUTTON_STOP);
        }
        assert(stopped == (age == 100 ? 10u : 0u));
        printf("Hall age %u ms, queued %u, accepted %u, Stop %u\n", age, queued, accepted, stopped);
    }
    FILE *out = fopen("handoff.tsv", "w");
    assert(out);
    fprintf(out, "action\tstride\tcases\tby_420\t421_to_434\tlater\tmissed\tmax_hit_ms\n");
    for (action = BACK; action <= TEMP; ++action) {
        for (stride = 1; stride <= 12; ++stride) {
            unsigned worst = 0, cases = stride * CONTROL_LOOP_PERIOD_MS;
            during = after = late = 0;
            for (slot = 0; slot < stride; ++slot) {
                for (offset = 0; offset < CONTROL_LOOP_PERIOD_MS; ++offset) {
                    run_case();
                    if (hits && first - BEGIN > worst) worst = first - BEGIN;
                }
            }
            fprintf(out, "%s\t%u\t%u\t%u\t%u\t%u\t%u\t%u\n", names[action], stride,
                    cases, during, after, late, cases - during - after - late, worst);
        }
    }
    assert(fclose(out) == 0);
    return 0;
}
