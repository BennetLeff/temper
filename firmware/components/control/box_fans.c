#include "box_fans.h"
#include <math.h>

static float ramp(float x, float lo, float hi) { return x <= lo ? 0.0f : x >= hi ? 1.0f : (x - lo) / (hi - lo); }

void box_fans_init(box_fans_t *f) { f->speed = 1.0f; }

float box_fans_step(box_fans_t *f, float tank_a, float wall_a, float sink_c, float coil_c, float coil_stop_c, bool fault, float dt_s)
{
    float want = 1.0f;
    if (!fault && isfinite(tank_a) && tank_a >= 0.0f && isfinite(wall_a) && wall_a >= 0.0f && isfinite(sink_c) && isfinite(coil_c) && isfinite(coil_stop_c)) {
        float share = fmaxf(tank_a / 28.0f, wall_a / BOX_FAN_WALL_FULL_A);
        want = BOX_FAN_MIN + (BOX_FAN_AT_28A - BOX_FAN_MIN) * share * share;
        float full = coil_stop_c - BOX_FAN_COIL_BELOW_C;
        float hot = fmaxf(ramp(sink_c, BOX_FAN_SINK_LO_C, BOX_FAN_SINK_HI_C), ramp(coil_c, full - 20.0f, full));
        want = fminf(1.0f, want + (1.0f - want) * hot);
    }
    if (!(want < f->speed)) f->speed = want;
    else f->speed = fmaxf(want, f->speed - (dt_s > 0.0f && dt_s < 5.0f ? BOX_FAN_FALL_PER_S * dt_s : 0.0f));
    return f->speed;
}

bool box_fans_service(uint32_t *ticks, uint32_t period, bool changed, bool *due)
{
    *due = ++*ticks >= period;
    if (*due) *ticks = 0u;
    return *due || changed;
}

uint8_t box_fans_drive(float speed)
{
    if (!isfinite(speed) || speed >= 1.0f) return 255u;
    return (uint8_t)ceilf(fmaxf(speed, BOX_FAN_MIN) * 255.0f);
}

float box_fans_min_rpm(float speed)
{
    if (!isfinite(speed) || speed > 1.0f) speed = 1.0f;
    return BOX_FAN_STOPPED * BOX_FAN_RPM * fmaxf(speed, BOX_FAN_MIN);
}

bool box_fans_count_ok(uint16_t count, float speed) { return count > 0u && 7864320.0f / (float)count >= box_fans_min_rpm(speed); }
