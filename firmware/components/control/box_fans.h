#ifndef TEMPER_BOX_FANS_H
#define TEMPER_BOX_FANS_H
/*
 * The cooker's two box fans (hardware/cooker-set/enclosure/air.py), San Ace 9GA0812P1G61: 10500 rpm. Both get the one speed
 * signal of J15; each has its own speed lead (left fan J10, right fan J15), so either one's stop is seen.
 * Nothing on the power board reads its temperature, so the speed follows the coil and wall currents first and the two sensors second.
 * Full speed on anything unknown. A lost signal wire gives full speed too (San Ace catalogue C1152B001 page 121; test it all the same).
 */
#include <stdatomic.h>
#include <stdbool.h>
#include <stdint.h>

#define BOX_FAN_RPM          10500.0f
#define BOX_FAN_RPM_MOST     12600.0f  /* 20 % over: a faster reading is pickup on an open speed lead, not a fan */
#define BOX_FAN_RPM_0        2000.0f   /* at 0 % duty; a straight line to BOX_FAN_RPM at 100 % */
#define BOX_FAN_MIN          0.35f     /* never slower while the cooker has power */
#define BOX_FAN_AT_28A       1.0f      /* air.py's SPEED */
#define BOX_FAN_WALL_FULL_A  15.0f     /* the wall limit counts as much as 28 A in the coil */
#define BOX_FAN_FALL_PER_S   0.02f     /* it slows gently, and speeds up at once */
#define BOX_FAN_SPIN_PER_S   0.08f     /* a fan is judged against a speed that climbs this fast, 35 % to full in 8 s. A guess: measure the fan (OPEN.md H4) */
#define BOX_FAN_CLIMB        0.1f      /* the climb from rest at power-up: speed x its rise per second. From 0.35 to full in 4.4 s. This keeps the power the fans
                                        * need to speed up the same at every speed; the 15 V adapter gives 60 W (enclosure/fan_peak.txt) */
#define BOX_FAN_STOPPED      0.8f      /* below this share of the ordered speed: no good reading. With both fans at 0.8 of any ordered speed in a 40 C kitchen the board stays just under 105 C (enclosure/board.txt) */
#define BOX_FAN_LOST_MS      5500      /* no good reading for this long, for any reason: that fan counts as stopped */
#define BOX_FAN_START_MS     2500      /* and heating starts only on one this recent */
#define BOX_FAN_SINK_LO_C    55.0f     /* as read; full speed at 65, the heating stop is at 77 */
#define BOX_FAN_SINK_HI_C    65.0f
#define BOX_FAN_COIL_BELOW_C 15.0f     /* full speed this far below the coil's stop, rising over the 20 before it */

typedef struct {
    float speed;     /* 0.35..1, ordered */
    float order;     /* what the fans are told: box_fans_order() */
    bool up;         /* the climb from rest is over */
    float judged;    /* what the fans can have reached by now: their readings are held against this */
} box_fans_t;

/* When a fan was last read turning, ms since power-up; 0: never. Written by the monitor task, judged by the control task with its own clock,
 * so a reading goes stale also when the monitor task or the fan chip stops answering. 64 bits: a 32-bit ms clock turns over in 49 days. */
typedef struct {
    _Atomic int64_t good_ms;
} box_fan_watch_t;

void box_fan_note(box_fan_watch_t *w, bool turning, int64_t now_ms);
bool box_fan_turning(const box_fan_watch_t *w, int64_t now_ms);
bool box_fan_may_start(const box_fan_watch_t *w, int64_t now_ms);

void box_fans_init(box_fans_t *f);
/* tank_a: coil current, A rms; wall_a: the power stage's share of the wall current. Both 0 when not heating, NaN when unknown.
 * The larger share of the two sets the speed: a pan can take the full wall current at a small coil current. Returns the speed to order. */
float box_fans_step(box_fans_t *f, float tank_a, float wall_a, float sink_c, float coil_c, float coil_stop_c, bool fault, float dt_s);
/* The speed to tell the fans, once after each step. They stand still at power-up (the EMC2301 starts at 0 %), and while nothing heats they
 * climb gently, whatever the step asks for. From the first power (`heating`: RUN_EN up, or not known), and once they are up,
 * they get what the step asks for at once. box_fans_t.judged does not wait for this climb: it is slower. */
float box_fans_order(box_fans_t *f, bool heating, float dt_s);
/* One tick of the fan service. *due: once every `period` ticks, also while `changed` writes the speed on each tick, so that a stopped
 * fan is seen while the speed climbs. Returns true when the fan chip is to be written now. */
bool box_fans_service(uint32_t *ticks, uint32_t period, bool changed, bool *due);
uint8_t box_fans_drive(float speed);          /* for the EMC2301: 255 is full */
/* The next three take box_fans_t.judged, not the ordered speed. */
float box_fans_min_rpm(float speed);          /* slower than this is a stopped fan */
bool box_fans_rpm_ok(float rpm, float speed);
bool box_fans_count_ok(uint16_t count, float speed); /* the EMC2301's count, 2 pulses a turn: rpm = 7864320 / count */
#endif
