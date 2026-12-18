/* Start, sampled release and lift at and around real staggered Hall frames. */
static void consume(unsigned addr);
#include "transport.inc"
static void consume(unsigned addr) { (void)addr; }

static const unsigned frames[]={352,356,361,366,371,375,380,385,390,394,399};
enum trial { CLEAN, RELEASE, LIFT, EDGE, STALL };
static enum trial trial;
static unsigned last, delay, admitted, recovered, next, limit;
static uint64_t drift;
static void inject(unsigned t)
{
    if (t==320) assert(s_gate.seated && s_gate.armed);
    if (t==(trial==EDGE?last-14:320)) bus.buttons=0xfe;
    if (t==last){
        assert(s_ui.set_ms==ui_now_ms() && s_gate.seated && s_gate.armed);
        assert(((s_ui.inputs & UI_BIT_BTN_START)!=0)==(trial==EDGE));
        if (trial==RELEASE) bus.buttons=0xff;
        if (trial==LIFT || trial==EDGE) m.x=m.y=m.z=0;
        if (trial==STALL) {
            clock_ms+=drift;
            admitted+=button_is_pressed(BUTTON_START);
            assert(!button_is_pressed(BUTTON_START));
            return;
        }
    }
    if (trial==STALL) return;
    if (t==last+delay){
        bool hit=button_is_pressed(BUTTON_START);
        admitted+=hit;
        assert(!button_is_pressed(BUTTON_START));
        if (hit && !limit) assert(ui_now_ms()==s_ui.set_ms);
    }
    if ((trial==LIFT || trial==EDGE) && t==next)
        assert(!s_gate.seated && button_is_pressed(BUTTON_STOP));
    if (trial==RELEASE){
        if (t==last+28) bus.buttons=0xfe;
        if (t>=last+29){
            bool fresh=button_is_pressed(BUTTON_START);
            if(fresh) assert(t>=last+43 && (limit || ui_now_ms()==s_ui.set_ms));
            recovered+=fresh;
        }
    }
}
static unsigned run(void)
{
    admitted=recovered=0;
    for(unsigned i=0;i<10;++i){
        last=frames[i];
        next=frames[i+1];
        setup(0);
        run_task(trial==STALL?last+1:460,inject);
    }
    if (trial==RELEASE) assert(recovered==10);
    return admitted;
}
int main(int argc,char **argv)
{
    assert(argc==2);
    limit=!strcmp(argv[1],"frame")?0:!strcmp(argv[1],"grace")?1:2;
    printf("boundary %s\n",argv[1]);
    puts("after_ticks\tclean\trelease\tlift\tlift_at_debounce\tcases");
    for(delay=0;delay<=7;delay++){
        unsigned hits[STALL];
        for(trial=CLEAN;trial<STALL;++trial) hits[trial]=run();
        assert(hits[RELEASE]==(!delay?10u:0u));
        assert(hits[LIFT]==(delay==0?10u:limit==2?(delay<4?10u:delay==4?7u:0u):delay<=limit?10u:0u));
        assert(hits[EDGE]==(limit==2 && delay?hits[LIFT]:0u));
        printf("%u\t%u\t%u\t%u\t%u\t10\n",delay,hits[CLEAN],hits[RELEASE],hits[LIFT],hits[EDGE]);
    }
    trial=STALL;
    const uint64_t ages[]={0,1,2,100,1ULL<<32};
    for (unsigned i=0;i<sizeof ages/sizeof *ages;++i){
        drift=ages[i];
        unsigned hits=run();
        printf("pause_ms\t%llu\t%u\t10\n",(unsigned long long)drift,hits);
        if(!limit) assert(hits==(drift?0u:10u));
        if(drift>=100) assert(!hits);
    }
}
