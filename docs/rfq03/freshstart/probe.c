#include <stdbool.h>
static void consume(unsigned addr);
static void window(bool after,bool hall,bool temp);
#include "timed.inc"
#include "period.h"
static void consume(unsigned addr){(void)addr;}
enum test {NOMINAL,STOP,LIFT,COUNT};
static enum test mode;
static unsigned start,phase,read_us,hits,first,polls,anchor,minimum,reads;
static void window(bool after,bool hall,bool temp)
{
    unsigned t=bus.tick;
    (void)temp;
    if (t<320) return;
    assert(!critical && !mutex && s_ui.sampling==!after);
    if(after && hall && t>=start+15 && t<=start+100){
        polls++;
        if(anchor && t-anchor<minimum) minimum=t-anchor;
        anchor=t;
    }
    if(mode==COUNT) return;
    if(mode==LIFT) {
        if(!after || t!=340) return;
        assert(hall && micros==478 && s_ui.start_frame);
        m.x=m.y=m.z=0;
    } else if(t%CONTROL_LOOP_PERIOD_MS!=phase || after!=(read_us>micros)) return;
    unsigned saved=micros;
    if(after) micros=read_us;
    if(button_is_pressed(mode==STOP?BUTTON_STOP:BUTTON_START)){
        if(!hits++) first=t;
    }
    reads++;
    micros=saved;
}
static void inject(unsigned t){
    if(t==start) bus.buttons=mode==STOP?0xfd:0xfe;
    if(t==start+(mode==STOP?1u:100u)) bus.buttons=0xff;
    if(mode==LIFT && t==347) assert(!s_gate.seated && button_is_pressed(BUTTON_STOP));
}
static void one(void) {
    setup(0);
    hits=anchor=reads=polls=0;
    minimum=1000;
    run_task(520,inject);
    if(mode==NOMINAL) assert(hits<=1 && (!hits || (first>=start+15 && first<=start+100)));
    if(mode==STOP) assert(hits && first>start && first-start<=10);
    if(mode==STOP || mode==NOMINAL) assert(reads==20);
    if(mode==LIFT) assert(reads==1);
}
int main(int argc,char **argv)
{
    assert(argc==2);
    bool bounded=!strcmp(argv[1],"bounded");
    bool strict=!strcmp(argv[1],"strict");
    printf("profile %s shared %zu\n",argv[1],sizeof s_ui);
    start=320;
    mode=COUNT;
    one();
    printf("held 86 ticks %u polls shortest gap %u\n",polls,minimum);
    assert(minimum==(strict?4u:2u));
    if(!strict){
        mode=LIFT;
        unsigned offsets[]={479,577,578,999};
        for(unsigned k=0;k<4;++k){
            read_us=offsets[k];one();
            printf("lift %u us %u\n",read_us,hits);
            assert(hits==(!bounded || read_us<578));
        }
    }
    unsigned times[]={113,479,577,578,999};
    for(unsigned k=0;k<5;++k){
       read_us=times[k];
       for(mode=NOMINAL;mode<=STOP;mode++){
           unsigned seen=0,latest=0;
           for(start=320;start<339;start++)
               for(phase=0;phase<10;phase++){
                   one();
                   if(!hits) continue;
                   seen++;
                   if(first-start>latest) latest=first-start;
               }
           printf("%u\t%s\t%u\t190\t%u\n",read_us,mode==STOP?"Stop":"Start",seen,latest);
           if(mode==NOMINAL && !strict) assert(seen==(read_us==113 || (bounded && read_us>=578)?0u:190u));
       }
    }
}
