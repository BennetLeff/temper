/* Host model of what edge_hw_esp32.inc uses of the chip: the RMT driver's calls, the GPIO matrix, the processor's input port, a clock, the log level. test_edge_hw.c. */
#pragma once
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
typedef int esp_err_t;
#define ESP_OK 0
#define ESP_FAIL -1
typedef struct chan *rmt_channel_handle_t;
typedef int *rmt_encoder_handle_t;
typedef int *rmt_sync_manager_handle_t;
typedef struct { uint32_t val; } rmt_symbol_word_t;
typedef struct { int unused; } rmt_copy_encoder_config_t;
enum { RMT_CLK_SRC_APB = 1, RMT_CLK_SRC_XTAL };
#define SOC_RMT_MEM_WORDS_PER_CHANNEL 48
typedef struct {
    int gpio_num, clk_src;
    uint32_t resolution_hz;
    size_t mem_block_symbols, trans_queue_depth;
    struct { uint32_t invert_out : 1, with_dma : 1, io_loop_back : 1, io_od_mode : 1, init_level : 1; } flags;
} rmt_tx_channel_config_t;
typedef struct { const rmt_channel_handle_t *tx_channel_array; size_t array_size; } rmt_sync_manager_config_t;
typedef struct { int loop_count; struct { uint32_t eot_level : 1, queue_nonblocking : 1; } flags; } rmt_transmit_config_t;
esp_err_t rmt_new_copy_encoder(const rmt_copy_encoder_config_t *, rmt_encoder_handle_t *);
esp_err_t rmt_new_tx_channel(const rmt_tx_channel_config_t *, rmt_channel_handle_t *);
esp_err_t rmt_enable(rmt_channel_handle_t);
esp_err_t rmt_disable(rmt_channel_handle_t);
esp_err_t rmt_new_sync_manager(const rmt_sync_manager_config_t *, rmt_sync_manager_handle_t *);
esp_err_t rmt_del_sync_manager(rmt_sync_manager_handle_t);
esp_err_t rmt_transmit(rmt_channel_handle_t, rmt_encoder_handle_t, const void *, size_t, const rmt_transmit_config_t *);
void esp_rom_gpio_connect_out_signal(uint32_t pin, uint32_t signal, bool inv, bool oen_inv);
uint32_t esp_rom_get_cpu_ticks_per_us(void);
uint32_t esp_cpu_get_cycle_count(void);
int esp_cpu_get_core_id(void);
/* the processor's own input port */
typedef int *dedic_gpio_bundle_handle_t;
typedef struct { const int *gpio_array; size_t array_size; struct { unsigned in_en : 1, in_invert : 1, out_en : 1, out_invert : 1; } flags; } dedic_gpio_bundle_config_t;
esp_err_t dedic_gpio_new_bundle(const dedic_gpio_bundle_config_t *, dedic_gpio_bundle_handle_t *);
esp_err_t dedic_gpio_get_in_offset(dedic_gpio_bundle_handle_t, uint32_t *);
uint32_t dedic_gpio_cpu_ll_read_in(void);
typedef enum { ESP_LOG_NONE, ESP_LOG_ERROR, ESP_LOG_WARN, ESP_LOG_INFO } esp_log_level_t;
void esp_log_level_set(const char *tag, esp_log_level_t);
typedef struct { struct { uint32_t func_sel; } func_out_sel_cfg[54]; } gpio_dev_t;
gpio_dev_t *chip(void); /* its registers now */
#define GPIO (*chip())
