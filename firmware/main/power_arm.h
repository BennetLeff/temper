#ifndef TEMPER_POWER_ARM_H
#define TEMPER_POWER_ARM_H
#include <stdbool.h>
/* Start-up state of the power stage's interlock latch (n21_binding.h n21_arm_state()).
 * platform_esp32.c on target, state_machine_stubs.c on the host. */
typedef enum {
    POWER_ARM_READY = 0,   /* armed with PWM captures, or this build has nothing to arm */
    POWER_ARM_BLOCKED,     /* latched fault: power cycle */
    POWER_ARM_WAITING,     /* an interlock source is not healthy yet, or line records are settling */
    POWER_ARM_NEEDS_RESET  /* healthy: an operator press may clear the latch */
} power_arm_t;
power_arm_t power_arm_state(void);
/* What to look at for this fault, when the read-backs show it: a plug, a fan, the mains. NULL: nothing better than its name. */
const char *power_fault_cause(int fault_code);
/* The 24 V has gone under a proven K2 (platform/power_watch.h), or NULL. It can show seconds after the stop. Words only. */
const char *power_24v_word(void);
/* What keeps the power stage from arming, for the display (at most 21 characters: its width). NULL: nothing known. */
const char *power_arm_reason(void);
/* The power service latched a trip: no output until the MCU resets. */
bool power_stage_tripped(void);
/* Power still flows after a stop that took RUN_EN and the PWM away. Latched. Only the plug is left. */
bool power_stage_still_on(void);
/* The stuck-on fault itself is latched: it outranks BUS_FAULT, which follows when K2 takes the 24 V away. */
bool power_stage_stuck(void);
/* That, relay K2 welded, or a power stage once found stuck and not repaired: heard in the setup image too (n21_fault_is_alarm). */
bool power_stage_alarm(void);
/* K2 and the stored verdict, once per control tick after power_service_tick(). */
void power_relay_tick(void);
/* Every write to flash goes with nothing armed: rest(true), write, rest(false) (power_service.h). false: do not write. */
bool power_stage_rest(bool on);
/* The bridge has its line record: a hole in its readings, such as a write to flash makes, would lock it. */
bool power_stage_armed(void);
/* One reset request, for a deliberate operator press only. Never starts heating. */
bool power_arm_request(void);
#endif
