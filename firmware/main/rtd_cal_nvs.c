/**
 * @file rtd_cal_nvs.c
 * @brief NVS binding of the CR-2 RTD calibration store (components/sensors/include/rtd_cal.h).
 *
 * Namespace "rtd_cal", one blob per channel: key "pan" (RTD_CAL_CH_PAN), "food" (RTD_CAL_CH_FOOD,
 * reserved). The blob is the 28-byte versioned, CRC-32 record of rtd_cal.h; this file only moves bytes
 * and every judgement is rtd_cal_validate()'s. nvs_flash_init() runs once in main.c (init_nvs) before
 * rtd_service_bootstrap(); every operation opens, acts, commits and closes, like soak_store_nvs.c.
 */
#include "rtd_cal.h"

#include "esp_log.h"
#include "nvs.h"

#define RTD_CAL_NVS_NS "rtd_cal"

static const char *TAG = "rtd_cal_nvs";

static const char *key_of(uint8_t channel)
{
    return channel == RTD_CAL_CH_PAN ? "pan" : channel == RTD_CAL_CH_FOOD ? "food" : NULL;
}

static rtd_cal_load_t nvs_load(void *ctx, uint8_t channel, uint8_t *buf, size_t cap, size_t *len)
{
    (void)ctx;
    const char *key = key_of(channel);
    *len = 0;
    if (key == NULL) return RTD_CAL_LOAD_ERROR;
    nvs_handle_t h;
    esp_err_t err = nvs_open(RTD_CAL_NVS_NS, NVS_READONLY, &h);
    if (err == ESP_ERR_NVS_NOT_FOUND) return RTD_CAL_LOAD_NOT_FOUND; /* namespace never written */
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "open %s: %s", key, esp_err_to_name(err));
        return RTD_CAL_LOAD_ERROR;
    }
    size_t n = cap;
    err = nvs_get_blob(h, key, buf, &n);
    nvs_close(h);
    if (err == ESP_ERR_NVS_NOT_FOUND) return RTD_CAL_LOAD_NOT_FOUND;
    if (err == ESP_ERR_NVS_INVALID_LENGTH) return RTD_CAL_LOAD_OK; /* too long: *len 0, rejected */
    if (err != ESP_OK) {
        ESP_LOGE(TAG, "read %s: %s", key, esp_err_to_name(err));
        return RTD_CAL_LOAD_ERROR;
    }
    *len = n;
    return RTD_CAL_LOAD_OK;
}

static bool nvs_save(void *ctx, uint8_t channel, const uint8_t *buf, size_t len)
{
    (void)ctx;
    const char *key = key_of(channel);
    if (key == NULL) return false;
    nvs_handle_t h;
    esp_err_t err = nvs_open(RTD_CAL_NVS_NS, NVS_READWRITE, &h);
    if (err == ESP_OK) {
        err = nvs_set_blob(h, key, buf, len);
        if (err == ESP_OK) err = nvs_commit(h);
        nvs_close(h);
    }
    if (err != ESP_OK) ESP_LOGE(TAG, "write %s: %s", key, esp_err_to_name(err));
    return err == ESP_OK;
}

static bool nvs_erase(void *ctx, uint8_t channel)
{
    (void)ctx;
    const char *key = key_of(channel);
    if (key == NULL) return false;
    nvs_handle_t h;
    esp_err_t err = nvs_open(RTD_CAL_NVS_NS, NVS_READWRITE, &h);
    if (err == ESP_OK) {
        err = nvs_erase_key(h, key);
        if (err == ESP_ERR_NVS_NOT_FOUND) err = ESP_OK; /* nothing to erase */
        if (err == ESP_OK) err = nvs_commit(h);
        nvs_close(h);
    }
    if (err != ESP_OK) ESP_LOGE(TAG, "erase %s: %s", key, esp_err_to_name(err));
    return err == ESP_OK;
}

static const rtd_cal_store_t s_store = {.load = nvs_load, .save = nvs_save, .erase = nvs_erase, .ctx = NULL};

const rtd_cal_store_t *rtd_cal_nvs_store(void)
{
    return &s_store;
}
