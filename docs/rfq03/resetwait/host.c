// Host-only binding, native reset pulse and scheduler adapter, fake GPIO.
#define main earlier_binding_tests
#include "test_n21_binding.c"
#undef main
#include "controller_board.h"

static uint64_t start_us;
static unsigned phase, low_us, high_us, changes, polls, waits;
static ctrl_exp_cache_t cache;
static enum scenario { NORMAL, HIDDEN, AFTER_READ, DURING, REPOWER, CLOCK_LOSS,
    BUS, NO_SAMPLE, SHORT, HOLD, UNCONFIRMED, INHIBIT, RATE } scenario;

static int gpio_get_level(int pin)
{
    if (pin == N21_GPIO_BUS_FAULT_RB) return F.bus_fault;
    assert(pin == N21_GPIO_PERMIT_RB);
    return permit_rb();
}
static int gpio_set_level(int pin, int value)
{
    assert(pin == N21_GPIO_IL_RESET_N && !F.gate && !F.pads_live && !permit_rb());
    assert(changes < 2 && value == (int)changes);
    changes++;
    if (value) high_us = (unsigned)(F.now - start_us);
    else low_us = (unsigned)(F.now - start_us);
    return 0;
}
static void esp_rom_delay_us(unsigned us) { F.now += us; }
static int64_t esp_timer_get_time(void) { return (int64_t)F.now; }
static bool fake_cache(ctrl_exp_cache_t *out)
{
    *out = cache;
    polls++;
    return cache.valid;
}
static void elapsed(unsigned us)
{
    waits++;
    if (scenario == SHORT) us = 1099;
    if (scenario == HIDDEN) {
        F.now = start_us + 400;
        F.bus_fault = true;
        F.now += 200;
        F.bus_fault = false;
    }
    if (scenario != NO_SAMPLE) {
        for (unsigned i=625; i<=us; i+=625) {
            F.now = start_us + i;
            n21_acquire_step(&B);
        }
    }
    F.now = start_us + us;
    if (scenario == BUS) F.bus_fault = true;
}
static void vTaskDelay(unsigned ticks) { elapsed(ticks * 1000u - phase); }
static void exact(void *ctx, uint32_t us) { (void)ctx; elapsed(us); }
#define pdMS_TO_TICKS(ms) (ms) /* pinned 1000 Hz configuration */
#define ESP_OK 0
#define ctrl_board_expander fake_cache
#include "hardware.inc"
#undef ctrl_board_expander

static void attempt(const char *name, enum scenario s, unsigned tick_phase, bool sent)
{
    scenario = s;
    phase = tick_phase;
    fake_reset(true);
    F.permit = false;
    n21_hw_ops_t o = ops();
    o.read_status = hw_read_status;
    o.interlock_reset_pulse = hw_interlock_reset_pulse;
    o.delay_us = phase == 1000 ? exact : hw_delay_us;
    n21_config_t c = commissioned_cfg();
    c.mode = s == INHIBIT ? N21_MODE_INHIBITED : N21_MODE_BENCH;
    assert(n21_binding_init(&B,&c,&o,NULL) == (s==INHIBIT ? N21_INIT_INHIBITED : N21_INIT_BENCH));
    F.now += 625;
    n21_acquire_step(&B);
    start_us = F.now;
    cache = (ctrl_exp_cache_t){0};
    ctrl_exp_record_poll(&cache,true,0x1104,start_us-2000);
    low_us = high_us = changes = polls = waits = 0;
    if (s==RATE) {B.have_reset=true;B.last_reset_us=F.now-999999;}
    if (s==HOLD) F.bus_fault=true;
    bool result=n21_request_interlock_reset(&B,s!=UNCONFIRMED);
    assert(result == sent && changes == (sent ? 2u : 0u) && waits<=1);
    if (sent) {
        assert(high_us-low_us==20 && B.last_reset_us==start_us+low_us);
        assert(polls == (VARIANT==0 ? 1u : 2u));
    }
    assert(!F.gate && !F.pads_live && !F.outputs_on && !F.gate_on_calls && !permit_rb());
    if (name == NULL) return;
    printf("%s\t%u\t%u\t%u\t%u\t%u\n",name,waits,polls,changes,low_us,high_us);
}
int main(void)
{
    if (VARIANT!=0) {
        unsigned below=0;
        for (unsigned i=0; i<1000; ++i) {
            attempt(NULL,NORMAL,i,true);
            assert(low_us==(VARIANT==1 ? 2000u : 3000u)-i);
            if (low_us<1036) ++below;
        }
        assert(below==(VARIANT==1 ? 35u : 0u));
        fprintf(stderr,"variant %d, %u/1000 modeled scheduler phases earlier than 1036 us\n",VARIANT,below);
    }
    if (VARIANT==0) attempt("original", NORMAL, 999, true);
    if (VARIANT==1) {
        attempt("old_exact",NORMAL,1000,true);
        attempt("old_phase999",NORMAL,999,true);
        attempt("old_phase0",NORMAL,0,true);
        attempt("old_1035",NORMAL,965,true);
        attempt("old_1036",NORMAL,964,true);
    }
    if (VARIANT==2) {
        attempt("fresh_exact",NORMAL,1000,true);
        attempt("fresh_phase999",NORMAL,999,true);
        attempt("fresh_phase0",NORMAL,0,true);
        attempt("hidden",HIDDEN,1000,true);
        attempt("after_read",AFTER_READ,1000,true);
        attempt("during",DURING,1000,true);
        attempt("power",REPOWER,1000,true);
        attempt("clock",CLOCK_LOSS,1000,true);
        attempt("final_fault",BUS,999,false);
        attempt("stale_adc",NO_SAMPLE,999,false);
        attempt("short_wait",SHORT,1000,false);
        attempt("initial_fault",HOLD,999,false);
        attempt("unconfirmed",UNCONFIRMED,999,false);
        attempt("inhibited",INHIBIT,999,false);
        attempt("too_soon",RATE,999,false);
    }
    return 0;
}
