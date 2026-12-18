static void consume(unsigned addr);
#include "transport.inc"

enum event { CLEAN, BACK, STOP, GPIO, DIR, PUSH, LIFT, INVERT };
static enum event event;
static bool motion, early, guarded;
static int dir;
static unsigned when, ask, samples, during, later, recovered;
static bool request(void)
{
    return button_is_pressed(motion ? (dir > 0 ? BUTTON_TEMP_UP : BUTTON_TEMP_DOWN) : BUTTON_START);
}
static void consume(unsigned addr)
{
    if (addr != 99 || bus.tick != when || samples) return;
    assert(mutex && !critical && bus.gpio_reads == when + 1);
    ++samples;
    if (!motion) during += request();
}
static void move(int sign)
{
    m.x = sign == 1 ? 10700 : 4300;
    m.y = sign == 1 ? 4300 : 10700;
}
static void inject(unsigned t)
{
    if (t == 320) {
        assert(s_gate.seated && s_gate.armed);
        if (motion) move(dir); else bus.buttons = 0xfe;
    }
    if (t+1 == when) {
        assert(s_gate.seated && s_gate.armed);
        if (motion) assert(s_ui.enc_steps == dir);
        else assert(!(s_ui.inputs & UI_BIT_BTN_START));
        switch(event) {
        case CLEAN: break;
        case STOP: bus.buttons &= ~2u; break;
        case BACK: bus.buttons &= ~4u; break;
        case GPIO: bus.fail_input = true; break;
        case DIR: bus.reg[0] = 0xff; break;
        case PUSH: m.z = 19000; break;
        case LIFT: m.x = m.y = m.z = 0; break;
        case INVERT: bus.buttons &= ~2u; bus.reg[1] = 2; break;
        }
    }
    if (t == when) {
        if (event == PUSH) assert(s_knob.pushed);
        if (event == DIR || event == INVERT || event == LIFT) m.x = m.y = 8192;
        if (event == LIFT) assert(!s_gate.seated && button_is_pressed(BUTTON_STOP));
        if (event == INVERT || event == STOP) assert(button_is_pressed(BUTTON_STOP));
        bus.buttons = motion ? 0xff : 0xfe;
        bus.reg[0] = UI_EXP_IODIR;
        bus.fail_input = false;
        m.z = 0x3000;
    }
    if (t == when+ask) {
        later += request();
        assert(!request());
    }
    if (!motion && t > when && t < 660) assert(!request());
    if (t == 660) {
        bus.buttons = 0xff;
        if (motion) {
            assert(s_gate.seated);
            if (event == LIFT || event == INVERT || event == DIR) move(dir);
            else {m.x=dir==1 ? 11500 : 1200; m.y=dir==1 ? 1200 : 11500;}
        }
    }
    if (t == 680 && !motion) bus.buttons = 0xfe;
    if (t == 700) recovered += request();
}
int main(int argc, char **argv)
{
    assert(argc == 2);
    early = !strcmp(argv[1], "early");
    guarded = !strcmp(argv[1], "cancel");
    assert(early || guarded || !strcmp(argv[1],"compact"));
    const char *names[]={"clean","Back","Stop","GPIO","direction","push","lift","polarity"};
    printf("mode %s\n",argv[1]);
    puts("action\tevent\tdelay\tHall_read\tafter\tfresh\tcases");
    for (unsigned i=0; i<(early ? 1u : 2u); ++i) {
        motion=i;
        for (event=CLEAN;event<=INVERT;++event) {
            for (ask=0;ask<=(motion ? 20u : 0u);ask+=20) {
                during=later=recovered=0;
                unsigned n=0;
                for (dir=1;dir>=(motion ? -1 : 1);dir-=2) {
                    for (when=350;when<=395;when+=5) {
                        setup(0);
                        samples=0;
                        run_task(701,inject);
                        assert(samples == (event!=INVERT && event!=DIR));
                        ++n;
                    }
                }
                printf("%s\t%s\t%u\t%u\t%u\t%u\t%u\n",motion?"turn":"Start",names[event],ask,during,later,recovered,n);
                fflush(stdout);
                assert(recovered==n);
                if (!motion) {
                    assert(during == (early && (event==CLEAN || event==PUSH || event==LIFT) ? n : 0));
                    assert(later == (!early && event==CLEAN ? n : 0));
                } else {
                    assert(later == (event==CLEAN || (!guarded && event!=LIFT && event!=INVERT && event!=DIR) ? n : 0));
                }
            }
        }
    }
}
