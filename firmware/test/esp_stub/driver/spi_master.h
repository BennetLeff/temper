#pragma once
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"
typedef struct { int sclk_io_num, mosi_io_num, miso_io_num, quadwp_io_num, quadhd_io_num, max_transfer_sz; } spi_bus_config_t;
enum { SPI2_HOST = 1, SPI3_HOST, SPI_DMA_CH_AUTO = 3 };
typedef struct { int mode, clock_speed_hz, spics_io_num, cs_ena_posttrans, queue_size; } spi_device_interface_config_t;
typedef struct spi_dev *spi_device_handle_t;
enum { SPI_TRANS_USE_RXDATA = 4, SPI_TRANS_USE_TXDATA = 8 };
typedef struct { uint32_t flags; size_t length; union { const void *tx_buffer; uint8_t tx_data[4]; }; union { void *rx_buffer; uint8_t rx_data[4]; }; } spi_transaction_t;
esp_err_t spi_bus_add_device(int h, const spi_device_interface_config_t *c, spi_device_handle_t *d); /* the test's */
esp_err_t spi_device_polling_transmit(spi_device_handle_t d, spi_transaction_t *t);
static inline esp_err_t spi_bus_initialize(int h, const spi_bus_config_t *c, int d) { (void)h; (void)c; (void)d; return ESP_OK; }
