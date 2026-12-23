#ifndef TEMPER_N21_HW_H
#define TEMPER_N21_HW_H
#include "n21_binding.h"
/* ESP32-S3 implementation of n21_hw_ops_t (n21_hw_esp32.c, built only with
 * CONFIG_TEMPER_POWER_HW_BINDING). Call once from app_main after power_service_bootstrap() and
 * rtd_service_bootstrap() (the MCP3202 shares the MAX31865's SPI2 bus). Returns the init verdict;
 * only N21_INIT_BIND binds the power service. The PWM pads are low in every outcome. */
n21_init_t n21_hw_start(bool (*bench_permit)(void));
/* Latest ADC1 frame means (mV) of the thermal channels, in this order: heatsink, coil, bay, rim
 * (GPIO6/7/8/9). False on stale frames. Missing, failed or mixed-range channels return NAN individually. */
enum { N21_THERMAL_HS = 0, N21_THERMAL_COIL, N21_THERMAL_BAY, N21_THERMAL_RIM, N21_THERMAL_COUNT };
bool n21_hw_thermal_mv(float mv[N21_THERMAL_COUNT], uint32_t max_age_us);
/* For a bench console / telemetry. NULL before n21_hw_start(). */
n21_binding_t *n21_hw_binding(void);
/* Current-direction (capacitive-mode) detector trips seen since power-up: bit 0 leg A high, bit 1 leg A low. RUN_EN going low
 * clears the detector itself, so this records it on the control tick that finds the trip; a trip can be missed. */
unsigned n21_hw_cm_seen(void);
#endif
