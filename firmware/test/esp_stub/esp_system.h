#pragma once
typedef enum { ESP_RST_UNKNOWN = 0, ESP_RST_POWERON, ESP_RST_BROWNOUT } esp_reset_reason_t;
esp_reset_reason_t esp_reset_reason(void);
