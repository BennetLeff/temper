// Offline test. Link controller_board.c and extract only the two safety functions.
#include "controller_board.h"
#include <assert.h>
#include <stdio.h>

static ctrl_exp_cache_t snapshot;
static uint64_t now;

bool ctrl_board_expander(ctrl_exp_cache_t *out) {
    *out = snapshot;
    return out->valid;
}

static int64_t esp_timer_get_time(void) { return (int64_t)now; }

#include "accessor.inc"

static int level;
static void gpio_set_level(int gpio, int value) {
    assert(gpio == 18);
    assert(value == !level);
    level = value;
}

// Use the GPIO branch of watchdog_hardware_feed with the real pin mapping.
typedef int gpio_num_t;
#define ESP_PLATFORM 1
#include "feed.inc"
#undef ESP_PLATFORM

static void check(unsigned age, bool valid, bool high, bool expected) {
    snapshot.valid = valid;
    snapshot.raw = high ? CTRL_EXP_BIT(CTRL_EXP_SUP_RUN_OK_RB) : 0;
    snapshot.t_us = 8000000;
    now = snapshot.t_us + age;
    bool ok = safety_sup_run_ok();
    assert(ok == expected);
    printf("%u\t%d\t%d\t%d\t%d\n", age, valid, high,
           ctrl_exp_fresh(&snapshot, now, CTRL_EXP_MAX_AGE_US), ok);
}

int main(void) {
    _Static_assert(CTRL_EXP_SUP_RUN_OK_RB == 12 && CTRL_GPIO_IL_WDI == 18, "pin map");
    _Static_assert(CTRL_EXP_MAX_AGE_US == 50000u, "age limit");
    puts("age_us\tvalid\tcached_P14\tfresh\tsafety_sup_run_ok");
    check(0, true, true, true);
    check(50000, true, true, true);
    check(50001, true, true, false);
    check(900000, true, true, false);
    check(2500000, true, true, false);
    check(0, true, false, false);
    check(0, false, true, false);
    puts("feed_number\tWDI_level");
    for (int i = 1; i <= 6; ++i) {
        watchdog_hardware_feed();
        assert(level == i % 2);
        printf("%d\t%d\n", i, level);
    }
    return 0;
}
