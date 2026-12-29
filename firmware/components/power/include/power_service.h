#ifndef TEMPER_POWER_SERVICE_H
#define TEMPER_POWER_SERVICE_H
#include "fullbridge_adapter.h"
#include "burst_scheduler.h"
/* A board owner must implement and review this binding, including actual four
 * GPIOs, synchronous atomic cycle commit, independent captures and JCTRL
 * isolated transport. There is deliberately no legacy-pin fallback. */
typedef struct {
    bridge_config_t config;
    bridge_backend_t backend;
    bool (*sample)(void *, uint32_t *now_us, bridge_feedback_t *, bool *new_line_cycle,
                   float *line_v, float *inlet_a, float *pan_budget_w);
    void *context;
    /* Optional live bridge frequency (native-21 per-pan loop). Called once per tick before
     * fullbridge_apply with the adapter's requested power (the loop's power target); a value
     * outside config's [frequency_min_hz, frequency_hz] trips. */
    uint32_t (*frequency)(void *, float requested_w);
    burst_config_t burst; /* burst_enabled defaults false. */
    bool (*sample_bus)(void *, uint64_t *now_us, hal_bus_crossing_t *);
    /* Atomic all-four-output gate at a qualified bus crossing. Keep PERMIT
     * independent and internal captures active during idle. Enabling requires
     * a reviewed controller implementation; the prototype has none. */
    bool (*set_burst_gate)(void *, bool enabled);
    /* TEMPER_LINE_PAUSE only. After a good sample: true while the binding waits for the line. All off, and the adapter starts
     * afresh after it. No #if in this struct or the binding's: a file that reads it before sdkconfig.h would see another layout. */
    bool (*line_paused)(void *);
    /* true: gate and pads down and nothing armed until rest(false). Control context, only while no power is asked. */
    bool (*rest)(void *, bool on);
} power_binding_t;
void power_service_bootstrap(void);
bool power_service_bind(const power_binding_t *binding);
void power_service_tick(void);
/* True iff hz lies inside the bound bridge's frequency window (a query; it sets nothing). */
bool power_service_frequency(uint32_t hz);
bool power_service_pan_pulse(uint32_t duration_us);
void power_set_level(uint8_t percent);
void power_enable(void);
void pwm_set_duty_cycle(uint8_t percent);
void pwm_disable_all(void);
bool power_service_tripped(void); /* latched until MCU reset */
/* Before a write to flash, and after it. A flash erase stops both cores for about 45 ms; an armed bridge takes such a hole in its
 * readings for a fault and locks. true: nothing is armed now. false: power is asked for, do not write. rest(false) lets the
 * bridge arm again by itself, in 0.1 to 2 s, if its interlock latch still stands; it never clears that latch. */
bool power_service_rest(bool on);
bool test_pwm_generation(void);
#endif
