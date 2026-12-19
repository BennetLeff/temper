// Host-only. Use the real I/J patched power service with the existing HAL mock.
#if !defined(HOST_BUILD) || defined(ESP_PLATFORM) || defined(NDEBUG)
#error "Offline host test only"
#endif
#define J4I_LINK
#include "test_p03.c"

enum loss { RX_A, RX_B, DOWNSTREAM, DIS_EVENT };
static unsigned armed_mask, dis_mask, report;
enum { PRE=6, ENTER, INSIDE, POST, AFTER };
enum { FALSE_GRANT=1, FALSE_RB=2, FALSE_P03=4 };
static struct {
    enum loss loss;
    unsigned point, faults;
    bool a, b, reject, lost;
    uint64_t issued, revoked, polled;
    n21_j11_observation_t observation;
} trial;

static bool local_permit(void) { return permit_rb() && trial.a && trial.b; }
// Abstract K boundary only. Both requests follow the same RUN and latch.
// Downstream rejection drops grant but need not lower either local signal.
static bool power_accept(void) { return local_permit() && !trial.reject; }
static bool false_high(unsigned fault) { return trial.lost && (trial.faults & fault); }

static void refresh(void)
{
    bool p03=(trial.a && trial.b) || false_high(FALSE_P03);
    bus.reg[0]=(bus.reg[0]&~8u) | (p03 ? 8u : 0u);
}

static void inject(unsigned point)
{
    if (trial.lost || trial.point!=point || !F.gate) return;
    assert(power_accept());
    trial.lost=true;
    if (trial.loss==RX_A) trial.a=false;
    if (trial.loss==RX_B) trial.b=false;
    if (trial.loss==DOWNSTREAM) trial.reject=true;
    if (trial.loss==DIS_EVENT) {
        trial.a=(armed_mask&1)!=0;
        trial.b=(armed_mask&2)!=0;
        trial.reject=dis_mask==3 && !report;
    }
    refresh();
    assert(!power_accept());
    if (!false_high(FALSE_GRANT)) trial.observation.falls++;
}

static size_t transfer_with_loss(void *ctx, uint8_t addr, uint8_t reg, uint8_t rx[2], uint32_t left)
{
    if (F.gate && !F.pads_live) inject(bus.step+1);
    size_t got=transfer(ctx,addr,reg,rx,left);
    if (F.gate && F.pads_live && bus.step==5 && !trial.polled) trial.polled=F.now;
    return got;
}

static bool read_status(void *ctx,n21_status_rb_t *s)
{
    if (!f_status(ctx,s)) return false;
    // PRE is the first readback after U8. AFTER is injected after the
    // final sample, so that status deliberately contains pre-loss data.
    if (!F.pads_live && bus.step==5) inject(PRE);
    s->permit_rb=local_permit() || false_high(FALSE_RB);
    if (F.pads_live) inject(AFTER);
    return true;
}

static bool feedback(void *ctx,bool *high)
{
    if (F.pads_live) inject(POST);
    bool raw=false;
    if (!f_bias(ctx,&raw)) return false;
    *high=(raw && power_accept()) || false_high(FALSE_GRANT);
    return true;
}

static bool outputs(void *ctx,bool on)
{
    if (on) inject(ENTER);
    if (!f_outputs(ctx,on)) return false;
    if (on && F.gate) {
        assert(!trial.issued);
        trial.issued=F.now;
        inject(INSIDE);
    }
    if (!on && trial.issued && !trial.revoked) trial.revoked=F.now;
    return true;
}

static bool observe(void *ctx,uint64_t attempt)
{
    (void)ctx;
    trial.observation=(n21_j11_observation_t){.attempt_us=attempt,.valid=true};
    return true;
}
static bool snapshot(void *ctx,n21_j11_observation_t *e)
{
    (void)ctx;
    *e=trial.observation;
    return true;
}

static void late_wake(void *ctx,uint32_t us)
{
    if (F.gate && !F.pads_live && trial.observation.valid && !trial.observation.rises) {
        assert(us>=625);
        f_delay(ctx,625);
        assert(power_accept() && F.now-F.gate_rise_us==625);
        trial.observation.high_us=F.now;
        trial.observation.rises++;
        us+=1000-625;
    }
    f_delay(ctx,us);
}

