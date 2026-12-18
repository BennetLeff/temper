/* The callback runs synchronously at a mocked SPI boundary with the UI mux
 * released. It never tries to take the bus mutex. */
static void consume(unsigned addr);
#include "transport.inc"

enum fault { BACK, MISS, DIRECTION, INVERT_STOP, STOP, CLEAN, BACK_MISS, STEP };
static enum fault fault;
static unsigned observe, when, hits, early, after, stops, recovered;
static bool done_once;

static bool request(void)
{
    return button_is_pressed(fault == BACK_MISS ? BUTTON_BACK :
                             fault == STEP ? BUTTON_TEMP_UP : BUTTON_START);
}

static void consume(unsigned addr)
{
    if (!when || bus.tick != when || addr != observe || done_once) return;
    assert(!critical && mutex && bus.gpio_reads == when + 1);
    done_once = true;
    ++hits;
    early += request();
    if (fault == STOP) {
        assert(button_is_pressed(BUTTON_STOP));
        ++stops;
    }
}

static void inject(unsigned t)
{
    if (t == 320) {
        assert(s_gate.seated && s_gate.armed);
        if (fault == STEP) {
            m.x = 10700;
            m.y = 4300;
        } else {
            bus.buttons = fault == BACK_MISS ? 0xfb : 0xfe;
        }
    }
    if (t + 1 == when) {
        platform_ui_diag_t d;
        assert(platform_ui_diag(&d) && d.knob == KNOB_PRESENT);
        if (fault == STEP) assert(d.enc_steps == 1);
        else if (fault == BACK_MISS) assert(!(d.inputs & 4));
        else assert(!(d.inputs & 1) && s_gate.armed);
        switch (fault) {
        case BACK: bus.buttons = 0xfa; break;
        case MISS: case BACK_MISS: bus.fail_input = true; break;
        case DIRECTION: bus.reg[0] = 0xff; break;
        case INVERT_STOP: bus.buttons = 0xfc; bus.reg[1] = 2; break;
        case STOP: bus.buttons = 0xfc; break;
        default: break;
        }
    }
    if (t == when) {
        assert(done_once);
        after += request();
        if (fault == INVERT_STOP) {
            assert(s_exp_resets == 1 && bus.reg[1] == 0 && button_is_pressed(BUTTON_STOP));
            ++stops;
        }
        bus.fail_input = false;
        bus.reg[0] = UI_EXP_IODIR;
        if (fault != STEP && fault != BACK_MISS) bus.buttons = 0xfe;
    }
    if (t > when && t < 640 && fault != STEP && fault != BACK_MISS)
        assert(!request()); /* No second Start while held, even after re-seating. */
    if (t == 640) bus.buttons = 0xff;
    if (t == 675 && fault != STEP) bus.buttons = fault == BACK_MISS ? 0xfb : 0xfe;
    if (t == 690 && fault != STEP) {
        assert(request());
        ++recovered;
    }
}

int main(void)
{
    const char *names[] = {"Back down", "GPIO fail", "IODIR bad", "IPOL hides Stop",
                           "Stop down", "Clean Start", "Back GPIO fail", "Clean step"};
    assert(transport_suite() == 0);
    for (fault = BACK; fault <= STEP; ++fault) {
        hits = early = after = stops = recovered = 0;
        for (observe = 0; observe <= 1; ++observe) { /* IODIR and IPOL */
            for (when = 350; when <= 354; ++when) {
                setup(0);
                done_once = false;
                run_task(691, inject);
            }
        }
        assert(hits == 10 && recovered == (fault == STEP ? 0u : hits));
        assert(stops == ((fault == STOP || fault == INVERT_STOP) ? hits : 0u));
        if (fault == CLEAN || fault == STEP) assert(early + after == hits);
        printf("%s: %u mid-poll, %u after, %u Stops checked, %u fresh presses out of %u cases\n",
               names[fault], early, after, stops, recovered, hits);
    }
    /* With the control read deferred until completion, each challenged
     * Start should already be disarmed on every revision. */
    for (fault = BACK; fault <= INVERT_STOP; ++fault) {
        hits = early = after = stops = recovered = 0;
        for (when = 350; when <= 354; ++when) {
            setup(0);
            done_once = true;
            run_task(691, inject);
        }
        assert(!hits && !early && !after && recovered == 5);
    }
    puts("20 scheduled reads deferred until after publication, zero challenged Starts.");
    /* Even after both configuration reads, a successful expander poll
     * may wait for a Hall transfer before publishing the new state. */
    hits = early = after = stops = recovered = 0;
    fault = BACK;
    observe = 99; /* Hall frame */
    for (when = 350; when <= 395; when += 5) {
        setup(0);
        done_once = false;
        run_task(691, inject);
    }
    assert(hits == 10 && !after && recovered == 10);
    printf("Back down during Hall frame: %u Starts in %u cases\n", early, hits);
    return 0;
}
