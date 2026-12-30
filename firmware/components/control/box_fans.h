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
#ifdef ESP_PLATFORM
#include "sdkconfig.h"
#endif
#ifndef CONFIG_TEMPER_BENCH_FAN_PCT
#define CONFIG_TEMPER_BENCH_FAN_PCT 100
#endif
_Static_assert(CONFIG_TEMPER_BENCH_FAN_PCT >= 75 && CONFIG_TEMPER_BENCH_FAN_PCT <= 100, "slower than 75 %, a stopped fan is told less well from a slow one");

#define BOX_FAN_RPM          10500.0f
#define BOX_FAN_RPM_MOST     12600.0f  /* 20 % over: a faster reading is pickup on an open speed lead, not a fan */
#define BOX_FAN_RPM_0        2000.0f   /* at 0 % duty; a straight line to BOX_FAN_RPM at 100 % */
#define BOX_FAN_MIN          0.35f     /* never slower while the cooker has power */
#define BOX_FAN_AT_28A       1.0f      /* air.py's SPEED */
#define BOX_FAN_WALL_FULL_A  15.0f     /* the wall limit counts as much as 28 A in the coil */
#define BOX_FAN_AIR          ((float)CONFIG_TEMPER_BENCH_FAN_PCT / 100.0f) /* on every speed that follows the heat, never on the sensors' or a fault's full speed. Under 1
                                        * only after the pressure behind the right fan was measured: enough of it is the same air at less noise */
#define BOX_FAN_LEAST        (BOX_FAN_AIR * BOX_FAN_MIN)
#define BOX_FAN_PAN_LO_C     140.0f    /* a hot pan heats the coil's air through the glass, also with the heat off: this much more, as a share of full current's */
#define BOX_FAN_PAN_HI_C     250.0f    /* heat, from 0 at 140 C to BOX_FAN_PAN_MOST at 250 and with no reading. Its thermostat opens at 85 to 95 C */
#define BOX_FAN_PAN_MOST     0.5f
#define BOX_FAN_FALL_PER_S   0.02f     /* it slows gently, */
#define BOX_FAN_CALM         0.5f      /* and from half speed down ten times slower: at low heat the coil goes on and off every few seconds, */
#define BOX_FAN_FALL_CALM    0.002f    /* and the ear follows a fan that does the same */
#define BOX_FAN_SPIN_PER_S   0.08f     /* a fan is judged against a speed that climbs this fast, 35 % to full in 8 s. A guess: measure the fan (OPEN.md H4) */
#define BOX_FAN_CLIMB        0.07f     /* every climb, from rest and at START: speed x its rise per second. From 0.35 to full in 6.3 s. This keeps the power the fans
                                        * need to speed up the same at every speed; the 15 V adapter gives 60 W (enclosure/fan_peak.txt) */
#define BOX_FAN_STOPPED      0.8f      /* below this share of the ordered speed: no good reading. With both fans at 0.8 of the ordered speed in a 40 C kitchen board s59 R3 is at 102 C with 28 A in the coil
                                        * (enclosure/board.txt), at 108 if its air guide is missing. So under 0.9 the coil is held at BOX_FAN_SLOW_COIL_A */
#define BOX_FAN_LOST_MS      5500      /* no good reading for this long, for any reason: that fan counts as stopped */
#define BOX_FAN_START_MS     2500      /* and heating starts only on one this recent */
#define BOX_FAN_SLOW         0.9f      /* below this share of the speed it can have reached a fan is slow; under 0.8 it counts as stopped */
#define BOX_FAN_SLOW_COIL_A  26.5f     /* and the coil gets this at most. A reserve on board s59 R3 with its air guide: 99 C with both at 0.8 in a 40 C kitchen, 28 A gives 102 (OPEN.md H35). Too much for R2, which is never ordered */
#define BOX_FAN_SLOW_MS      3000      /* slow: no reading of 0.9 for so long, for any reason. One lost reading is not enough; the copper takes minutes */
#define BOX_FAN_AGAIN_MS     1500      /* while it is held: every reading must be good, one a second, */
#define BOX_FAN_WELL_MS      10000     /* for so long */
#define BOX_FAN_SINK_LO_C    55.0f     /* as read; full speed at 65, the heating stop is at 77 */
#define BOX_FAN_SINK_HI_C    65.0f
#define BOX_FAN_COIL_BELOW_C 15.0f     /* full speed this far below the coil's stop, rising over the 20 before it */

