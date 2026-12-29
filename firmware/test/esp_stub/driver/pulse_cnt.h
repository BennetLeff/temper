#pragma once
#include "esp_err.h"
typedef struct fake_pcnt *pcnt_unit_handle_t;
typedef struct fake_chan *pcnt_channel_handle_t;
typedef struct { int high_limit, low_limit; } pcnt_unit_config_t;
typedef struct { unsigned max_glitch_ns; } pcnt_glitch_filter_config_t;
typedef struct { int edge_gpio_num, level_gpio_num; } pcnt_chan_config_t;
enum { PCNT_CHANNEL_EDGE_ACTION_HOLD, PCNT_CHANNEL_EDGE_ACTION_INCREASE };
esp_err_t pcnt_new_unit(const pcnt_unit_config_t *c, pcnt_unit_handle_t *u);
esp_err_t pcnt_unit_get_count(pcnt_unit_handle_t u, int *v);
esp_err_t pcnt_unit_clear_count(pcnt_unit_handle_t u);
static inline esp_err_t pcnt_unit_set_glitch_filter(pcnt_unit_handle_t u, const pcnt_glitch_filter_config_t *c) { (void)u; (void)c; return ESP_OK; }
static inline esp_err_t pcnt_new_channel(pcnt_unit_handle_t u, const pcnt_chan_config_t *c, pcnt_channel_handle_t *h) { (void)u; (void)c; *h = 0; return ESP_OK; }
static inline esp_err_t pcnt_channel_set_edge_action(pcnt_channel_handle_t h, int up, int down) { (void)h; (void)up; (void)down; return ESP_OK; }
static inline esp_err_t pcnt_unit_enable(pcnt_unit_handle_t u) { (void)u; return ESP_OK; }
static inline esp_err_t pcnt_unit_start(pcnt_unit_handle_t u) { (void)u; return ESP_OK; }
