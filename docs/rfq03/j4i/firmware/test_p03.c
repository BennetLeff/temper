#include "p03.h"
#define main owner_tests_main
#include "test_n21_binding.c"
#undef main

static struct {
    bool held, busy, realtime, stale, early, drop, withdraw, false_return;
    unsigned step, bad_step, returned, poll_us, invalidate_count;
    uint16_t mutation;
    uint8_t reg[8];
    ctrl_exp_keeper_t keeper;
} bus;
static j11_p03_t adapter;

static bool claim(void *ctx)
{
    assert(ctx == &bus && !bus.held);
    bus.step = 0;
    if (bus.busy) return false;
    bus.held = true;
    return true;
}
static void release(void *ctx)
{
    assert(ctx == &bus && bus.held);
    bus.held = false;
}
static void error(void *ctx)
{
    assert(ctx == &bus && !bus.held);
    bus.invalidate_count++;
    ctrl_exp_keeper_error(&bus.keeper);
}
static size_t transfer(void *ctx,uint8_t addr,uint8_t reg,uint8_t rx[2],uint32_t left)
{
    const uint8_t expected[] = {6,4,0,4,6};
    assert(ctx == &bus && bus.held && addr == 0x20);
    assert(bus.step < 5 && reg == expected[bus.step]);
    assert(left == 900 - bus.step * bus.poll_us);
    bus.step++;
    if (bus.withdraw && F.gate && bus.step == 4) {
        /* After the INPUT pair and before P03 is returned to the caller. */
        bus.reg[0] &= ~8;
        F.bias_ok = false;
        F.bias_stuck_high = bus.false_return;
    }
    if (bus.early && !F.gate) F.bias_stuck_high=true;
    if (bus.drop && F.gate) F.bias_ok=false;
    F.now += bus.poll_us;
    if (bus.realtime && F.now % 625 == 0) n21_acquire_step(&B);
    rx[0] = bus.reg[reg];
    rx[1] = bus.reg[reg+1];
    if (bus.step != bus.bad_step) return 2;
    rx[0] ^= bus.mutation;
    rx[1] ^= bus.mutation >> 8;
    if (bus.stale) F.now -= bus.poll_us;
    return bus.returned;
}
static void reset_bus(void)
{
    power_service_bootstrap();
    fake_reset(true);
    memset(&bus,0,sizeof bus);
    ctrl_exp_keeper_init(&bus.keeper,true);
    ctrl_i2c_write_t w[6];
    size_t n = ctrl_exp_init_writes(true,w);
    for (size_t i=0; i<n; i++) bus.reg[w[i].reg] = w[i].value;
    assert(bus.reg[6] == 0xff && bus.reg[7] == 0xdf);
    bus.poll_us = 125;
    bus.returned = 2;
    adapter = (j11_p03_t){.ctx=&bus,.now_us=f_now,.try_claim=claim,.release=release,
                          .read_pair=transfer,.invalidate=error};
}
static unsigned rejects;
static void reject(void)
{
    bool high = true;
    uint64_t sample = 777;
    assert(!j11_p03_read(&adapter,&high,&sample));
    assert(!bus.held && sample==777 && high);
    assert(bus.invalidate_count == !bus.busy);
    assert(bus.keeper.errors == bus.invalidate_count);
    rejects++;
}
static void isolated(void)
{
    reset_bus();
    for (unsigned raw=0;raw<65536;raw++) {
        bool high = false;
        uint64_t sampled = 0;
        bus.reg[0] = raw;
        bus.reg[1] = raw >> 8;
        bus.reg[6] = ctrl_exp_config0(raw & 1);
        uint64_t start = F.now;
        assert(j11_p03_read(&adapter,&high,&sampled));
        assert(high == !!(raw & 8) && !bus.held && bus.step == 5);
        assert(sampled == start+250 && F.now-start == 625);
    }
    for (unsigned k=1;k<=5;k++) {
        for (unsigned short_len=0;short_len<2;short_len++) {
            reset_bus(); bus.bad_step=k; bus.returned=short_len; reject();
            assert(bus.step==k);
        }
        reset_bus(); bus.bad_step=k; bus.stale=true; reject();
        if (k!=3) {
            for (unsigned bit=0;bit<16;bit++) {
                reset_bus(); bus.bad_step=k; bus.mutation=1u<<bit; reject();
            }
        }
    }
    reset_bus(); bus.busy=true; reject();
    reset_bus(); bus.reg[7]=0xff; reject(); /* expander reset */
    reset_bus(); bus.reg[4]=8; reject();
    reset_bus(); bus.reg[6]&=~8; reject();
    reset_bus(); adapter.last_input_us=F.now+250; reject();
    reset_bus(); bus.poll_us=181; reject();
    reset_bus(); bus.poll_us=180;
    bool high = true;
    uint64_t sample = 0;
    assert(j11_p03_read(&adapter,&high,&sample) && !high);
    printf("All 65536 U8 inputs decoded. %u adverse polls rejected. 900 us accepted, 905 us rejected.\n",rejects);
}
static void pending(void)
{
    reset_bus();
    bus.realtime=true;
    n21_config_t c=commissioned_cfg();
    c.require_j11=true;
    n21_hw_ops_t o=ops();
    o.ctx=&adapter;
    o.read_j11_armed=j11_p03_read;
    power_binding_t pb;
    assert(n21_binding_init(&B,&c,&o,&pb)==N21_INIT_BIND);
    assert(n21_set_aux_allowance(&B,G_aux) && power_service_bind(&pb));
    run_ms(100);
    assert(test_pwm_generation() && F.pads_live && !F.gate);
    power_set_level(50);
    for (unsigned n=0;n<50 && !B.j11_seen_low;n++) run_ms(1);
    assert(B.j11_pending && B.j11_seen_low && inhibited());
}
#ifdef J4I_LINK
int p03_unit_tests(void)
#else
int main(void)
#endif
{
    setbuf(stdout,NULL);
    isolated();
    pending();
    bus.reg[0] |= 8;
    bus.early=true;
    run_ms(20);
    assert(inhibited() && !F.gate_on_calls && B.fault==N21_FAULT_HW);
    pending();
    bus.reg[0] |= 8;
    bus.drop=true;
    run_ms(20);
    assert(inhibited() && F.gate_on_calls==1 && B.fault==N21_FAULT_HW);
    puts("J4.1 early and lost during the respective P03 reads refused.");
    pending();
    bus.reg[0] |= 8;
    F.bias_rise_us=2001;
    run_ms(20);
    assert(inhibited() && F.gate_on_calls==1 && B.fault==N21_FAULT_HW);
    puts("J4.1 late by 1 us refused before post-gate U8 read.");
    pending();
    bus.reg[0] |= 8;
    bus.withdraw=true;
    run_ms(10);
    assert(inhibited() && F.gate_on_calls==1 && B.fault==N21_FAULT_HW);
    puts("Post-gate P03 withdrawal on transfer 4 with J4.1 low refused.");
    pending();
    bus.reg[0] |= 8;
    bus.withdraw=bus.false_return=true;
    /* Negative control. Independent false J4.1 hides the withdrawal until
     * a later P03 observation. Software cannot revoke that first release. */
    run_ms(10);
    assert(running() && !(bus.reg[0]&8) && F.bias_stuck_high && !F.bias_ok);
    run_ms(10);
    assert(inhibited() && B.fault==N21_FAULT_HW);
    puts("Counterexample: transfer 4 withdrawal plus false J4.1 admitted PWM until next poll.");
    pending();
    bus.reg[0] |= 8;
    run_ms(30);
    assert(running() && B.gate_rises==1 && test_pwm_generation());
    bus.reg[0] &= ~8;
    run_ms(20);
    assert(inhibited() && B.fault==N21_FAULT_HW);
    for (unsigned k=1;k<=5;k++) {
        pending();
        bus.reg[0] |= 8;
        bus.bad_step=k;
        bus.returned=0;
        run_ms(20);
        assert(inhibited() && !F.gate_on_calls && B.fault==N21_FAULT_HW);
    }
    pending();
    bus.reg[0] |= 8;
    bus.bad_step=4;
    bus.mutation=8;
    run_ms(20);
    assert(inhibited() && !F.gate_on_calls && B.fault==N21_FAULT_HW);
    assert(!c39_gate_rise_with_pads_live && !c39_pads_released_early);
    puts("Binding with U8 adapter started once and inhibited on ARMED loss. All five read failures and post-input inversion blocked startup.");
    return 0;
}
