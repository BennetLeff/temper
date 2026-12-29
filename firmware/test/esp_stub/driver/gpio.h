#pragma once
#include <stdint.h>
#include "esp_err.h"
typedef int gpio_num_t;
typedef struct { uint64_t pin_bit_mask; int mode, pull_up_en, pull_down_en, intr_type; } gpio_config_t;
enum { GPIO_MODE_INPUT = 1, GPIO_MODE_INPUT_OUTPUT = 3 };
enum { GPIO_PULLUP_DISABLE, GPIO_PULLUP_ENABLE };
enum { GPIO_PULLDOWN_DISABLE, GPIO_PULLDOWN_ENABLE };
enum { GPIO_INTR_DISABLE };
esp_err_t gpio_config(const gpio_config_t *c);
esp_err_t gpio_set_level(gpio_num_t n, uint32_t v);
int gpio_get_level(gpio_num_t n);
static inline esp_err_t gpio_pullup_en(gpio_num_t n) { (void)n; return ESP_OK; }
