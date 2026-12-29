/* relay24.c alone, input by input: here one guard cannot hide behind another, as on the binding (test_board_r2.c). */
#include "relay24.h"
#include <assert.h>
#include <stdio.h>
static relay24_t R;
static relay24_in_t I;
static uint64_t T;
static void fresh(void) { R = (relay24_t){0}; I = (relay24_in_t){.mains = true, .checks = true, .bus_fault = true}; T = 1000000; }
static bool step(void) { T += 10000; I.now_us = T; return relay24_step(&R, &I); }
static bool closes_within(int ms) { for (; ms > 0; ms -= 10) if (step()) return true; return false; }
static void on(void) { fresh(); assert(closes_within(4000)); I.bus_fault = false; I.bus_seen = true; for (int k = 0; k < 24; k++) assert(step() && R.state == RELAY24_RISE); assert(step() && R.state == RELAY24_ON); } /* 250 ms: K1 */
int main(void)
{
    fresh(); I.mains = false; assert(!closes_within(60000));
    I.mains = true; assert(!closes_within(3200) && closes_within(200));               /* the wait counts from the mains */
    fresh(); assert(!closes_within(3000)); I.mains = false; step(); I.mains = true; assert(!closes_within(3200) && closes_within(200));
    fresh(); I.checks = false; assert(!closes_within(60000)); I.checks = true; assert(!closes_within(150) && closes_within(100));
    for (int k = 0; k < 2; k++) {                                                     /* either sign alone is a sign */
        fresh();
        if (k) I.bus_seen = true; else I.bus_fault = false;
        assert(!closes_within(5900) && R.why == RELAY24_FINE);
        assert(!closes_within(300) && R.why == RELAY24_WELDED);
        I = (relay24_in_t){.mains = true, .checks = true, .bus_fault = true};
        assert(!closes_within(3600000) && R.why == RELAY24_WELDED);
    }
    fresh(); I.bus_fault = false; assert(!closes_within(4500)); I.bus_fault = true; assert(!closes_within(150) && closes_within(100)); /* it fell late */
    fresh(); assert(closes_within(4000)); I.mains = false;                            /* mains lost while closing: nobody's fault */
    for (int k = 0; k < 29; k++) assert(step());
    step(); step(); assert(!step() && R.why == RELAY24_FINE && R.retry_us == 0 && R.state == RELAY24_WAIT);
    fresh(); assert(closes_within(4000)); I.mains = false; step(); I.mains = true; assert(step());
    on(); I.mains = I.checks = false; I.bus_fault = true; I.bus_seen = false;         /* closed stays closed */
    for (int k = 0; k < 100000; k++) assert(step());
    for (int k = 0; k < 2; k++) {                                                     /* and once opened for a stuck stage, open */
        on(); I.stuck = true;
        for (int n = 0; n < 15; n++) assert(step());
        if (k) { I.still_on = true; assert(!step()); }
        else { for (int n = 0; n < 14; n++) assert(step()); step(); assert(!step()); }
        I = (relay24_in_t){.mains = true, .checks = true, .bus_fault = true};
        assert(!closes_within(3600000) && R.state == RELAY24_OFF && R.closings == 1);
    }
    /* The mains blink while the 24 V rises, BUS_FAULT low: the supply may start over, so its 1.55 s count again, then K1's 250 ms. */
    fresh(); assert(closes_within(4000)); I.bus_fault = false; I.bus_seen = true;
    for (int k = 0; k < 10; k++) step();
    I.mains = false; step(); I.mains = true;
    for (int k = 0; k < 179; k++) assert(step() && R.state == RELAY24_RISE);
    assert(step() && R.state == RELAY24_ON);
    /* An image that cannot heat tries every 10 s; the cook image less and less often. */
    for (int k = 0; k < 2; k++) {
        fresh(); I.bench = k;
        assert(!closes_within(3000) && closes_within(400));
        unsigned was = R.closings;
        for (int n = 0; n < 60000; n++) step();
        assert(k ? R.closings - was >= 13 : R.closings - was <= 6);
    }
    fresh(); I.stuck = true; assert(!closes_within(60000));                           /* before it ever closed */
    fresh(); I.still_on = true; assert(!closes_within(60000));
    puts("relay24: passed");
    return 0;
}
