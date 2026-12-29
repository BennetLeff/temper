#include "power_watch.h"
#include <math.h>
#include <stddef.h>

static bool bus_fault_real(const n21_telemetry_t *t, bool pin) { return pin && relay24_bus_fault_counts(t->k2); }

bool power_watch_bus_tripped(const n21_telemetry_t *t, bool bus_fault_pin, bool permit_pin)
{
    if (t == NULL) return platform_power_bus_trip(false, false, false, false);
    return platform_power_bus_trip(true, bus_fault_real(t, bus_fault_pin), permit_pin, t->pads_live && t->gate_on);
}

void power_watch_seen(platform_fault_seen_t *s, const n21_telemetry_t *t, bool bus_fault_pin)
{
    s->bus_fault = true; /* unknown: name no plug */
    if (t == NULL) return;
    s->bus_fault = bus_fault_real(t, bus_fault_pin);
    s->binding_fault = t->fault != N21_FAULT_NONE;
    s->k1_open = t->fault == N21_FAULT_K1_OPEN;
    s->line = t->line_loss == N21_LINE_LOST ? PLATFORM_LINE_LOST : t->line_loss == N21_LINE_LOW ? PLATFORM_LINE_LOW : PLATFORM_LINE_OK;
}

const char *power_watch_24v_step(power_watch_24v_t *w, const n21_telemetry_t *t, bool bus_fault_pin, uint32_t now_ms)
{
    /* A reading that is missing says nothing: only one that is there and is nothing does. */
    const bool gone = t != NULL && t->k2 == RELAY24_ON && bus_fault_pin && isfinite(t->vbus_mv) && t->vbus_mv < N21_VBUS_INVALID_MV;
    if (!gone || !w->on || w->mains != t->zc_locked) {
        w->on = gone;
        w->mains = gone && t->zc_locked;
        w->since_ms = now_ms;
        return NULL;
    }
    if ((uint32_t)(now_ms - w->since_ms) < POWER_WATCH_HOLD_MS) return NULL;
    return w->mains ? POWER_WATCH_24V_LOST : POWER_WATCH_NO_MAINS;
}

const char *power_watch_k2_word(const n21_telemetry_t *t, const n21_status_rb_t *s, bool wall_seen, const char *trip_word)
{
    /* The 24 V is off, or not proven yet: BUS_FAULT and the bus reading say nothing. */
    if (!s->rail_ok) return "3.3 V OUT OF RANGE";
    if (s->trip_input) return trip_word;
    if (!s->sup_run_ok) return "NO PAN SENSOR READING";
    if (!t->zc_locked) return POWER_WATCH_NO_MAINS;
    if (t->k2_why == RELAY24_NO_24V) return "NO 24 V: J3 14 18 19";
    if (t->k2_why == RELAY24_BOARD) return "POWER BOARD FAULT";
    return wall_seen ? "SELF TEST" : "WAITING: WALL SENSOR";
}
