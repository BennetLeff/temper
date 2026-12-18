static void consume(unsigned addr);
#include "transport.inc"
_Static_assert(KNOB_LOST_MS == 100 && TMAG5170_POLL_MS == 5, "revisit test ages");
static int sign, next;
static unsigned target;
static uint64_t origin;
static unsigned phase, spacing, attempts;
static void consume(unsigned addr)
{
    if (addr != 0 || bus.tick < 320 || bus.tick % 10 != phase) return;
    assert(mutex && !critical);
    ++attempts;
    assert(!button_is_pressed(BUTTON_TEMP_UP));
    assert(!button_is_pressed(BUTTON_TEMP_DOWN));
}

static void simulate(unsigned t)
{
    if (t == 320) {
        assert(s_gate.seated && s_gate.armed);
        m.x = sign == 1 ? 10700 : 4300;
        m.y = sign == 1 ? 4300 : 10700;
    }
    if (!origin && s_ui.enc_steps) {
        assert(s_ui.enc_steps == sign && s_ui.set_ms == ui_now_ms());
        origin = s_ui.set_ms;
    }
    if (origin && ui_now_ms() - origin + 1 == target) bus.until = t + 1;
    if (origin && next && ui_now_ms() - origin + TMAG5170_POLL_MS == spacing) {
        if (next == sign) {
            m.x = sign == 1 ? 11500 : 1200;
            m.y = sign == 1 ? 1200 : 11500;
        } else {
            m.x = sign == 1 ? 7200 : 9100;
            m.y = sign == 1 ? 9100 : 7200;
        }
    }
}

static int run(unsigned age, int want, bool diag_first)
{
    setup(0);
    attempts = origin = 0;
    target = age;
    run_task(1400, simulate);
    assert(origin && origin <= UINT32_MAX);
    assert(attempts > 0);
    assert(ui_now_ms() == origin + age);
    assert(ui_now_ms() - s_ui.set_ms <= 5);
    assert(ui_now_ms() > UINT32_MAX);
    platform_ui_diag_t d;
    if (diag_first) assert(platform_ui_diag(&d) && d.knob == KNOB_PRESENT && d.enc_steps == want);
    int actual = 0;
    for (unsigned i = 0; i < 3; ++i) {
        if (button_is_pressed(BUTTON_TEMP_UP)) ++actual;
        if (button_is_pressed(BUTTON_TEMP_DOWN)) --actual;
    }
    assert(platform_ui_diag(&d) && d.enc_steps == 0);
    assert(!button_is_pressed(BUTTON_STOP));
    assert(actual == want);
    return actual;
}

int main(void)
{
#ifdef TURN_CAPACITY
    const bool limited = true;
#else
    const bool limited = false;
#endif
    printf("shared bytes %zu\n", sizeof s_ui);
    printf("age_ms\tsecond_after_ms\tsecond_relative\tcases\tsteps_relative_sum\n");
    const unsigned rows[][3] = {
        {99,0,0}, {100,0,0}, {1000,0,0},
        {99,80,1}, {100,80,1}, {180,80,1},
        {99,80,2}, {101,100,1}, {101,100,2},
        {1001,1000,1}, {1001,1000,2}
    };
    for (unsigned i=0; i<sizeof rows / sizeof *rows; ++i) {
        unsigned age = rows[i][0];
        spacing = rows[i][1];
        int relative = rows[i][2] == 2 ? -1 : (int)rows[i][2];
        int sum = 0;
        int want = 1 + relative;
        if (limited && age >= 100)
            want = relative && age - spacing < 100 && (relative > 0 || spacing >= 100) ? relative : 0;
        for (sign=-1; sign<=1; sign+=2) {
            next = sign * relative;
            for (phase=0; phase<10; ++phase)
                sum += sign * run(age, sign * want, phase % 2);
        }
        printf("%u\t%u\t%d\t20\t%d\n",age,spacing,relative,sum);
    }
#ifdef TURN_CAPACITY
    /* Direct queue stress. This input rate is synthetic. */
    for (int dir = -1; dir <= 1; dir += 2) {
        setup(0);
        portENTER_CRITICAL(&s_mux);
        uint64_t base = UINT32_MAX - 9u;
        add_turns_locked(dir * 101, base, base);
        assert(s_ui.enc_steps == dir * 100);
        add_turns_locked(-dir * 70, base + 5, base + 5);
        add_turns_locked(dir * 70, base + 20, base + 20);
        assert(s_ui.enc_steps == dir * 100);
        expire_turns_locked(base + 100);
        assert(s_ui.enc_steps == dir * 70);
        expire_turns_locked(base + 120);
        assert(s_ui.enc_steps == 0);
        add_turns_locked(dir, base + 120, base + 220);
        assert(s_ui.enc_steps == 0); /* delayed publication */
        add_turns_locked(dir, base + 221, base + 221);
        expire_turns_locked(base + 221 + (1ULL << 32));
        assert(s_ui.enc_steps == 0);
        portEXIT_CRITICAL(&s_mux);
    }
#endif
    return 0;
}
