// This unit includes the existing simulated n21 hardware and timebase.
// The only link target is the temporary host test executable.
#define main n21_standard_tests
#include "test_n21_binding.c"
#undef main
#include "fixtures.h"
#include <string.h>
#include "controller_pins.h"
_Static_assert(CTRL_GPIO_BIAS_GOOD_RB==35 && CTRL_GPIO_PERMIT_RB==36,"R8 pins required");
static observation record[COUNT];
static int called;
static bool missing_data, high_now;
static uint64_t capture_anchor;

static bool final_level(void *ctx,bool *high){
    bool unused;
    assert(permit_rb() && !F.pads_live && F.now-F.gate_rise_us==2000);
    bool good=f_bias(ctx,&unused);
    *high=high_now;
    return good;
}
#if GUARDED
static bool frame(void *ctx,uint64_t when,uint32_t attempt){
    (void)ctx;
    assert(permit_rb() && !F.pads_live && F.now-when==2000 && when==F.gate_rise_us);
    ++called;
    return !missing_data && when==capture_anchor && replay(record,COUNT,attempt);
}
#endif

enum mode { INTACT,LEAK,LOST,OPEN,SHORTED,OLD_PAIR,DC_HIGH,SINGLE,
    NO_FRAME,NO_LEVEL,NO_DATA,READ_FAIL,STALE,EPOCH,PERMIT_LOSS,GAP,FINAL_LOW,IMITATION };
static const char *names[]={"intact","healthy_47k","lost_47k","open_47k","shorted",
    "old_47k_U40_low","stuck_high","single_rise","no_frame_callback","no_level_callback",
    "capture_missing","level_read_error","old_anchor","other_epoch","lost_permit_sample",
    "missing_sample","final_pin_low","exact_imitation"};

static void challenge(enum mode m){
    fake_reset(true);
    assert(n21_config_default().mode==N21_MODE_INHIBITED);
    F.ct_follow=true;
    F.bias_fitted=m!=NO_LEVEL;
    assert(bind_commissioned(commissioned_cfg())); // synthetic fixture from n21 tests
    if(F.bias_fitted) B.ops.read_bias_good=final_level;
#if GUARDED
    if(m!=NO_FRAME) B.ops.review_frame=frame;
#endif
    called=0;
    missing_data=m==NO_DATA;
    analog(record,m<=SHORTED?m:0,1.65);
    if (m==SINGLE || m==DC_HIGH || m==OLD_PAIR){
        // Monotone step compatible with U458's two observed states.
        for(int i=0;i<COUNT;i++) record[i].high=m==DC_HIGH || record[i].us>=1000;
    }
    if(m==GAP) record[210].known=false;
    if(m==EPOCH) record[350].epoch=2;
    if(m==PERMIT_LOSS) record[270].permit=false;
    if(m==LOST || m==OLD_PAIR) { F.tank_rms_on=0;F.ct_zc_fail=true; }
    if(m==IMITATION) {
        for(int i=0;i<COUNT;i++) {
            int t=record[i].us;
            record[i].high=(t>=100 && t<450)||(t>=650 && t<1610)||t>=1810;
        }
    }
    high_now=record[COUNT-1].high && m!=FINAL_LOW;
    run_ms(100);
    assert(F.pads_live && !F.gate && !permit_rb());
    F.bias_read_fail=m==READ_FAIL;
    capture_anchor=F.now+10000-(m==STALE?1:0);
    power_set_level(50);
    run_ms(10);
    n21_telemetry_t a=tele();
    bool expect=GUARDED ? m==INTACT || m==LEAK || m==IMITATION : m==NO_LEVEL || (high_now && m!=READ_FAIL);
    assert(F.gate==expect && a.gate_on==expect && a.bias_refused==!expect);
    assert(a.fault==N21_FAULT_NONE && !c39_gate_rise_with_pads_live && !c39_pads_released_early);
    if (GUARDED && (m==NO_LEVEL || m==NO_FRAME)) assert(!a.gate_rises && !F.gate_on_calls);
    printf("%s\t%s\t%u\t%u\t%d\t%d\t%d\n",GUARDED?"frame":"level",names[m],(unsigned)a.gate_rises,
        F.bias_reads,called,(int)F.gate,(int)a.bias_refused);
    if(!expect){
        run_ms(30);
        assert(!F.gate && tele().bias_refused && tele().gate_rises==a.gate_rises);
    }
    if(GUARDED && m==INTACT){
        power_set_level(0);run_ms(30);
        assert(!F.gate && !tele().bias_refused);
        // Re-stamp only the anchor. The first trial's epoch cannot be reused.
        capture_anchor=(F.now/10000+1)*10000;
        power_set_level(50);run_ms(10);
        assert(!F.gate && tele().bias_refused && tele().gate_rises==2 && called==2);
    }
}
int main(int argc,char **argv){
    assert(argc==2);
    load_waveforms(argv[1]);
    for(int m=INTACT;m<=IMITATION;m++) challenge((enum mode)m);
}
