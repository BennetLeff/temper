// Host experiment only. One control owner with synthetic status, ADC and clock.
#include "handoff.h"
#include "n21_binding.c" // exercise the original private lock, latch and time helpers
#include <math.h>

bool trial_reset(trial_t *t, n21_binding_t *b, bool pressed, bool controls_released)
{
    bool fresh = t->released && pressed;
    t->released = controls_released && !pressed;
    if (!fresh || !controls_released || !b->initialized || b->mode != N21_MODE_COMMISSIONED ||
        b->bench_active || b->pads_live || b->gate_on || b->fault != N21_FAULT_NONE)
        return false;
    // Discard demand before a pulse. Neither successful reset nor a held button is START.
    power_set_level(0);
    pwm_disable_all();
    return n21_request_interlock_reset(b, true);
}

// One fresh positive per distinct completed half. Never issues a PWM or power command.
bool trial_pan(trial_t *t, n21_binding_t *b)
{
    if (!b->initialized || b->mode != N21_MODE_COMMISSIONED) return false;
    lock(b);
    const uint64_t now = now_us(b), end = b->tm.last_half.end_us;
    bool distinct = end > t->seen_half_us && end <= now;
    if (distinct) t->seen_half_us = end;
    bool present = distinct && b->tm.have_half && now - end <= LINE_FRESH_US &&
        b->have_sample && !b->invalid && !b->invalid_pending && !b->tm.sample_invalid &&
        now >= b->last_sample_us && now - b->last_sample_us <= b->cfg.sample_max_age_us &&
        b->tm.zc_locked && b->armed_line && !b->bench_active && b->gate_on && b->pads_live &&
        end > b->gate_edge_us && !b->bias_refused && b->pan_refusal == N21_PAN_OK &&
        b->tf.pan_present && b->tf.have_fit && b->tf.pan_count >= b->cfg.freq.pan_confirm_halves &&
        isfinite(b->tf.q) && b->tf.q > 0 && b->tf.q <= b->cfg.freq.pan_q_max &&
        b->tm.last_half.phi_n >= 4 && isfinite(b->tm.last_half.est.tank_rms_a) &&
        b->tm.last_half.est.tank_rms_a >= b->cfg.freq.pan_min_rms_a &&
        b->tm.last_half.est.tank_rms_a <= TANK_CEILING_DEFAULT_A &&
        b->fault == N21_FAULT_NONE;
    unlock(b);
    return present;
}

// Study call order only. There is no independent CT-quiet acknowledgement here.
// Never delay the original fault stop, wait for ring-down or retry a failed stop.
void trial_stop(n21_binding_t *b)
{
    if (b->initialized && b->mode == N21_MODE_COMMISSIONED && !b->bench_active &&
        b->gate_on && b->pads_live && b->fault == N21_FAULT_NONE) {
        if (!b->ops.pwm_outputs(b->ops.ctx, false)) latch(b, N21_FAULT_HW);
    }
    // The native-21 binding explicitly disables burst scheduling. fullbridge_stop()
    // clears requested_w and conductance as well as inhibiting the outputs.
    pwm_disable_all();
}
