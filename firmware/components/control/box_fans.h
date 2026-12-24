#ifndef TEMPER_BOX_FANS_H
#define TEMPER_BOX_FANS_H
/*
 * The cooker's two box fans (hardware/cooker-set/enclosure/air.py), San Ace 9GA0812P1G61: 10500 rpm. Both get the one speed
 * signal of J15; each has its own speed lead (left fan J10, right fan J15), so either one's stop is seen.
 * Nothing on the power board reads its temperature, so the speed follows the coil and wall currents first and the two sensors second.
 * Full speed on anything unknown. A lost signal wire is also meant to give full speed: test it, the maker's sheet was not read.
 */
#include <stdbool.h>
#include <stdint.h>

#define BOX_FAN_RPM          10500.0f
#define BOX_FAN_MIN          0.35f     /* never slower while the cooker has power */
#define BOX_FAN_AT_28A       0.95f     /* air.py's SPEED */
#define BOX_FAN_WALL_FULL_A  15.0f     /* the wall limit counts as much as 28 A in the coil */
#define BOX_FAN_FALL_PER_S   0.02f     /* it slows gently, and speeds up at once */
#define BOX_FAN_STOPPED      0.55f     /* below this share of the ordered speed for 5 s: stopped. Raise to 0.8 once speed against drive is measured (OPEN.md H4) */
#define BOX_FAN_SINK_LO_C    55.0f     /* as read; full speed at 65, the heating stop is at 77 */
#define BOX_FAN_SINK_HI_C    65.0f
#define BOX_FAN_COIL_BELOW_C 15.0f     /* full speed this far below the coil's stop, rising over the 20 before it */

typedef struct {
    float speed;     /* 0.35..1 */
} box_fans_t;

void box_fans_init(box_fans_t *f);
/* tank_a: coil current, A rms; wall_a: the power stage's share of the wall current. Both 0 when not heating, NaN when unknown.
 * The larger share of the two sets the speed: a pan can take the full wall current at a small coil current. Returns the speed to order. */
float box_fans_step(box_fans_t *f, float tank_a, float wall_a, float sink_c, float coil_c, float coil_stop_c, bool fault, float dt_s);
/* One tick of the fan service. *due: once every `period` ticks, also while `changed` writes the speed on each tick, so that a stopped
 * fan is seen while the speed climbs. Returns true when the fan chip is to be written now. */
bool box_fans_service(uint32_t *ticks, uint32_t period, bool changed, bool *due);
uint8_t box_fans_drive(float speed);          /* for the EMC2301: 255 is full */
float box_fans_min_rpm(float speed);          /* slower than this is a stopped fan */
bool box_fans_count_ok(uint16_t count, float speed); /* the EMC2301's count, 2 pulses a turn: rpm = 7864320 / count */
#endif