static void start(bool timed, enum loss loss,unsigned point,unsigned faults)
{
    reset_bus();
    memset(&trial,0,sizeof trial);
    trial.loss=loss;
    trial.point=point;
    trial.faults=faults;
    bus.realtime=true;
    adapter.read_pair=transfer_with_loss;
    n21_config_t c=commissioned_cfg();
    c.require_j11=true;
    n21_hw_ops_t o=ops();
    o.ctx=&adapter;
    o.read_j11_armed=j11_p03_read;
    o.read_bias_good=feedback;
    o.read_status=read_status;
    o.pwm_outputs=outputs;
    if (timed) {
        c.require_j11_observation=true;
        o.arm_j11_observation=observe;
        o.read_j11_observation=snapshot;
        o.delay_us=late_wake;
    }
    power_binding_t pb;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_BIND);
    assert(n21_set_aux_allowance(&B,G_aux) && power_service_bind(&pb));
    run_ms(100);
    assert(F.pads_live && !F.gate);
    power_set_level(50);
    for (unsigned n=0; n<50 && !B.j11_seen_low; n++) run_ms(1);
    assert(B.j11_pending && B.j11_seen_low && inhibited());
    trial.a=trial.b=true;
    refresh();
    run_ms(10);
    assert(F.gate_on_calls==1 && B.gate_rises==1);
}

static void withdrawals(bool timed, enum loss loss)
{
    unsigned refused=0, immediate=0, later=0, escaped=0;
    bool cable=loss==DOWNSTREAM;
    for(unsigned mask=0;mask<4;mask++) for(unsigned point=1;point<=AFTER;point++) {
        start(timed,loss,point,mask);
        assert(trial.lost && !power_accept());
        bool exposed=!cable ? mask!=3 : !(mask & FALSE_GRANT);
        if ((!cable && point<=3) || (point<=PRE && exposed)) {
            assert(!trial.issued && inhibited() && B.fault==N21_FAULT_HW);
            refused++;
        } else if (point<=POST && exposed) {
            assert(trial.issued && trial.revoked==trial.issued && inhibited() && B.fault==N21_FAULT_HW);
            immediate++;
        } else {
            assert(trial.issued && running() && !trial.polled && !trial.revoked);
            later++;
        }
        run_ms(10);
        assert(!power_accept());
        if (cable && !exposed) {
            assert(trial.polled && running() && test_pwm_generation());
            escaped++;
        } else {
            assert(inhibited() && B.fault==N21_FAULT_HW);
            if (trial.issued && trial.revoked!=trial.issued) {
                assert(trial.polled);
                assert(trial.issued && trial.revoked==trial.polled);
                assert(trial.polled-trial.issued==(timed?6375u:7375u));
            }
            power_set_level(0);
            run_ms(20);
            power_set_level(50);
            run_ms(20);
            assert(inhibited() && F.gate_on_calls==1);
        }
    }
    if (cable) assert(refused==12 && immediate==6 && later==22 && escaped==20);
    else assert(refused==21 && immediate==9 && later==10 && !escaped);
    if(loss==DIS_EVENT) return;
    printf("%s: 40 withdrawals, %u refused, %u revoked in callback tick, %u awaiting next tick, %u still requested after next tick.\n",
            cable?"Downstream":loss==RX_A?"RX A":"RX B",refused,immediate,later,escaped);
}
int main(int argc, char **argv)
{
    assert(argc==2);
    setbuf(stdout,NULL);
    for(unsigned timed=0; timed<2; timed++) {
        puts(timed?"Timestamped grant, wake 1 ms late":"Strict synchronous grant");
        start(timed,RX_A,0,0);
        assert(running() && power_accept());
        run_ms(10);
        assert(test_pwm_generation() && trial.polled && running());
        assert(trial.polled-trial.issued==(timed?6375u:7375u));
        printf("Healthy request, fresh P03 transaction complete %llu us after pad request.\n",
               (unsigned long long)(trial.polled-trial.issued));
        withdrawals(timed,RX_A);
        withdrawals(timed,RX_B);
        withdrawals(timed,DOWNSTREAM);
        FILE *traces=fopen(argv[1],"r");
        assert(traces);
        for(unsigned i=0;i<8;i++){
            unsigned cause;
            assert(fscanf(traces,"%u%u%u%u",&cause,&armed_mask,&dis_mask,&report)==4);
            assert(cause==i && !armed_mask && dis_mask==3 && !report);
            withdrawals(timed,DIS_EVENT);
        }
        unsigned extra;
        assert(fscanf(traces,"%u",&extra)==EOF && !ferror(traces));
        fclose(traces);
        puts("Eight L stop traces, 320 withdrawals. 168 refused, 72 revoked in callback tick, 80 revoked next tick. No persistent request.");
        for(unsigned line=0;line<2;line++){
            start(timed,line,1,FALSE_GRANT|FALSE_RB|FALSE_P03);
            run_ms(10);
            assert(trial.lost && !power_accept() && trial.polled && running() && test_pwm_generation());
        }
        puts("Two triple false-high controls still requesting PWM after next tick.");
    }
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
}
