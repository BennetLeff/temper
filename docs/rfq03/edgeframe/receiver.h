/* Offline observer. No GPIO writes, PWM or hardware binding. Each start
 * consumes a fresh, contiguous capture, including its own idle window.
 * Microsecond times are relative to the same observed command edge. */
#ifndef RFQ03_RECEIVER_H
#define RFQ03_RECEIVER_H
#include <stdint.h>
#include <stdbool.h>
#include <stddef.h>

typedef struct {
    uint32_t epoch;
    int64_t us;
    bool known, permit, high;
} observation;
typedef struct {
    uint32_t epoch;
    int64_t next, last_edge, last_rise;
    unsigned edges;
    bool high, failed, started, permit_seen;
} observer;
static inline observer begin_observation(uint32_t epoch) {
    return (observer){.epoch=epoch,.next=-2000,.failed=epoch==0};
}
static inline bool frame_error(observer *o) {
    o->failed=true;
    return false;
}
static inline bool within(int64_t value,int64_t lo,int64_t hi) {
    return value>=lo && value<=hi;
}
static inline bool observe(observer *o,observation s) {
    if (o->failed || !s.known || s.epoch!=o->epoch || o->next!=s.us ||
        s.us>INT64_MAX-10) return frame_error(o);
    o->next+=10;
    if (s.us<0) {
        if (s.high || s.permit) return frame_error(o);
        return true;
    }
    if (s.permit) o->permit_seen=true;
    if (!s.permit && (o->permit_seen || s.us>=50 || s.high)) return frame_error(o);
    if (s.us==0 && s.high) return frame_error(o);
    const int64_t age=s.us-o->last_edge;
    const unsigned phase=o->edges%4;
    const int64_t shortest[4]={140,150,140,760};
    const int64_t longest[4]={400,420,400,1030};
    if (s.high!=o->high) {
        static const int64_t earliest[]={10,340,540,1490,1690};
        static const int64_t latest[]={240,470,800,1640,1970};
        if (o->edges<5 && !within(s.us,earliest[o->edges],latest[o->edges]))
            return frame_error(o);
        if (o->edges && !within(age,shortest[phase],longest[phase])) return frame_error(o);
        if (s.high) {
            const int64_t period=s.us-o->last_rise;
            if (o->edges && !(phase==2 ? within(period,350,750) : within(period,950,1370)))
                return frame_error(o);
            o->last_rise=s.us;
        }
        o->last_edge=s.us;
        o->high=s.high;
        ++o->edges;
    } else if (age>(o->edges ? longest[phase]:240)) return frame_error(o);
    if (s.us==2000) {
        if (o->edges!=5 || !s.high || !s.permit) return frame_error(o);
        o->started=true;
    }
    return true;
}
/* A clock separate from the producer must enforce expiry. Omitting calls
 * must never turn a once-true result into a continuing grant. */
static inline bool current_evidence(const observer *o,uint32_t epoch,int64_t us) {
    return o && o->started && !o->failed && o->epoch==epoch &&
        us>=2000 && us<o->next && us>=o->next-10;
}
#endif
