#pragma once
#include "FreeRTOS.h"
typedef void *TaskHandle_t;
void vTaskDelayUntil(TickType_t *last, TickType_t period); /* the test's clock; it ends the task's loop */
#ifdef TEST_OWNS_TASK_DELAY
void vTaskDelay(TickType_t t);
#else
static inline void vTaskDelay(TickType_t t) { (void)t; }
#endif
static inline TickType_t xTaskGetTickCount(void) { return 0; }
static inline BaseType_t xTaskCreatePinnedToCore(void (*f)(void *), const char *n, uint32_t s, void *a, int p, TaskHandle_t *h, int c)
{ (void)f; (void)n; (void)s; (void)a; (void)p; (void)h; (void)c; return pdPASS; }
