/**
 * @file state_handlers.h
 * @brief Per-state entry and update handler declarations
 *
 * Extracted from state_machine.c so the state machine orchestration shell
 * stays under the 1000-line cap. All 16 handlers (entry + update for each
 * of the 8 states) are declared here and implemented in state_handlers.c.
 */

#ifndef STATE_HANDLERS_H
#define STATE_HANDLERS_H

#include "../components/control/cook_menu.h"
#include "../components/control/cook_notes.h"
#include "../components/control/probe_loop.h"
#include "state_machine.h"
#include <stdint.h>
#include <stdbool.h>
#include "../components/control/thermal_mass.h"
#include "../components/control/profiles.h"

#ifdef __cplusplus
extern "C" {
#endif

/** @brief State machine runtime context (defined in state_machine.c). */
typedef struct {
    system_state_t current_state;
    system_state_t previous_state;
    fault_code_t fault_code;
    uint32_t state_entry_time;
    uint32_t state_duration;

    uint8_t pan_detect_confidence;
    uint8_t pan_absent_count;
    float initial_pan_impedance;
    float cooldown_start_temp;
    uint16_t countdown_timer_ms;

    float target_temperature;
    uint32_t cooking_time_ms;
    bool cooking_timer_enabled;
    uint8_t intensity_level;
    cook_menu_t menu;
    uint32_t timer_set_ms;   /* what each cook starts with; cooking_time_ms is what is left */
    cook_end_t timer_end;
    float warm_c;            /* the target while keep_warm; the knob sets it, never above COOK_KEEP_WARM_C */
    bool keep_warm;          /* this cook's timer ended in KEEP WARM */
    bool use_probe;          /* target_temperature is the liquid's */
    probe_loop_t probe;

    profile_status_t profile;

    bool message_pending;
    system_state_t message_next_state;
    uint32_t message_start_time;

    uint32_t last_update_time_ms;

    thermal_mass_handle_t thermal_mass;
    bool thermal_mass_estimation_done;

    bool runaway_latched;
    float last_pan_temp_c;
    uint32_t last_pan_temp_time_ms;
    uint8_t pan_temp_stuck_count;
    uint8_t heatsink_temp_stuck_count;
    float prev_stuck_check_temp;
} sm_context_t;

sm_context_t *sm_get_context(void);
/* The timer runs once the pan (or with probe control the liquid) has reached its target, and stands still otherwise. */
bool state_handlers_timer_counts(void);
/* Every tick, in every state: the repeated beep at the timer's end (cook_notes.h). */
void state_handlers_notes(void);
void state_handlers_notes_reset(void);
/* A message the cooking screen leaves up for 5 s. */
void state_handlers_notice(const char *msg);

/* ---- State handler functions (16 total) ---- */
void state_init_entry(void);

/* L3 sensor plausibility (thermal_mgmt.h thermal_plaus_t): reset by state_machine_init(); the
 * faults it latches otherwise hold until MCU reset. */
void state_handlers_thermal_plaus_reset(void);
/* The power limit in force (250 C pan / rim cap, coil and blower derates), percent; no side effects. */
uint8_t state_handlers_thermal_limit_pct(float pan_temp_c);
/* Every tank power request passes through here: the limit, plus the rim / coil plausibility. */
uint8_t state_handlers_apply_thermal_caps(uint8_t requested, float pan_temp_c);
bool state_handlers_rim_sensor_fault(void);
bool state_handlers_coil_sensor_fault(void);
void state_init_update(void);
void state_idle_entry(void);
void state_idle_update(void);
void state_pan_det_entry(void);
void state_pan_det_update(void);
void state_preheat_entry(void);
void state_preheat_update(void);
void state_heating_entry(void);
void state_heating_update(void);
void state_no_pan_entry(void);
void state_no_pan_update(void);
void state_cooldown_entry(void);
void state_cooldown_update(void);
void state_fault_entry(void);
void state_fault_update(void);
void state_runaway_fault_entry(void);
void state_runaway_fault_update(void);

/* ---- Helpers shared with handlers (defined in state_machine.c) ---- */
void transition_to(system_state_t new_state);
void enter_hardware_latched_fault(fault_code_t fault);
bool run_self_test(void);
/* What the last self-test failed on, for the panel; NULL if it passed or has not run. */
const char *self_test_failure(void);
bool check_safety_interlocks(void);
bool fault_cleared(void);
void show_message_then_transition(const char *msg, system_state_t next_state);
/* Every tick while power_stage_still_on(): the screen and the alarm, over whatever was shown before. */
void state_handlers_unplug(void);

#ifdef __cplusplus
}
#endif

#endif /* STATE_HANDLERS_H */
