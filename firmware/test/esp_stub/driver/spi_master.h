#pragma once
#include "esp_err.h"
typedef struct { int sclk_io_num, mosi_io_num, miso_io_num, quadwp_io_num, quadhd_io_num, max_transfer_sz; } spi_bus_config_t;
enum { SPI2_HOST = 1, SPI3_HOST, SPI_DMA_CH_AUTO = 3 };
static inline esp_err_t spi_bus_initialize(int h, const spi_bus_config_t *c, int d) { (void)h; (void)c; (void)d; return ESP_OK; }
