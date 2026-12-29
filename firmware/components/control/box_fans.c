#include "box_fans.h"
#include <math.h>

static float ramp(float x, float lo, float hi) { return x <= lo ? 0.0f : x >= hi ? 1.0f : (x - lo) / (hi - lo); }

void box_fans_init(box_fans_t *f) { *f = (box_fans_t){.speed = 1.0f, .order = BOX_FAN_LEAST, .judged = BOX_FAN_LEAST}; }

void box_fans_pan(box_fans_t *f, float pan_c, float glass_c)
{
    const float hot = fmaxf(pan_c, glass_c); /* NaN only if both are */
    f->pan = BOX_FAN_PAN_MOST * (isfinite(hot) ? ramp(hot, BOX_FAN_PAN_LO_C, BOX_FAN_PAN_HI_C) : 1.0f);
}

float box_fans_step(box_fans_t *f, float tank_a, float wall_a, float sink_c, float coil_c, float coil_stop_c, bool fault, float dt_s)
{
    float want = 1.0f;
    if (!fault && isfinite(tank_a) && tank_a >= 0.0f && isfinite(wall_a) && wall_a >= 0.0f && isfinite(sink_c) && isfinite(coil_c) && isfinite(coil_stop_c)) {
        float share = fmaxf(tank_a / 28.0f, wall_a / BOX_FAN_WALL_FULL_A);
        want = BOX_FAN_AIR * (BOX_FAN_MIN + (BOX_FAN_AT_28A - BOX_FAN_MIN) * fminf(1.0f, share * share + f->pan));
        float full = coil_stop_c - BOX_FAN_COIL_BELOW_C;
        float hot = fmaxf(ramp(sink_c, BOX_FAN_SINK_LO_C, BOX_FAN_SINK_HI_C), ramp(coil_c, full - 20.0f, full));
        want = fminf(1.0f, want + (1.0f - want) * hot);
    }
    bool dt_ok = dt_s > 0.0f && dt_s < 5.0f;
    if (!(want < f->speed)) f->speed = want;
    else {
        const float told = fminf(f->speed, fmaxf(f->order, BOX_FAN_LEAST)); /* a speed the fans were never told needs no gentle way down */
        f->speed = fmaxf(want, told - (dt_ok ? (told > BOX_FAN_CALM ? BOX_FAN_FALL_PER_S : BOX_FAN_FALL_CALM) * dt_s : 0.0f));
    }
    f->judged = fminf(f->speed, f->judged + BOX_FAN_SPIN_PER_S * (dt_ok ? dt_s : 0.1f));
    return f->speed;
}

float box_fans_order(box_fans_t *f, float dt_s)
{
    float o = fmaxf(f->order, BOX_FAN_LEAST);
    o += BOX_FAN_CLIMB / o * (dt_s > 0.0f && dt_s < 5.0f ? dt_s : 0.1f);
    f->order = fminf(o, f->speed);
    return f->order;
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
    return (uint8_t)ceilf((fmaxf(speed, BOX_FAN_LEAST) * BOX_FAN_RPM - BOX_FAN_RPM_0) / (BOX_FAN_RPM - BOX_FAN_RPM_0) * 255.0f);
}

float box_fans_min_rpm(float speed)
{
    if (!isfinite(speed) || speed > 1.0f) speed = 1.0f;
    return BOX_FAN_STOPPED * BOX_FAN_RPM * fmaxf(speed, BOX_FAN_LEAST);
}

bool box_fans_rpm_ok(float rpm, float speed) { return rpm >= box_fans_min_rpm(speed) && rpm <= BOX_FAN_RPM_MOST; }

static float count_rpm(uint16_t count) { return count > 0u ? 7864320.0f / (float)count : 0.0f; }
bool box_fans_count_ok(uint16_t count, float speed) { return box_fans_rpm_ok(count_rpm(count), speed); }

bool box_fans_rpm_well(float rpm, float speed) { return rpm >= box_fans_min_rpm(speed) / BOX_FAN_STOPPED * BOX_FAN_SLOW && rpm <= BOX_FAN_RPM_MOST; }
bool box_fans_count_well(uint16_t count, float speed) { return box_fans_rpm_well(count_rpm(count), speed); }

void box_fan_note(box_fan_watch_t *w, bool turning, int64_t now_ms)
{
    if (turning) atomic_store(&w->good_ms, now_ms > 0 ? now_ms : 1);
}

static bool within(const box_fan_watch_t *w, int64_t now_ms, int64_t most)
{
    int64_t good = atomic_load(&w->good_ms);
    return good > 0 && now_ms - good <= most;
}

bool box_fan_turning(const box_fan_watch_t *w, int64_t now_ms) { return within(w, now_ms, BOX_FAN_LOST_MS); }
bool box_fan_may_start(const box_fan_watch_t *w, int64_t now_ms) { return within(w, now_ms, BOX_FAN_START_MS); }

bool box_fans_slow(box_fans_slow_t *s, const box_fan_watch_t *left_well, const box_fan_watch_t *right_well, int64_t now_ms)
{
    const bool held = s->slow_ms > 0 && now_ms - s->slow_ms < BOX_FAN_WELL_MS;
    const int64_t most = held ? BOX_FAN_AGAIN_MS : BOX_FAN_SLOW_MS;
    if (within(left_well, now_ms, most) && within(right_well, now_ms, most)) return held;
    s->slow_ms = now_ms > 0 ? now_ms : 1;
    return true;
}
