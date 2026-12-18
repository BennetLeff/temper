static void consume(unsigned addr);
#include "transport.inc"
_Static_assert(UI_DEBOUNCE_POLLS == 15 && TMAG5170_POLL_MS == 5, "review release boundary");

static unsigned fault, lag, queue, fresh;
static int dir;
static button_id_t button;
static void consume(unsigned addr) { (void)addr; }
static void inject(unsigned t)
{
    if (t == 320) assert(s_gate.seated && s_gate.armed);
    if (t == 379 - lag) {
        if (fault == 0) bus.buttons = 0xfb;
        if (fault == 1) bus.buttons = 0xfd;
        if (fault == 2) bus.fail_input = true;
    }
    if (t == 379) {
        m.x = dir == 1 ? 10700 : 4300;
        m.y = dir == 1 ? 4300 : 10700;
    }
    if (t == 380 - lag) {
        if (fault == 1) assert(button_is_pressed(BUTTON_STOP));
        bus.buttons = 0xff;
        bus.fail_input = false;
    }
    if (t == 380) {
        assert(s_gate.seated);
        assert(platform_debounce_released(&s_deb, UI_BIT_BTN_BACK | UI_BIT_BTN_STOP, 15)
               == (lag >= 15));
    }
    if (t == 400) {
        queue += button_is_pressed(button);
        assert(!button_is_pressed(button));
        m.x = dir == 1 ? 11500 : 1200;
        m.y = dir == 1 ? 1200 : 11500;
    }
    if (t == 415) {
        fresh += button_is_pressed(button);
        assert(!button_is_pressed(button));
    }
}
int main(int argc, char **argv)
{
    assert(argc == 2);
    bool guarded = !strcmp(argv[1],"cancel");
    assert(guarded || !strcmp(argv[1],"compact"));
    puts("release_polls\tread\tfresh\tcases");
    for (lag=0;lag<=16;lag++) {
        queue = fresh = 0;
        for (fault=0;fault<3;++fault) {
            for (dir=-1;dir<=1;dir+=2) {
                setup(0);
                button = dir > 0 ? BUTTON_TEMP_UP : BUTTON_TEMP_DOWN;
                run_task(416,inject);
            }
        }
        assert(queue == (guarded && lag<15 ? 0u : 6u) && fresh==6);
        printf("%u\t%u\t%u\t6\n",lag,queue,fresh);
    }
}
