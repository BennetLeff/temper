#include "relay24.h"
static bool wait_from(relay24_t *r, uint64_t now) { r->state = RELAY24_WAIT; r->from_us = r->sign_us = r->unchecked_us = now; return false; }
static bool closed_for(const relay24_t *r) { return r->state == RELAY24_RISE || r->state == RELAY24_ON || r->state == RELAY24_JUDGE; }
bool relay24_step(relay24_t *r, const relay24_in_t *in)
{
    uint64_t now = in->now_us;
    if (!r->begun) { r->begun = true; (void)wait_from(r, now); }
    /* A stage that is on. Judged already: open. Not yet: a little longer closed, because the bus reading goes with the 24 V. */
    if (in->still_on) r->state = RELAY24_OFF;
    else if (in->stuck && r->state != RELAY24_JUDGE && r->state != RELAY24_OFF) {
        r->from_us = now;
        r->state = closed_for(r) ? RELAY24_JUDGE : RELAY24_OFF;
    }
    switch (r->state) {
    case RELAY24_WAIT: {
        if (!in->mains) return wait_from(r, now);
        if (!in->checks) r->unchecked_us = now;
        if (!in->bus_fault || in->bus_seen) r->sign_us = now;
        uint64_t held = now - r->from_us;
        if (held >= RELAY24_WELD_US && r->sign_us == now) { r->why = RELAY24_WELDED; r->state = RELAY24_OFF; return false; }
        if (held < RELAY24_OPEN_US || now - r->sign_us < RELAY24_GONE_US || now - r->unchecked_us < RELAY24_GONE_US || now < r->retry_us) return false;
        r->state = RELAY24_RISE;
        r->closings++;
        r->from_us = r->clear_us = r->mains_us = r->close_us = now;
        return true;
    }
    case RELAY24_RISE:
        if (in->mains) r->mains_us = now;
        else if (now - r->mains_us >= RELAY24_LOST_US) return wait_from(r, now);
        else { r->from_us = now; r->clear_us = now + RELAY24_SETUP_US; }
        if (in->bus_fault && r->clear_us < now) r->clear_us = now;
        if (now >= r->clear_us + RELAY24_CLEAR_US) { r->state = RELAY24_ON; r->why = RELAY24_FINE; r->pause_us = 0; return true; }
        if (in->surge && now - r->close_us < RELAY24_SURGE_US) r->from_us = now;
        if (now - r->from_us < (in->bench ? RELAY24_BENCH_RISE_US : RELAY24_RISE_US)) return true;
        r->why = in->bus_seen ? RELAY24_BOARD : RELAY24_NO_24V;
        r->pause_us = r->pause_us ? r->pause_us * 2u : RELAY24_RETRY_US;
        if (in->bench) r->pause_us = RELAY24_RETRY_US;
        if (r->pause_us > RELAY24_RETRY_MAX_US) r->pause_us = RELAY24_RETRY_MAX_US;
        r->retry_us = now + r->pause_us;
        return wait_from(r, now);
    case RELAY24_ON: return true;
    case RELAY24_JUDGE:
        if (now - r->from_us < RELAY24_JUDGE_US) return true;
        r->state = RELAY24_OFF;
        return false;
    case RELAY24_OFF: break;
    }
    return false;
}
