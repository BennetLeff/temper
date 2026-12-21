#pragma once
#ifdef ESP_PLATFORM
#error "This experiment uses the host fake only"
#endif
#include "n21_binding.h"

typedef struct {
    bool released;
    uint64_t seen_half_us;
} trial_t;
bool trial_reset(trial_t *, n21_binding_t *, bool pressed, bool controls_released);
bool trial_pan(trial_t *, n21_binding_t *);
void trial_stop(n21_binding_t *);
