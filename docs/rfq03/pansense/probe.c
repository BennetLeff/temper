// No ESP-IDF drivers, live binding, power service, firmware entry or GPIO.
#include "n21_binding.h"
#include <math.h>
#include <assert.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#include "types.inc"
#include "window.h"

#define IRAM_ATTR
#define pdTRUE true
#define pdMS_TO_TICKS(x) (x)
#define MCPWM_CAP_EDGE_POS 1
typedef unsigned mcpwm_cap_channel_handle_t;
typedef struct { uint32_t cap_value; int cap_edge; } mcpwm_capture_event_data_t;
static struct {
    bridge_cycle_t cycle;
    unsigned cap_mutex, cap[CAP_COUNT];
    uint32_t cap_hz;
    cap_log_t log[CAP_COUNT];
} hw;
static const frame_t *feed;
static bool xSemaphoreTake(unsigned m, unsigned wait) {return !m && wait == 1;}
static void xSemaphoreGive(unsigned m) {assert(!m);}
static int mcpwm_capture_channel_enable(unsigned ch) {(void)ch;return feed->io_ok ? 0 : -1;}
static int mcpwm_capture_channel_disable(unsigned ch) {(void)ch;return feed->io_ok ? 0 : -1;}
static uint64_t esp_timer_get_time(void) {return feed->observed_tick / 80;}
static void esp_rom_delay_us(uint32_t wait);
#include "native.inc"

static void esp_rom_delay_us(uint32_t wait)
{
    assert(wait == n21_capture_window_us(feed->period, 2));
    // Reproduce delivered callbacks, including pending data during a failed API call.
    for (unsigned ch=0; ch<=C0_CTZC; ch++) {
        const cap_log_t *v = ch == C0_HA ? &feed->ha : ch == C0_CTZC ? &feed->ct : NULL;
        if (!v) continue;
        for (unsigned i=0; i<v->n; i++) {
            mcpwm_capture_event_data_t e={v->value[i],v->pos[i]};
            assert(!on_cap(ch,&e,&hw.log[ch]));
        }
    }
}

static uint64_t now_us(const n21_binding_t *b)
{
    (void)b;
    return esp_timer_get_time();
}

static void latch(n21_binding_t *b, n21_fault_t reason)
{
    // Observe only. No binding code or hardware is linked.
    b->fault=reason;
}

static bool original(const frame_t *f, float *result)
{
    feed=f;
    hw.cycle.period=f->period;
    hw.cycle.dead_ticks=f->dead;
    hw.cap_hz=f->hz;
    uint64_t now=f->begin_tick/80;
    n21_binding_t state={0};
    n21_binding_t *b=&state;
    b->ops.read_ct_zc=hw_read_ct_zc;
    b->cfg.ct_zc_max_age_us=2000;
    b->phase=(n21_phase_cfg_t){.period_ticks=f->period,.vsw_delay_ticks=8,
                               .min_lag_rad=5.0f*0.0174532925f};
    float cos_phi=1.0f, phi=NAN;
    bool phi_valid=false;
#include "receipt.inc"
    *result=phi;
    assert(phi_valid==(b->fault==N21_FAULT_NONE));
    return phi_valid;
}

static void put(cap_log_t *l,uint32_t tick,bool pos)
{
    assert(l->n<CAP_EDGES);
    l->value[l->n]=tick;
    l->pos[l->n]=pos;
    l->n++;
}

static frame_t generate(uint32_t freq,uint32_t offset,uint32_t lag,uint64_t begin,uint64_t seq)
{
    bridge_cycle_t c;
    assert(bridge_plan_cycle(80000000u,freq,200u,1.0f,&c));
    uint32_t length=n21_capture_window_us(c.period,2)*80;
    frame_t f={.fenced=true,.io_ok=true,.seq=seq,.hz=80000000,.period=c.period,.dead=c.dead_ticks,
               .begin_tick=begin,.end_tick=begin+length,.observed_tick=begin+length+80};
    for (uint32_t i=0; i<length; i++) {
        uint32_t tick=(i+offset)%c.period;
        if (tick==c.pulse[0].rise) put(&f.ha,begin+i,true);
        if (tick==c.pulse[0].rise+c.pulse[0].width) put(&f.ha,begin+i,false);
        if (tick==lag) put(&f.ct,begin+i,true);
    }
    return f;
}

static unsigned alignment(uint32_t freq)
{
    frame_t init=generate(freq,0,300u,0,1);
    for (unsigned off=0; off<init.period; off++) {
        // Independent reference from the known synthetic edge time.
        frame_t f=generate(freq,off,300u,UINT32_MAX-1000u,1);
        float native, strict;
        history_t h={0};
        assert(original(&f,&native) && sample(&h,&f,&strict));
        assert(native==strict && fabsf(strict-6.28318530718f*292.0f/init.period)<1e-6f);
    }
    return init.period;
}

static void compare(const char *name,const frame_t *f,history_t h,bool old,bool wanted)
{
    float first, second=123;
    if (original(f,&first)!=old) {fprintf(stderr, "R8 mismatch %s\n",name); abort();}
    assert(sample(&h,f,&second)==wanted);
    assert(wanted ? second==first : isnan(second));
    printf("%s\t%d\t%d\n",name,old,wanted);
}

