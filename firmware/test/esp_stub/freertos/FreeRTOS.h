#pragma once
#include <stddef.h>
#include <stdint.h>
typedef int portMUX_TYPE;
typedef uint32_t TickType_t;
typedef int BaseType_t;
#define portMUX_INITIALIZER_UNLOCKED 0
#define portENTER_CRITICAL(m) ((void)(m))
#define portEXIT_CRITICAL(m) ((void)(m))
#define portMAX_DELAY 0xFFFFFFFFu
#define pdMS_TO_TICKS(ms) (ms)
#define pdTRUE 1
#define pdPASS 1
#define configMAX_PRIORITIES 25
