#ifndef POWER_WATCH_H
#define POWER_WATCH_H
/* What the power board's read-backs mean, apart from the pins and the tasks: platform_esp32.c reads them, a host test (test_power_watch.c)
 * runs this on the real binding. */
#include <stdbool.h>
#include <stdint.h>
#include "n21_binding.h"
#include "platform_logic.h"

/* FAULT_IGBT_SHORT's source. t: NULL without a binding, which counts as tripped. Pins: BUS_FAULT_RB and PERMIT_RB, true = high. */
bool power_watch_bus_tripped(const n21_telemetry_t *t, bool bus_fault_pin, bool permit_pin);
/* The power stage's part of what a fault's words are chosen from. */
void power_watch_seen(platform_fault_seen_t *s, const n21_telemetry_t *t, bool bus_fault_pin);

/* Has the 24 V gone? Words only; no stop looks at it.
 * A thermostat (J3, J18, J19) or fuse F4 cuts the 24 V supply's mains. The 24 V then sinks, 0.03 to 4.5 s to nothing. First the high sides' gate
 * supplies stop, at 17 to 19 V: BIAS_GOOD falls, the coil current ends and the binding latches what it misses first, mostly "CT_ZC stale".
 * BUS_FAULT rises only when the board's 5 V go, up to 3.6 s later, and the bus reading goes with them. So the stop itself says little; what
 * stands afterwards does:
 *   24 V gone:                 BUS_FAULT up for good, no bus reading, LINE_ZC still running
 *   an over-current:           the bus reading stays; BUS_FAULT mostly falls again
 *   the mains gone:            LINE_ZC gone as well
 * Not certain: a burnt driver can pull the same 5 V down. The words name both. */
#define POWER_WATCH_HOLD_MS 200u      /* it stands this long; LINE_ZC's loss is known by then */
typedef struct { bool on, mains; uint32_t since_ms; } power_watch_24v_t;  /* zero-initialise */
/* Once per control tick, after n21_relay_tick(). Returns the words, or NULL. */
const char *power_watch_24v_step(power_watch_24v_t *w, const n21_telemetry_t *t, bool bus_fault_pin, uint32_t now_ms);
#define POWER_WATCH_24V_LOST "24 V LOST: TOO HOT?"
#define POWER_WATCH_NO_MAINS "NO MAINS AT THE BOARD"

/* What keeps the stage from arming, while K2 is not proven closed. trip_word: for a sensor's trip. */
const char *power_watch_k2_word(const n21_telemetry_t *t, const n21_status_rb_t *s, bool wall_seen, const char *trip_word);
#endif
