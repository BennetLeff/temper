/* off_check.h: either signal alone, how long, what counts neither way. */
#include "off_check.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>
static int halves(float wall, float lo, float hi)
{
    off_check_t o = {0};
    for (int n = 1; n <= 1000; n++) if (off_check_half(&o, true, wall, lo, hi)) return n;
    return 0;
}
int main(void)
{
    const int due = OFF_SETTLE_HALVES + OFF_FAULT_HALVES;
    assert(due == 17);                                        /* 142 ms */
    assert(halves(0.24f, 160, 170) == 0);                     /* off */
    assert(halves(3.01f, 160, 170) == due && halves(NAN, 90, 170) == due); /* each alone */
    assert(halves(2.99f, 103, 170) == 0);
    assert(halves(NAN, NAN, NAN) == 0 && halves(NAN, 0, 59) == 0 && halves(NAN, 0, 61) == due);
    /* The first five halves after the switch-off never count. */
    off_check_t o = {0};
    for (int k = 0; k < 200; k++) {
        for (int n = 0; n < 5; n++) assert(!off_check_half(&o, true, 15, 5, 170));
        assert(!off_check_half(&o, false, 15, 5, 170));
    }
    /* Heating is never judged; short off spells add up; one quiet half clears. */
    o = (off_check_t){0};
    for (int n = 0; n < 1000; n++) assert(!off_check_half(&o, false, 15, 5, 170));
    int seen = 0;
    for (int k = 1; !seen && k < 50; k++) {
        for (int n = 0; n < 8; n++) if (off_check_half(&o, true, 15, 5, 170)) seen = k;
        for (int n = 0; n < 5; n++) assert(!off_check_half(&o, false, 15, 5, 170));
    }
    assert(seen == 4);
    o = (off_check_t){0};
    for (int k = 0; k < 50; k++) {
        for (int n = 0; n < 16; n++) assert(!off_check_half(&o, true, 15, 5, 170));
        assert(!off_check_half(&o, true, 0.3f, 165, 170));
        o.off = 0;
    }
    /* A half without a reading keeps the count. */
    o = (off_check_t){0};
    for (int n = 0; n < 16; n++) assert(!off_check_half(&o, true, NAN, 5, 170));
    assert(!off_check_half(&o, true, NAN, NAN, NAN) && off_check_half(&o, true, NAN, 5, 170));
    o = (off_check_t){0};
    for (int n = 0; n < 16; n++) assert(!off_check_half(&o, true, 15, NAN, NAN));
    assert(!off_check_half(&o, true, NAN, NAN, 170) && off_check_half(&o, true, 15, NAN, NAN));
    o = (off_check_t){0};
    for (int n = 0; n < 16; n++) assert(!off_check_half(&o, true, NAN, 5, 170));
    assert(!off_check_half(&o, true, NAN, NAN, 170) && off_check_half(&o, true, NAN, 5, 170));
    puts("off_check: ok");
    return 0;
}
