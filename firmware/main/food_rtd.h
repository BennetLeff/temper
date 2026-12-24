/**
 * @file food_rtd.h
 * @brief C51 food-probe RTD on the target (food_rtd_esp32.c). Monitor task only, except read_food_probe().
 */
#ifndef FOOD_RTD_H
#define FOOD_RTD_H

#include <stdbool.h>

#include "rtd_food.h"

/* Every monitor tick (100 ms): one short RTD-bus hold at most. */
void food_rtd_tick(void);
/* State; *t_c is a temperature only when RTD_FOOD_OK. Logs only: control uses read_food_probe(). */
rtd_food_state_t food_rtd_read(float *t_c);
/* Any task: the last reading, true only when it is good and under 1 s old. Probe control (probe_loop.h) uses it to choose
 * a pan target; no protection depends on it. */
bool read_food_probe(float *t_c);

#endif
