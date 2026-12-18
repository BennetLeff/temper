/* Simulated timelines only. The modified binding has no installed caller. */
#define main existing_harness
#include "test_n21_binding.c"
#undef main
#include "fixtures.h"
#if RECHECK
void review_feedback_expired(n21_binding_t *);
#endif
enum fault {NONE,BUS,RAIL,PERMIT,STATUS,PRIOR,DELAY9,DELAY10,DURING,AFTER};
static const char *labels[]={"normal","bus","rail","permit","unreadable","earlier_fault","age9","age10","during_call","after_return"};
static enum fault inject;
static unsigned released,stage,ordered;
static observer capture;
static observation tape[COUNT];

static bool ready(void *ctx,uint64_t rise,uint32_t epoch){
    (void)ctx;
    assert(F.now==rise+2000 && epoch==1 && permit_rb() && !F.pads_live);
    capture=begin_observation(epoch);
    for(int i=0;i<COUNT;i++)assert(observe(&capture,tape[i]));
    assert(current_evidence(&capture,epoch,2000));
    switch(inject){
    case BUS: F.bus_fault=true;break;
    case RAIL: F.rail_ok=false;break;
    case PERMIT: F.permit_stuck_low=true;break;
    case STATUS: F.status_fail=true;break;
    case PRIOR: atomic_store(&B.fault,N21_FAULT_CT_MON);break;
    case DELAY9: F.now+=9;break;
    case DELAY10: F.now+=10;break;
    default: break;
    }
    return true;
}
static bool monitor_outputs(void *ctx,bool on){
    bool ok=f_outputs(ctx,on);
    if(on && F.gate){
        ++released;
        if(inject==DURING)F.bus_fault=true;
    } else if(!on && stage==1){
        assert(!F.gate);stage=2;ordered++;
    }
    return ok;
}
static bool monitor_gate(void *ctx,bool on){
    if(!on && F.gate)stage=1;
    return f_gate(ctx,on);
}
static void start(enum fault f){
    inject=f;released=stage=ordered=0;
    fake_reset(true);
    F.ct_follow=true;
    assert(n21_config_default().mode==N21_MODE_INHIBITED);
    assert(bind_commissioned(commissioned_cfg()));
    B.ops.review_frame=ready;
    B.ops.pwm_outputs=monitor_outputs;
    B.ops.run_gate=monitor_gate;
    run_ms(100);
    assert(!F.gate && F.pads_live && F.bias_reads==0);
    power_set_level(50);
    run_ms(10);
}
static void races(void){
    for(enum fault f=NONE;f<=AFTER;f++){
        start(f);
        if(f==AFTER)F.bus_fault=true;
        bool allowed=!RECHECK || f==NONE || f==DELAY9 || f==AFTER;
        assert(released==(unsigned)(allowed || f==DURING));
        assert(F.gate==allowed && F.pads_live==allowed);
        if(!allowed) {
            assert(ordered==1 && tele().fault!=N21_FAULT_NONE);
            if(f==PRIOR)assert(tele().fault==N21_FAULT_CT_MON);
        }
        printf("%s\t%s\t%u\t%d\t%u\n",RECHECK?"recheck":"frame",labels[f],released,(int)F.gate,ordered);
    }
}
#if RECHECK
// Feed one complete receiver period. A separate caller checks advancing
// timestamps even if the sample producer itself goes silent.
static void watch(void){
    unsigned worst=0,count=0;
    for(int mode=0;mode<5;mode++)for(int at=2010;at<3720;at+=10){
        start(NONE);
        assert(F.gate && F.pads_live && released==1);
        int trip=0;
        for(int t=2010;t<=at+1100;t+=10){
            F.now=F.gate_rise_us+t;
            // Match the nominal propagated edges from the SPICE tape.
            int i=FIRST+(t%1710)/10;
            // The previous period's last 50 us of low time continue
            // across the boundary. Use the second frame near its origin.
            if(t%1710<=290)i+=171;
            observation v=tape[i];v.us=t;
            if(t>=at){
                if(mode==0 || mode==1)v.high=mode==1;
                if(mode==2)v.permit=false;
                if(mode==3)v.known=false;
            }
            if(mode!=4 || t<at)(void)observe(&capture,v);
            if(!current_evidence(&capture,1,t)){
                review_feedback_expired(&B);
                trip=t;
                break;
            }
        }
        assert(trip>=at && trip<=at+1040);
        if(mode>=2)assert(trip==at);
        if((unsigned)(trip-at)>worst)worst=(unsigned)(trip-at);
        assert(ordered==1 && !F.gate && !F.pads_live && tele().fault==N21_FAULT_HW);
        // Resume normal host ticks after the isolated fault interval.
        F.now=(F.now+124)/125*125;
        run_ms(30);
        power_set_level(0);run_ms(10);power_set_level(50);run_ms(30);
        assert(!F.gate && !F.pads_live && released==1 && tele().gate_rises==1);
        count++;
    }
    printf("Serial monitor: %u trips, %u us latest observed withdrawal, no repeat start.\n",count,worst);
}
#endif
int main(int argc,char **argv){
    assert(argc==2);load_waveforms(argv[1]);analog(tape,0,1.65);races();
#if RECHECK
    watch();
#endif
}
