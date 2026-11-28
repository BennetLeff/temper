/**
 * @file rtd_cal_console.h
 * @brief Bench console hook for the CR-2 pan-RTD gain calibration (rtd_cal_console.c).
 */
#ifndef RTD_CAL_CONSOLE_H
#define RTD_CAL_CONSOLE_H

#include <stdbool.h>

#include "rtd_cal.h"

bool rtd_cal_console_init(void);          /* app_main, before the tasks */
void rtd_cal_console_poll(void);          /* monitor task: reads console lines, queues commands */
void rtd_cal_console_control_tick(void);  /* control task, after rtd_service_control_tick() */
const rtd_cal_store_t *rtd_cal_nvs_store(void); /* rtd_cal_nvs.c */

#endif
