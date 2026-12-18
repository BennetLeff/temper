static void consume(unsigned addr);
#include "transport.inc"
static void consume(unsigned addr) { (void)addr; }
enum trial { RELEASE, LIFT };
static enum trial trial;
static unsigned after, last, admitted, recovered;
static void inject(unsigned t)
{
    if (t == 320) {
        assert(s_gate.armed && s_gate.seated);
        bus.buttons = 0xfe;
    }
    if (t == last) {
        assert(s_ui.set_ms == ui_now_ms() && s_gate.seated && s_gate.armed);
        if (trial == RELEASE) bus.buttons = 0xff;
        else m.x = m.y = m.z = 0;
    }
    if (t == last + after) admitted += button_is_pressed(BUTTON_START);
    if (t == last + 7 && trial == LIFT)
        assert(!s_gate.seated && button_is_pressed(BUTTON_STOP));
    if (t == last + 28 && trial == RELEASE) bus.buttons = 0xfe;
    if (t == last + 48 && trial == RELEASE) recovered += button_is_pressed(BUTTON_START);
}
int main(int argc, char **argv) {
    assert(argc == 3);
    bool seven = !strcmp(argv[2],"seven");
    static const unsigned frames[] = {352,356,361,366,371,375,380,385,390,394,399};
    bool fixed = !strcmp(argv[1],"fixed");
    printf("guard %s %s\n",argv[2],argv[1]);
    puts("after_ticks\trelease_hits\tfresh\tlift_hits\tcases");
    for (after=1;after<=7;++after) {
        recovered=0;
        unsigned cases[2], early = 0;
        for(trial=RELEASE;trial<=LIFT;trial++){
            admitted=0;
            for(unsigned i=0;i<10;i++){
                last = seven ? 350+7*i : frames[i];
                if(trial==LIFT && after < (seven ? 7u : frames[i+1]-last)) ++early;
                setup(0);
                run_task(470,inject);
            }
            cases[trial]=admitted;
        }
        assert(cases[RELEASE]==(fixed?0u:10u) && recovered==10);
        assert(cases[LIFT]==early);
        printf("%u\t%u\t%u\t%u\t10\n",after,cases[RELEASE],recovered,cases[LIFT]);
    }
    return 0;
}
