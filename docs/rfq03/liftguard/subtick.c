/* A synthetic lift immediately after a successful Hall frame cannot
 * invalidate an API read until the task observes it or the stamp expires. */
static void consume(unsigned addr);
#include "transport.inc"
static void consume(unsigned addr) { (void)addr; }
static unsigned last,at,seen;
static void inject(unsigned t)
{
    if(t==320) bus.buttons=0xfe;
    if(t!=last) return;
    assert(s_gate.seated && s_gate.armed && s_ui.start_frame);
    assert(micros==478);
    m.x=m.y=m.z=0;
    micros=at;
    seen+=button_is_pressed(BUTTON_START);
    assert(!button_is_pressed(BUTTON_START));
}
int main(void)
{
    const unsigned frames[]={352,356,361,366,371,375,380,385,390,394};
    const unsigned times[]={479,999,1000,1001};
    for(unsigned i=0;i<4;++i){
        at=times[i];
        seen=0;
        for(unsigned j=0;j<10;++j){
            last=frames[j];
            setup(0);
            run_task(last+1,inject);
        }
        assert(seen==(at<1000?10u:0u));
        printf("lift_before_read_us\t%u\t%u\t10\n",at,seen);
    }
}
