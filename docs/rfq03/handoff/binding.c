// Use the native-21 default as initialized, including its telemetry-only result.
#include "binding.inc"

void check_fake_pads(void)
{
    assert(!F.pads_live && !F.gate && !F.outputs_on && !F.gate_on_calls);
}

void init_inhibited_binding(void)
{
    fake_reset(true);
    F.pads_live = F.gate = true; // Challenge initialization from both high.
    n21_config_t config = n21_config_default();
    assert(config.mode == N21_MODE_INHIBITED && !config.calibrated);
    n21_hw_ops_t hal = ops();
    power_binding_t binding;
    assert(n21_binding_init(&B, &config, &hal, &binding) == N21_INIT_INHIBITED);
    assert(!binding.config.commissioned && !binding.sample);
    check_fake_pads();
}