typedef struct {
    float speed;     /* 0.35..1, ordered */
    float order;     /* what the fans are told: box_fans_order() */
    float judged;    /* what the fans can have reached by now: their readings are held against this */
    float pan;       /* 0..BOX_FAN_PAN_MOST, box_fans_pan() */
} box_fans_t;

/* When a fan was last read turning, ms since power-up; 0: never. Written by the monitor task, judged by the control task with its own clock,
 * so a reading goes stale also when the monitor task or the fan chip stops answering. 64 bits: a 32-bit ms clock turns over in 49 days. */
typedef struct {
    _Atomic int64_t good_ms;
} box_fan_watch_t;

void box_fan_note(box_fan_watch_t *w, bool turning, int64_t now_ms);
bool box_fan_turning(const box_fan_watch_t *w, int64_t now_ms);
bool box_fan_may_start(const box_fan_watch_t *w, int64_t now_ms);

/* A slow fan, 80 to 90 % of what it was told: at most BOX_FAN_SLOW_COIL_A in the coil. It is no fault; under 80 % box_fan_turning() ends the heat
 * as before. well: each fan's last reading of at least BOX_FAN_SLOW, by box_fan_note(). */
typedef struct { int64_t slow_ms; } box_fans_slow_t; /* when a fan was last seen slow; 0: never */
bool box_fans_slow(box_fans_slow_t *s, const box_fan_watch_t *left_well, const box_fan_watch_t *right_well, int64_t now_ms);

void box_fans_init(box_fans_t *f);
/* Before each step: the pan as read and the bead at the glass, C; NaN: no reading. The hotter one counts, and none at all as the hottest. */
void box_fans_pan(box_fans_t *f, float pan_c, float glass_c);
/* tank_a: coil current, A rms; wall_a: the power stage's share of the wall current. Both 0 when not heating, NaN when unknown.
 * The larger share of the two sets the speed: a pan can take the full wall current at a small coil current. Returns the speed to order. */
float box_fans_step(box_fans_t *f, float tank_a, float wall_a, float sink_c, float coil_c, float coil_stop_c, bool fault, float dt_s);
/* The speed to tell the fans, once after each step: up gently, down with the step. All the air at once can take more from the 15 V adapter
 * than it gives, and then the controller restarts; the few seconds later warm the board by 3 K at most (enclosure/fan_peak.txt).
 * box_fans_t.judged does not wait for this climb: it is slower. */
float box_fans_order(box_fans_t *f, float dt_s);
/* One tick of the fan service. *due: once every `period` ticks, also while `changed` writes the speed on each tick, so that a stopped
 * fan is seen while the speed climbs. Returns true when the fan chip is to be written now. */
bool box_fans_service(uint32_t *ticks, uint32_t period, bool changed, bool *due);
uint8_t box_fans_drive(float speed);          /* for the EMC2301: 255 is full */
/* The next three take box_fans_t.judged, not the ordered speed. */
float box_fans_min_rpm(float speed);          /* slower than this is a stopped fan */
bool box_fans_rpm_ok(float rpm, float speed);
bool box_fans_rpm_well(float rpm, float speed);  /* and at least BOX_FAN_SLOW of it */
bool box_fans_count_well(uint16_t count, float speed);
bool box_fans_count_ok(uint16_t count, float speed); /* the EMC2301's count, 2 pulses a turn: rpm = 7864320 / count */
#endif
