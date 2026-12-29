#pragma once
#include "FreeRTOS.h"
typedef struct { int held; } StaticSemaphore_t;
typedef StaticSemaphore_t *SemaphoreHandle_t;
static inline SemaphoreHandle_t xSemaphoreCreateMutexStatic(StaticSemaphore_t *b) { b->held = 0; return b; }
static inline BaseType_t xSemaphoreTake(SemaphoreHandle_t s, TickType_t t) { (void)t; if (s->held) return 0; s->held = 1; return pdTRUE; }
static inline BaseType_t xSemaphoreGive(SemaphoreHandle_t s) { s->held = 0; return pdTRUE; }
