/* Force a release at different actual Hall frames, and read on both sides
 * of the existing publication guard. No simulated control task waits. */
static void consume(unsigned addr);
#include "transport.inc"

_Static_assert(KNOB_CW_SIGN == -1 && UI_DEBOUNCE_POLLS == 15, "review encoder controls");
static const unsigned staggered[] = {352,356,361,366,371,375,380,385,390,394};
enum gesture { NORMAL, AT_RELEASE, WHILE_PUSHED, SHORT_PUSHED, REVERSE, HELD_START, DELAYED };
static enum gesture gesture;
static int sign;
static unsigned at, latency, early, first, residual, follow, fresh, calls;
static bool guarded, compact;
static button_id_t adjusted(int dir)
{
    return dir > 0 ? BUTTON_TEMP_UP : BUTTON_TEMP_DOWN;
}
static void angle(int x, int y)
{
    m.x = sign > 0 ? x : y;
    m.y = sign > 0 ? y : x;
}
static void consume(unsigned addr)
{
    if (!at || bus.tick != at || (addr != 0 && addr != 1 && addr != 99)) return;
    assert(!critical && mutex && s_ui.sampling);
    if (addr == 0 || addr == 1) calls |= 1u << addr;
    if (addr == 99) ++early;
    assert(!button_is_pressed(BUTTON_START));
    assert(!button_is_pressed(BUTTON_TEMP_UP));
    assert(!button_is_pressed(BUTTON_TEMP_DOWN));
}

static bool take(int dir)
{
    bool hit = button_is_pressed(adjusted(dir));
    assert(!button_is_pressed(adjusted(dir)));
    assert(!button_is_pressed(adjusted(-dir)));
    return hit;
}
static void inject(unsigned t)
{
    if (t == 320) {
        assert(s_gate.seated && s_gate.armed);
        if (gesture != NORMAL) m.z = 19000;
    }
    if (t == 330 && gesture == HELD_START) {
        assert(s_knob.pushed && !s_gate.armed);
        bus.buttons = 0xfe;
    }
    if (t + 6 == at) {
        if (gesture == WHILE_PUSHED) angle(10700,4300); /* about 22 degrees */
        if (gesture == SHORT_PUSHED) angle(9700,6400); /* about 33 degrees */
    }
    if (t + 1 == at) {
        assert(s_knob.pushed == (gesture != NORMAL));
        assert(s_gate.seated && !s_ui.enc_steps);
        if (gesture == HELD_START) assert(!(s_ui.inputs & UI_BIT_BTN_START));
        m.z = 0x3000;
        if (gesture != SHORT_PUSHED) angle(10700,4300);
    }
    if (t == at) {
        assert(early && calls == 3 && !s_ui.sampling);
        assert(!s_knob.pushed && s_gate.seated && s_ui.set_ms == ui_now_ms());
        if (guarded && gesture != NORMAL) assert(s_knob.ref_deg == s_knob.last_deg);
    }
    if (t == at + latency) {
        first += take(sign);
        if (gesture == DELAYED) return;
        if (gesture == REVERSE) angle(9000,7350); /* 39 degrees */
        else if (gesture == SHORT_PUSHED) angle(10700,4300);
        else angle(11340,2100); /* 10.5 degrees */
    }
    if (gesture != DELAYED && t == at + latency + 10) {
        residual += take(gesture == REVERSE ? -sign : sign);
        if (gesture == REVERSE) angle(9000,7350);
        else if (gesture == SHORT_PUSHED) angle(11340,2100);
        else angle(11500,800); /* 4 degrees, fresh step from the release point */
    }
    if (gesture != DELAYED && t == at + latency + 20)
        follow += take(sign);
    if (t >= at && t < 540) assert(!button_is_pressed(BUTTON_START));
    if (t == 540) bus.buttons = 0xff;
    if (t == 570) bus.buttons = 0xfe;
    if (t == 590) fresh += button_is_pressed(BUTTON_START);
}
int main(int argc,char **argv)
{
    assert(argc == 2);
    guarded = !strcmp(argv[1],"guarded");
    compact = !strcmp(argv[1],"fixed");
    assert(guarded || compact || !strcmp(argv[1],"combined") || !strcmp(argv[1],"drop"));
    const char *label[] = {"clean","release","held","partial","reverse","held_Start","delayed"};
    printf("profile %s\n",argv[1]);
    puts("gesture\tdelay\tinitial\tsecond\tthird\tfresh_Start\tcases");
    for (gesture=NORMAL;gesture<=DELAYED;gesture++) {
        for (unsigned j=0; j<2; ++j) {
            latency = gesture == DELAYED ? 99+j : 20*j;
            first = residual = follow = fresh = 0;
            for (unsigned i=0;i<10;++i)
                for (sign=-1;sign<=1;sign+=2) {
                    at = compact ? 350+5*i : staggered[i];
                    early = calls = 0;
                    setup(0);
                    run_task(591,inject);
                }
            printf("%s\t%u\t%u\t%u\t%u\t%u\t20\n",label[gesture],latency,first,residual,follow,fresh);
            fflush(stdout);
            assert(fresh == 20);
            bool ignore = guarded || !strcmp(argv[1],"drop");
            bool whole = gesture != SHORT_PUSHED && gesture != WHILE_PUSHED;
            bool initial = gesture == NORMAL || (whole && !ignore && latency < 100);
            bool next = gesture != DELAYED &&
                        (gesture == REVERSE ? guarded : !guarded || gesture == NORMAL);
            bool last = gesture == SHORT_PUSHED ||
                        (guarded && (gesture == AT_RELEASE || gesture == HELD_START || gesture == WHILE_PUSHED));
            assert(first == 20u*initial && residual == 20u*next && follow == 20u*last);
        }
    }
}