enum stream {VALID, REPLAY, LONE, LESS, NO_FENCE, MISSING, RESTAMPED};
static unsigned half_cycle(enum stream mode,bool checked)
{
    n21_half_t half;
    history_t hist={0};
    uint64_t begin=1000000;
    n21_half_begin(&half, begin);
    frame_t seed=generate(50000,0,300,(begin+625)*80,1);
    for (unsigned j=1; j<=12; j++) {
        uint64_t now=begin+625*j;
        frame_t f=generate(50000,0,300,now*80,j);
        if (mode==REPLAY) {f.ha=seed.ha; f.ct=seed.ct;}
        if (mode==LONE) f.ct.n=1;
        if (mode==NO_FENCE) f.fenced=false;
        if (mode==MISSING && j==4) f.ct.n=0;
        if (mode==RESTAMPED) {
            f.ha=seed.ha; f.ct=seed.ct;
            for (unsigned k=0;k<f.ha.n;k++) f.ha.value[k]+=(uint32_t)(f.begin_tick-seed.begin_tick);
            for (unsigned k=0;k<f.ct.n;k++) f.ct.value[k]+=(uint32_t)(f.begin_tick-seed.begin_tick);
        }
        bool requested=j<=(mode==LESS ? 3 : 4);
        float phi=NAN;
        bool valid=requested && (checked ? sample(&hist,&f,&phi) : original(&f,&phi));
        // The native stale-fault path breaks the half if a required capture was refused.
        if (requested && !valid) half.broken=true;
        input_sample_t s={.bus_v=169.0f,.tank_rms_a=requested ? 3.0f : 0.2f,
                          .cos_phi=valid ? cosf(phi) : 1.0f};
        n21_half_add(&half,now,&s);
        n21_half_note(&half,50000u,valid,phi,0.0f);
    }
    n21_half_result_t out;
    input_limits_cfg_t cfg=input_limits_native21();
    if (!n21_half_close(&half,&cfg,begin+8333,1500,1.0f,&out))
        return 0;
    return out.phi_n;
}

int main(void)
{
    const uint32_t rates[]={35000,50000,60000};
    for (unsigned k=0;k<3;k++)
        printf("requested_Hz\t%u\tall_offsets_at_counter_wrap\t%u\n",rates[k],alignment(rates[k]));
    frame_t base=generate(50000,0,300,80000000,7);
    frame_t prior=generate(50000,0,300,79950000,6), f;
    history_t h={0};
    float phi;
    assert(sample(&h,&prior,&phi));
    assert(!sample(&h,NULL,&phi) && isnan(phi));
    assert(!sample(NULL,&base,&phi) && isnan(phi));
    puts("window\tR8_phase\tfenced_phase");
    compare("fresh",&base,h,true,true);
    compare("same_frame",&prior,h,true,false);
#define ATTACK(label,old,change) do { f=base; change; compare(label,&f,h,old,false); } while (0)
    ATTACK("old_sequence",true,f.seq=5);
    ATTACK("skipped_window",true,f.seq=8);
    ATTACK("before_fence",true,f.ha=prior.ha;f.ct=prior.ct);
    ATTACK("no_fence",true,f.fenced=false);
    ATTACK("ct_missing",false,f.ct.n=0);
    ATTACK("ha_missing",false,f.ha.n=0);
    ATTACK("lone_ct",true,f.ct.n=1);
    ATTACK("lone_ha",true,f.ha.n=1);
    ATTACK("trailing_ct_missing",true,f=generate(50000,200,300,80000000,7);assert(f.ct.n==3);f.ct.n--);
    ATTACK("duplicated_edge",true,f.ct.value[1]=f.ct.value[0]);
    ATTACK("wrong_polarity_log",true,f.ct.pos[1]=0);
    ATTACK("duplicate_fall",true,f.ha.pos[2]=0);
    ATTACK("one_tick_ct_drift",true,f.ct.value[1]++);
    ATTACK("one_tick_width_error",true,f.ha.value[1]--);
    ATTACK("failed_api_with_callbacks",true,f.io_ok=false);
    ATTACK("negative_age",true,f.observed_tick=f.end_tick-1);
    ATTACK("read_too_late",false,f.observed_tick=f.begin_tick+2001*80);
    ATTACK("sub_us_excess",true,f.observed_tick=f.begin_tick+2000*80+1);
    ATTACK("read_before_start",false,f.observed_tick=f.begin_tick-80);
    ATTACK("window_overlap",true,f=generate(50000,0,300,prior.end_tick-1,7));

    ATTACK("short_window",true,f.end_tick--);
    ATTACK("reversed_clock",true,f.end_tick=f.begin_tick-1);
    ATTACK("too_many_edges",true,while(f.ct.n<CAP_EDGES) put(&f.ct,0,true));
    ATTACK("negative_cosine",true,f=generate(50000,0,450,80000000,7));
    ATTACK("below_min_lag",false,f=generate(50000,0,25,80000000,7));
    ATTACK("outside_window",true,f.ct.value[1]=(uint32_t)f.end_tick);
    f=base;f.observed_tick=f.begin_tick+2000*80;
    compare("at_age_limit",&f,h,true,true);
    f=base;f.hz=0;
    assert(!sample(&h,&f,&phi) && isnan(phi));
    puts("stream\tR8_phi_n\tfenced_phi_n\tR8_at_least_4\tfenced_at_least_4");
    const char *const names[]={"clean","replayed_logs","lone_per_window","only_three","unfenced","missing","forged_ticks"};
    for (unsigned i=0;i<sizeof names/sizeof names[0];i++){
        unsigned a=half_cycle(i,false),b=half_cycle(i,true);
        assert(a==(i==LESS ? 3u : i==MISSING ? 0u : 4u));
        assert(b==(i==LESS ? 3u : (i==VALID||i==RESTAMPED) ? 4u : 0u));
        printf("%s\t%u\t%u\t%u\t%u\n",names[i],a,b,a>=4,b>=4);
    }
    return 0;
}
