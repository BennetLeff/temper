/* Two box fans: speed from the coil current and the two sensors, full on anything unknown, and a stop seen at every speed. */
#include "../components/control/box_fans.h"
#include "../components/control/thermal_mgmt.h"
#include "../components/control/bench_cooker.h"
#include <assert.h>
#include <math.h>
#include <stdio.h>

static float settle(float a, float sink, float coil)
{
    box_fans_t f;
    box_fans_init(&f);
    assert(f.speed == 1.0f); /* full at power-up */
    float s = 1.0f;
    for (int i = 0; i < 1000; i++) s = box_fans_step(&f, a, 0, sink, coil, COOK_COIL_TRIP_C, false, 0.1f);
    return s;
}

int main(void)
{
    assert(fabsf(settle(0, 25, 25) - 0.35f) < 1e-4f);
    assert(fabsf(settle(28, 50, 60) - 0.95f) < 1e-4f);
    assert(settle(20, 50, 60) > settle(10, 50, 60));
    assert(settle(28, 65, 60) == 1.0f && settle(0, 65, 25) == 1.0f);   /* a hot heatsink, heating or not */
    assert(settle(28, 50, COOK_COIL_TRIP_C - 15) == 1.0f);
    assert(settle(33, 50, 60) > 0.95f && settle(60, 50, 60) == 1.0f);
    assert(BOX_FAN_SINK_HI_C + 10 <= COOK_SINK_TRIP_C);                 /* full well before heating stops */

    /* Any unknown: at once, from the slowest. */
    float bad[][4] = {{NAN, 25, 25, 0}, {0, NAN, 25, 0}, {0, 25, NAN, 0}, {0, 25, 25, 1}, {-1, 25, 25, 0}, {INFINITY, 25, 25, 0}};
    for (unsigned i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        box_fans_t f = {.speed = 0.35f};
        assert(box_fans_step(&f, bad[i][0], 0, bad[i][1], bad[i][2], COOK_COIL_TRIP_C, bad[i][3] != 0, 0.1f) == 1.0f);
    }
    /* Up at once, down at 2 % a second, and a bad time step never slows it. */
    box_fans_t f = {.speed = 0.35f};
    assert(box_fans_step(&f, 28, 0, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) >= 0.95f);
    assert(fabsf(box_fans_step(&f, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 1.0f) - 0.93f) < 1e-4f);
    float was = f.speed;
    assert(box_fans_step(&f, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, NAN) == was && box_fans_step(&f, 0, 0, 40, 40, COOK_COIL_TRIP_C, false, 100.0f) == was);

    /* A pan that takes the full wall current at a small coil current still heats the board's bus side. */
    box_fans_t w = {.speed = 0.35f};
    assert(fabsf(box_fans_step(&w, 20, 15, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) - 0.95f) < 1e-4f);
    w.speed = 0.35f;
    assert(box_fans_step(&w, 20, NAN, 40, 40, COOK_COIL_TRIP_C, false, 0.1f) == 1.0f);

    /* The stop check comes once a second also while the speed is being raised on every tick. */
    uint32_t ticks = 0;
    unsigned checks = 0;
    for (int i = 0; i < 1000; i++) {
        bool due = false;
        assert(box_fans_service(&ticks, 10, true, &due));
        checks += due;
    }
    assert(checks == 100);
    for (int i = 1; i <= 20; i++) {
        bool due = false;
        assert(box_fans_service(&ticks, 10, false, &due) == (i % 10 == 0) && due == (i % 10 == 0));
    }

    assert(box_fans_drive(1.0f) == 255 && box_fans_drive(NAN) == 255 && box_fans_drive(0.0f) == 90 && box_fans_drive(0.85f) == 217);

    /* A stop is seen at every speed; a fan at its ordered speed, 20 % slow, is not one. */
    for (float s = 0.35f; s <= 1.0f; s += 0.05f) {
        uint16_t at = (uint16_t)(7864320.0f / (0.8f * s * BOX_FAN_RPM)), slow = (uint16_t)(7864320.0f / (0.5f * s * BOX_FAN_RPM));
        assert(box_fans_count_ok(at, s) && !box_fans_count_ok(slow, s) && !box_fans_count_ok(0x1FFF, s) && !box_fans_count_ok(0, s));
        assert(box_fans_min_rpm(s) >= BLOWER_STALL_RPM);
    }
    /* The left fan's detector takes the same moving limit. */
    blower_stall_t st;
    blower_stall_init(&st);
    st.min_rpm = box_fans_min_rpm(1.0f);
    assert(blower_stall_update(&st, true, 5000, 0, 40, 40) == 100 && blower_stall_update(&st, true, 5000, BLOWER_STALL_TIME_MS + 1, 40, 40) < 100 && st.stalled);
    st.min_rpm = box_fans_min_rpm(0.35f);
    assert(blower_stall_update(&st, true, 3600, BLOWER_STALL_TIME_MS + 2, 40, 40) == 100 && !st.stalled);
    st.min_rpm = 0; /* unset: the fixed limit still holds */
    assert(blower_stall_update(&st, true, BLOWER_STALL_RPM - 1, 10000, 40, 40) == 100 && blower_stall_update(&st, true, BLOWER_STALL_RPM - 1, 20000, 40, 40) < 100);
    printf("box fans: ok\n");
    return 0;
}
